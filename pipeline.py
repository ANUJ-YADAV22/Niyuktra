"""Persist searches, prepare/review local emails, threaded follow-ups, and reply sync."""
from pathlib import Path
from datetime import datetime,timedelta
from email.message import EmailMessage
from email import policy
from email.parser import BytesParser
from email.utils import make_msgid, format_datetime, parseaddr
from string import Formatter
from threading import RLock
import csv,json,uuid,os,smtplib,ssl,imaplib
from filtering import search,score_job
from sources import sample_posts,sample_candidate_posts,utcnow
from resume_customizer import load_candidate,export_resume
from candidates import get_candidate

ROOT=Path(__file__).resolve().parent
class Pipeline:
    def __init__(self,output=None):
        self.root=Path(output or ROOT/"output");self.root.mkdir(parents=True,exist_ok=True)
        self.lock=RLock()
        for name in ("drafts","outbox","resumes","inbox"):(self.root/name).mkdir(exist_ok=True)
    def _get(self,name,default):
        p=self.root/name
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default
    def _put(self,name,data):
        path=self.root/name;temp=self.root/(name+".tmp")
        temp.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf-8");temp.replace(path)
    def _csv(self,name,rows,fields):
        # Prevent spreadsheet formula execution when opening externally supplied fields.
        def safe(v):
            if isinstance(v,list):return ", ".join(v)
            if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@")):return "'"+v
            return v
        with (self.root/name).open("w",encoding="utf-8-sig",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");writer.writeheader()
            for row in rows:writer.writerow({k:safe(v) for k,v in row.items()})
    def _history(self):return self._get("history.json",[])
    def _save_history(self,rows):
        self._put("history.json",rows)
        self._csv("email_sent_history.csv",rows,["draft_id","recruiter_name","recruiter_email","role","post_url","candidate","candidate_id","status","timestamp","subject","message_id","followup_count","last_followup_at","replied"])
    def audit(self,event,detail=""):
        rows=self._get("audit.json",[])
        rows.append({"time":utcnow().isoformat(),"event":event,"detail":str(detail)[:300]})
        self._put("audit.json",rows[-500:])
    def run_search(self,posts=None,role="Java Developer",now=None,candidate_id="alex"):
        with self.lock:
            if not role.strip() or len(role)>100:raise ValueError("Enter a valid target role.")
            candidate=get_candidate(candidate_id)
            results=search(sample_candidate_posts(role,now) if posts is None else posts,role,now)
            results=[x|score_job(x,candidate)|{"candidate_id":candidate_id} for x in results]
            self._put("run_meta.json",{"role":role,"candidate_id":candidate_id,"timestamp":(now or utcnow()).isoformat()})
            self.audit("Search completed",f"{len(results)} inspected; {sum(x['status']=='matched' for x in results)} eligible")
            self._put("search.json",results)
            self._csv("recruiters.csv",results,["id","recruiter_name","recruiter_email","role","country","location","posted_at","post_url","job_description","source","status","reason","keywords","match_score","matched_skills","skill_gaps","candidate_id"])
            return results
    def status(self):
        with self.lock:
            return {"results":self._get("search.json",[]),"drafts":self._get("drafts.json",[]),"history":self._history(),"run":self._get("run_meta.json",{}),"audit":self._get("audit.json",[])}
    def draft(self,job_id,template=None):
        with self.lock:
            job=next((j for j in self._get("search.json",[]) if j["id"]==job_id and j["status"]=="matched"),None)
            if job is None:raise ValueError("Select a matched job from the search.")
            candidate=get_candidate(job.get("candidate_id","alex"))
            if any(h["recruiter_email"]==job["recruiter_email"] and h.get("candidate_id",h["candidate"])==candidate["id"] for h in self._history()):
                raise ValueError("A test outreach to this destination already exists for this candidate.")
            records=self._get("drafts.json",[])
            if any(d["job_id"]==job_id and d["status"]=="draft" and d["recruiter_email"]==job["recruiter_email"] and d["role"]==job["role"] and d.get("candidate_id","alex")==candidate["id"] for d in records):
                return next(d for d in records if d["job_id"]==job_id and d["status"]=="draft" and d["recruiter_email"]==job["recruiter_email"] and d["role"]==job["role"] and d.get("candidate_id","alex")==candidate["id"])
            did=uuid.uuid4().hex
            profile,pdf=export_resume(candidate,job["job_description"],self.root/"resumes",did,job["source"]=="synthetic_demo")
            matches=profile["matched_skills"][:3]
            hook="The supplied candidate profile includes "+", ".join(matches)+"." if matches else "I would like to review the role requirements with you."
            template=template if template is not None else (ROOT/"data/template.txt").read_text()
            allowed={"recruiter_name","role","location","hook","candidate"}
            if len(template)>5000:raise ValueError("Email template too long.")
            for _,field,spec,conv in Formatter().parse(template):
                if field is not None and (field not in allowed or spec or conv):raise ValueError("Template contains an unsupported placeholder.")
            body=template.format(recruiter_name=job["recruiter_name"],role=job["role"],location=job["location"],hook=hook,candidate=candidate["name"])
            draft={"draft_id":did,"job_id":job_id,"recruiter_name":job["recruiter_name"],"recruiter_email":job["recruiter_email"],"candidate":candidate["name"],"candidate_id":candidate["id"],"fictional":candidate["fictional"],"role":job["role"],"post_url":job["post_url"],"subject":f"C2C opportunity | {job['role']}","body":body,"matched_skills":matches,"match_score":job.get("match_score"),"skill_gaps":job.get("skill_gaps",[]),"tailoring_method":profile["tailoring_method"],"pdf_layout":profile["pdf_layout"],"status":"draft","source":job["source"],"pdf":pdf.name}
            if any(c in draft["subject"] for c in "\r\n"):raise ValueError("Invalid subject.")
            records.append(draft);self._put("drafts.json",records);self.audit("Draft created",job["role"]+" / "+candidate["id"])
            return draft
    def approve(self,did,confirmation,now=None):
        """Only save a local RFC 5322 message; never contacts an external recruiter."""
        if confirmation!="SEND TEST":raise ValueError("Type SEND TEST to create a local test email.")
        with self.lock:
            drafts=self._get("drafts.json",[]);d=next((x for x in drafts if x["draft_id"]==did),None)
            if not d or d["status"]!="draft":raise ValueError("Draft not found or already processed.")
            hist=self._history()
            if any(h["recruiter_email"]==d["recruiter_email"] and h.get("candidate_id",h["candidate"])==d.get("candidate_id",d["candidate"]) for h in hist):
                raise ValueError("Duplicate candidate / recruiter outreach.")
            moment=now or utcnow();message=EmailMessage()
            message["From"]="candidate@example.invalid";message["To"]="test-inbox@example.invalid"
            message["Subject"]=d["subject"];message["Date"]=format_datetime(moment);message["Message-ID"]=make_msgid(domain="example.invalid")
            message.set_content(d["body"])
            message.add_attachment((self.root/"resumes"/d["pdf"]).read_bytes(),maintype="application",subtype="pdf",filename="candidate_resume.pdf")
            (self.root/"outbox"/(did+".eml")).write_bytes(message.as_bytes(policy=policy.SMTP))
            d["status"]="test_saved";self._put("drafts.json",drafts)
            hist.append({k:d[k] for k in ("draft_id","recruiter_name","recruiter_email","role","post_url","candidate","candidate_id","subject")}|{"status":"test_saved","timestamp":moment.isoformat(),"message_id":message["Message-ID"],"followup_count":0,"last_followup_at":"","replied":0,"followup_message_id":""})
            self._save_history(hist);self.audit("Test email saved",d["role"])
            return hist[-1]
    def followups(self,days=7,now=None):
        if not 1<=days<=90:raise ValueError("Follow-up interval must be 1 to 90 days.")
        with self.lock:
            now=now or utcnow();hist=self._history();saved=0
            for h in hist:
                if h["status"]!="test_saved" or h["replied"] or h["followup_count"] or now-datetime.fromisoformat(h["timestamp"])<timedelta(days=days):continue
                m=EmailMessage();m["From"]="candidate@example.invalid";m["To"]="test-inbox@example.invalid";m["Subject"]="Re: "+h["subject"]
                m["Date"]=format_datetime(now);m["Message-ID"]=make_msgid(domain="example.invalid")
                m["In-Reply-To"]=h["message_id"];m["References"]=h["message_id"]
                m.set_content("Hello,\n\nFollowing up on the C2C opportunity. Please let me know if it is still open.\n\nThank you.")
                m.add_attachment((self.root/"resumes"/(h["draft_id"]+".pdf")).read_bytes(),maintype="application",subtype="pdf",filename="candidate_resume.pdf")
                (self.root/"outbox"/(h["draft_id"]+"-followup.eml")).write_bytes(m.as_bytes(policy=policy.SMTP))
                h["followup_count"]=1;h["last_followup_at"]=now.isoformat();h["followup_message_id"]=m["Message-ID"];saved+=1
            self._save_history(hist)
            if saved:self.audit("Test follow-ups created",str(saved))
            return saved
    def simulate_reply(self,did):
        with self.lock:
            h=next((x for x in self._history() if x["draft_id"]==did),None)
            if not h or h["status"]!="test_saved":raise ValueError("Choose a recorded test email.")
            m=EmailMessage();m["From"]="test-inbox@example.invalid";m["To"]="candidate@example.invalid";m["Subject"]="Re: "+h["subject"];m["In-Reply-To"]=h["message_id"];m["Message-ID"]=make_msgid(domain="example.invalid")
            m.set_content("Demo reply: thank you for the sample application.")
            (self.root/"inbox"/(did+".eml")).write_bytes(m.as_bytes(policy=policy.SMTP))
            return self.sync_replies()
    def sync_replies(self):
        with self.lock:
            hist=self._history();updated=0
            for file in self.root.joinpath("inbox").glob("*.eml"):
                with file.open("rb") as f:m=BytesParser(policy=policy.default).parse(f,headersonly=True)
                if parseaddr(m.get("From",""))[1].lower()!="test-inbox@example.invalid":continue
                ids=(str(m.get("In-Reply-To",""))+" "+str(m.get("References",""))).split()
                for h in hist:
                    if h["status"]=="test_saved" and not h["replied"] and (h["message_id"] in ids or h.get("followup_message_id") and h["followup_message_id"] in ids):
                        h["replied"]=1;updated+=1
            self._save_history(hist)
            if updated:self.audit("Test replies synchronized",str(updated))
            return updated
    def gmail_self_test(self,did,confirmation,env=None):
        if confirmation!="SEND TO MYSELF":raise ValueError("Type SEND TO MYSELF.")
        env=env or os.environ;address=env.get("GMAIL_EMAIL","").strip();password=env.get("GMAIL_APP_PASSWORD","").strip().replace(" ","")
        if not address.endswith("@gmail.com") or not password:raise ValueError("Configure your own Gmail address and app password locally.")
        if not any(h["draft_id"]==did for h in self._history()):raise ValueError("Save a test message first.")
        # Diagnostic only. One message to the sender, no third-party recipients or personal data.
        m=EmailMessage();m["From"]=address;m["To"]=address;m["Subject"]="RecruitFlow SMTP self-test";m["Message-ID"]=make_msgid(domain="example.invalid");m["Date"]=format_datetime(utcnow());m.set_content("SMTP diagnostic only. No recruiter outreach was sent.")
        with smtplib.SMTP_SSL("smtp.gmail.com",465,timeout=15,context=ssl.create_default_context()) as smtp:
            smtp.login(address,password);smtp.send_message(m)
        with self.lock:
            records=self._get("self_tests.json",[]);records.append({"message_id":m["Message-ID"],"date":utcnow().isoformat(),"replied":False})
            self._put("self_tests.json",records)
        return {"status":"self_test_sent","recipient":address,"message_id":m["Message-ID"]}
    def gmail_sync_self_test(self,confirmation,env=None):
        """Read only this account's matching self-test response headers. Never sync recruiter mail."""
        if confirmation!="SYNC MY TEST":raise ValueError("Type SYNC MY TEST.")
        env=env or os.environ;address=env.get("GMAIL_EMAIL","").strip();password=env.get("GMAIL_APP_PASSWORD","").strip().replace(" ","")
        if not address.endswith("@gmail.com") or not password:raise ValueError("Configure your own Gmail address and app password locally.")
        with self.lock:
            records=self._get("self_tests.json",[]);pending=[r for r in records if not r["replied"]]
            if not pending:return {"updated":0}
            oldest=min(datetime.fromisoformat(r["date"]) for r in pending)
            # IMAP search is date-based; only the sender's matching diagnostic subject is requested.
            since=oldest.strftime("%d-%b-%Y")
            updated=0
            with imaplib.IMAP4_SSL("imap.gmail.com",993,ssl_context=ssl.create_default_context(),timeout=15) as inbox:
                inbox.login(address,password)
                status,_=inbox.select("INBOX",readonly=True)
                if status!="OK":raise ValueError("Could not select Gmail inbox in read-only mode.")
                status,ids=inbox.search(None,"SINCE",since,"FROM",address,"SUBJECT",'"RecruitFlow SMTP self-test"')
                if status!="OK":raise ValueError("Gmail search failed.")
                for identifier in ids[0].split()[-100:]:
                    status,data=inbox.fetch(identifier,"(BODY.PEEK[HEADER.FIELDS (FROM IN-REPLY-TO REFERENCES MESSAGE-ID)])")
                    if status!="OK":continue
                    for item in data:
                        if not isinstance(item,tuple):continue
                        msg=BytesParser(policy=policy.default).parsebytes(item[1])
                        if parseaddr(msg.get("From",""))[1].lower()!=address.lower():continue
                        references=(str(msg.get("In-Reply-To",""))+" "+str(msg.get("References",""))).split()
                        for record in pending:
                            if not record["replied"] and record["message_id"] in references:
                                record["replied"]=True;updated+=1
            self._put("self_tests.json",records)
            return {"updated":updated}
