import unittest,tempfile,json,os
from unittest.mock import patch
from datetime import datetime,timezone,timedelta
from pathlib import Path
from email import policy
from email.parser import BytesParser
from pipeline import Pipeline
from filtering import search,evaluate
from sources import sample_posts,validate_posts
from resume_customizer import tailor,load_candidate
from ai_ranker import validate_order
from linkedin_auth import LinkedInAuth
from analytics import write_report

NOW=datetime(2026,12,24,10,0,tzinfo=timezone.utc)
class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Pipeline(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def test_filter_counts_and_reasons(self):
        result=search(sample_posts(NOW),now=NOW)
        self.assertEqual(len(result),15)
        self.assertEqual(sum(x["status"]=="matched" for x in result),5)
        checks={x["id"]:x for x in result}
        for code,reason in [("demo-05","Duplicate recruiter"),("demo-06","Outside"),("demo-07","Non-US"),("demo-08","Not an eligible"),("demo-09","Bench"),("demo-10","Role mismatch"),("demo-11","Bench"),("demo-12","No contact"),("demo-13","Non-US"),("demo-15","Not an eligible")]:
            self.assertIn(reason,checks[code]["reason"])
        self.assertEqual(checks["demo-14"]["status"],"matched")
    def test_boundary_and_future(self):
        p=sample_posts(NOW)[0]
        self.assertEqual(evaluate(p|{"posted_at":(NOW-timedelta(hours=24)).isoformat()},now=NOW)["status"],"matched")
        self.assertEqual(evaluate(p|{"posted_at":(NOW+timedelta(seconds=1)).isoformat()},now=NOW)["status"],"rejected")
    def test_role_uses_title_not_description(self):
        p=sample_posts(NOW)[0]|{"role":"QA Engineer","job_description":"Java Developer C2C ava@example.invalid"}
        self.assertIn("Role mismatch",evaluate(p,now=NOW)["reason"])
    def test_feed_validation(self):
        row=sample_posts(NOW)[0]
        self.assertEqual(validate_posts([row])[0]["source"],"authorised_import")
        with self.assertRaises(ValueError):validate_posts([row,row])
        with self.assertRaises(ValueError):validate_posts([row|{"posted_at":"2026-12-24T10:00:00"}])
    def test_truthful_tailor(self):
        candidate=load_candidate();t=tailor(candidate,"Java, SQL, SAP, Rust")
        self.assertEqual(t["matched_skills"],["Java","SQL"])
        self.assertEqual(set(t["skills"]),set(candidate["skills"]))
        self.assertEqual(t["summary"],candidate["summary"])
        self.assertEqual({x["description"] for x in t["projects"]},{x["description"] for x in candidate["projects"]})
    def test_ai_whitelist(self):
        self.assertEqual(validate_order(["SQL","Java"],["Java","SQL"]),["SQL","Java"])
        with self.assertRaises(ValueError):validate_order(["Rust","SQL"],["Java","SQL"])
    def test_draft_and_review(self):
        self.p.run_search(sample_posts(NOW),now=NOW);d=self.p.draft("demo-01")
        self.assertEqual(self.p.draft("demo-01")["draft_id"],d["draft_id"])
        self.assertTrue((self.p.root/"resumes"/d["pdf"]).read_bytes().startswith(b"%PDF"))
        self.assertTrue((self.p.root/"resumes"/(d["draft_id"]+".docx")).exists())
        with self.assertRaises(ValueError):self.p.approve(d["draft_id"],"yes",NOW)
        h=self.p.approve(d["draft_id"],"SEND TEST",NOW)
        msg=BytesParser(policy=policy.default).parsebytes((self.p.root/"outbox"/(d["draft_id"]+".eml")).read_bytes())
        self.assertEqual(msg["To"],"test-inbox@example.invalid")
        self.assertEqual(msg["Message-ID"],h["message_id"])
        self.assertEqual(len(list(msg.iter_attachments())),1)
        with self.assertRaises(ValueError):self.p.approve(d["draft_id"],"SEND TEST")
        with self.assertRaises(ValueError):self.p.draft("demo-01")
    def test_followup_thread_and_reply(self):
        self.p.run_search(sample_posts(NOW),now=NOW)
        d=self.p.draft("demo-01");h=self.p.approve(d["draft_id"],"SEND TEST",NOW)
        self.assertEqual(self.p.followups(7,NOW+timedelta(days=6)),0)
        self.assertEqual(self.p.followups(7,NOW+timedelta(days=7)),1)
        self.assertEqual(self.p.followups(7,NOW+timedelta(days=8)),0)
        msg=BytesParser(policy=policy.default).parsebytes((self.p.root/"outbox"/(d["draft_id"]+"-followup.eml")).read_bytes())
        self.assertEqual(msg["In-Reply-To"],h["message_id"])
        self.assertEqual(msg["References"],h["message_id"])
        self.assertEqual(self.p.simulate_reply(d["draft_id"]),1)
        self.assertEqual(self.p.sync_replies(),0)
        self.assertEqual(self.p.status()["history"][0]["replied"],1)
    def test_reply_prevents_followup(self):
        self.p.run_search(sample_posts(NOW),now=NOW);d=self.p.draft("demo-01");self.p.approve(d["draft_id"],"SEND TEST",NOW)
        self.p.simulate_reply(d["draft_id"])
        self.assertEqual(self.p.followups(7,NOW+timedelta(days=10)),0)
    def test_csv_and_report(self):
        self.p.run_search(sample_posts(NOW),now=NOW)
        self.assertTrue((self.p.root/"recruiters.csv").exists())
        self.assertIn("Recruitment pipeline analysis",write_report(self.p).read_text())
    def test_oauth_disabled(self):
        with patch.dict(os.environ,{"LINKEDIN_CLIENT_ID":"","LINKEDIN_CLIENT_SECRET":""}):
            self.assertFalse(LinkedInAuth().configured())
            with self.assertRaises(ValueError):LinkedInAuth().begin()
    def test_oauth_state_mismatch(self):
        with self.assertRaises(ValueError):LinkedInAuth().finish("code","wrong","cookie")
    def test_gmail_diagnostic_only_to_self(self):
        self.p.run_search(sample_posts(NOW),now=NOW);d=self.p.draft("demo-01");self.p.approve(d["draft_id"],"SEND TEST",NOW)
        with patch("pipeline.smtplib.SMTP_SSL") as smtp:
            self.p.gmail_self_test(d["draft_id"],"SEND TO MYSELF",{"GMAIL_EMAIL":"test@gmail.com","GMAIL_APP_PASSWORD":"test"})
            sent=smtp.return_value.__enter__.return_value.send_message.call_args.args[0]
            self.assertEqual(sent["To"],"test@gmail.com");self.assertEqual(sent["From"],"test@gmail.com")
    def test_gmail_self_reply_readonly(self):
        message_id="<test-message@example.invalid>"
        self.p._put("self_tests.json",[{"message_id":message_id,"date":NOW.isoformat(),"replied":False}])
        with patch("pipeline.imaplib.IMAP4_SSL") as connection:
            inbox=connection.return_value.__enter__.return_value
            inbox.select.return_value=("OK",[])
            inbox.search.return_value=("OK",[b"1"])
            inbox.fetch.return_value=("OK",[(b"1",b"From: test@gmail.com\r\nIn-Reply-To: <test-message@example.invalid>\r\n\r\n")])
            result=self.p.gmail_sync_self_test("SYNC MY TEST",{"GMAIL_EMAIL":"test@gmail.com","GMAIL_APP_PASSWORD":"test"})
            self.assertEqual(result["updated"],1)
            inbox.select.assert_called_once_with("INBOX",readonly=True)
            self.assertEqual(self.p.gmail_sync_self_test("SYNC MY TEST",{"GMAIL_EMAIL":"test@gmail.com","GMAIL_APP_PASSWORD":"test"})["updated"],0)
if __name__=="__main__":unittest.main()
