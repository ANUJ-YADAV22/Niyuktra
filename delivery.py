"""Opt-in, single-recipient SMTP delivery and tightly scoped read-only IMAP sync.

An authorized operator must explicitly enable delivery and attest recipient permission.
No bulk sending, automatic follow-up dispatch, or test messages to real recipients.
"""
import os,smtplib,ssl,imaplib
from email.message import EmailMessage
from email import policy
from email.parser import BytesParser
from email.utils import make_msgid,format_datetime,parseaddr
from datetime import datetime,timedelta
from sources import utcnow
from filtering import EMAIL
def get_settings(env=None):
    env=os.environ if env is None else env
    address=env.get("GMAIL_EMAIL","").strip().lower()
    secret=env.get("GMAIL_APP_PASSWORD","").replace(" ","").strip()
    approved={x.strip().lower() for x in env.get("APPROVED_RECIPIENTS","").split(",") if x.strip()}
    if env.get("LIVE_DELIVERY_ENABLED")!="1" or not address.endswith("@gmail.com") or not secret or not approved:
        raise ValueError("Live delivery is disabled. Obtain employer authorization, approved recipients, and your own configured Gmail credentials.")
    if not EMAIL.fullmatch(address) or any(not EMAIL.fullmatch(x) for x in approved):raise ValueError("Invalid configured email address.")
    return address,secret,approved
def is_enabled(env=None):
    try:get_settings(env);return True
    except ValueError:return False

def dispatch(pipe,did,recipient,confirmation,permission,followup=False,env=None,now=None):
    if confirmation!="SEND APPROVED" or permission is not True:raise ValueError("Confirm recipient permission and type SEND APPROVED.")
    sender,secret,approved=get_settings(env)
    recipient=recipient.strip().lower()
    if recipient not in approved:raise ValueError("Recipient is not on the approved contact allowlist.")
    now=now or utcnow()
    with pipe.lock:
        drafts=pipe._get("drafts.json",[])
        d=next((x for x in drafts if x["draft_id"]==did),None)
        if d is None or d["recruiter_email"]!=recipient or d.get("fictional",True) or d["source"] not in ("authorised_import","approved_api"):
            raise ValueError("Only an eligible, approved source and a consented non-fictional candidate may be delivered.")
        history=pipe._history()
        if followup:
            record=next((x for x in history if x["draft_id"]==did and x["status"]=="sent_approved"),None)
            if not record or record["replied"] or record["followup_count"] or now-datetime.fromisoformat(record["timestamp"])<timedelta(days=7):
                raise ValueError("Follow-up is not eligible (requires 7 days, no reply and no prior follow-up).")
            subject="Re: "+d["subject"];body="Hello "+d["recruiter_name"]+",\n\nI am following up on the "+d["role"]+" C2C opportunity. "+("The candidate profile includes "+", ".join(d["matched_skills"])+"." if d["matched_skills"] else "")+" Please let me know if the position remains open.\n\nThank you,\n"+d["candidate"]
        else:
            if d["status"]!="draft" or any(h["recruiter_email"]==recipient and h.get("candidate_id",h["candidate"])==d["candidate_id"] for h in history):
                raise ValueError("Draft is not pending or this candidate/contact pair already has history.")
            subject=d["subject"];body=d["body"]
        message=EmailMessage();message["From"]=sender;message["To"]=recipient;message["Subject"]=subject;message["Date"]=format_datetime(now);message["Message-ID"]=make_msgid(domain="recruitflow.local")
        if followup:message["In-Reply-To"]=record["message_id"];message["References"]=record["message_id"]
        message.set_content(body)
        pdf=(pipe.root/"resumes"/d["pdf"]).read_bytes()
        message.add_attachment(pdf,maintype="application",subtype="pdf",filename="candidate_resume.pdf")
        # Record a conservative pending marker BEFORE network action. If the SMTP result
        # is ambiguous, the operator must investigate; do not automatically retry.
        pending=pipe._get("delivery_pending.json",[])
        if any(x["draft_id"]==did and x["followup"]==followup for x in pending):raise ValueError("A prior delivery outcome is unresolved. Check the sender mailbox before any retry.")
        pending.append({"draft_id":did,"followup":followup,"message_id":message["Message-ID"],"time":now.isoformat()})
        pipe._put("delivery_pending.json",pending)
        pipe.audit("Approved delivery requested",d["role"])
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com",465,timeout=20,context=ssl.create_default_context()) as smtp:
                smtp.login(sender,secret);smtp.send_message(message)
        except (OSError,smtplib.SMTPException) as exc:
            pipe.audit("Delivery outcome unresolved","Check sender mailbox; automatic retry blocked.")
            raise ValueError("Delivery did not complete successfully. Check sender mailbox; automatic retry is blocked.") from exc
        (pipe.root/"outbox"/(did+("-followup" if followup else "")+".eml")).write_bytes(message.as_bytes(policy=policy.SMTP))
        if followup:
            record.update(followup_count=1,last_followup_at=now.isoformat(),followup_message_id=message["Message-ID"])
        else:
            d["status"]="sent_approved"
            record={k:d[k] for k in ("draft_id","recruiter_name","recruiter_email","role","post_url","candidate","candidate_id","subject")}|{"status":"sent_approved","timestamp":now.isoformat(),"message_id":message["Message-ID"],"followup_count":0,"last_followup_at":"","replied":0,"followup_message_id":""}
            history.append(record);pipe._put("drafts.json",drafts)
        pipe._save_history(history)
        pipe._put("delivery_pending.json",[x for x in pending if not (x["draft_id"]==did and x["followup"]==followup)])
        pipe.audit("Approved SMTP accepted",d["role"])
        return record
def sync_approved(pipe,confirmation,permission,env=None):
    if confirmation!="SYNC APPROVED" or permission is not True:raise ValueError("Confirm access to approved mailbox and type SYNC APPROVED.")
    sender,secret,allow=get_settings(env)
    with pipe.lock:
        history=pipe._history();waiting=[h for h in history if h["status"]=="sent_approved" and not h["replied"] and h["recruiter_email"] in allow]
        if not waiting:return {"updated":0}
        updated=0
        try:
            with imaplib.IMAP4_SSL("imap.gmail.com",993,ssl_context=ssl.create_default_context(),timeout=15) as inbox:
                inbox.login(sender,secret)
                status,_=inbox.select("INBOX",readonly=True)
                if status!="OK":raise ValueError("Mailbox unavailable.")
                for h in waiting:
                    since=datetime.fromisoformat(h["timestamp"]).strftime("%d-%b-%Y")
                    status,ids=inbox.search(None,"SINCE",since,"FROM",h["recruiter_email"])
                    if status!="OK":continue
                    for identifier in ids[0].split()[-100:]:
                        status,data=inbox.fetch(identifier,"(BODY.PEEK[HEADER.FIELDS (FROM IN-REPLY-TO REFERENCES)])")
                        if status!="OK":continue
                        for item in data:
                            if not isinstance(item,tuple):continue
                            m=BytesParser(policy=policy.default).parsebytes(item[1])
                            if parseaddr(m.get("From",""))[1].lower()!=h["recruiter_email"]:continue
                            refs=(str(m.get("In-Reply-To",""))+" "+str(m.get("References",""))).split()
                            if not h["replied"] and (h["message_id"] in refs or h.get("followup_message_id") in refs):h["replied"]=1;updated+=1
        except (OSError,imaplib.IMAP4.error) as exc:raise ValueError("Approved mailbox sync failed; check your configuration.") from exc
        pipe._save_history(history);pipe.audit("Approved reply sync",str(updated))
        return {"updated":updated}
