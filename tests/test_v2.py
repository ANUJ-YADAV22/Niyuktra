import unittest,tempfile,json,os
from datetime import datetime,timezone,timedelta
from unittest.mock import patch,MagicMock
from pathlib import Path
from docx import Document
from fastapi.testclient import TestClient
from pipeline import Pipeline
from approved_feed import fetch_posts
from candidates import get_candidate,validate_candidate
from filtering import score_job
from sources import sample_posts
from delivery import dispatch,sync_approved
from resume_template import fill_template
import api
NOW=datetime(2026,12,24,10,tzinfo=timezone.utc)
ENV={"LIVE_DELIVERY_ENABLED":"1","GMAIL_EMAIL":"sender@gmail.com","GMAIL_APP_PASSWORD":"mock-password","APPROVED_RECIPIENTS":"approved@example.invalid"}
class V2Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.p=Pipeline(self.temp.name)
    def tearDown(self):self.temp.cleanup()
    def test_candidate_validation(self):
        with self.assertRaises(ValueError):validate_candidate(get_candidate("alex")|{"fictional":False})
    def test_candidate_specific_search(self):
        rows=self.p.run_search(role="Python Developer",candidate_id="mira",now=NOW)
        matches=[x for x in rows if x["status"]=="matched"]
        self.assertEqual(len(matches),5);self.assertEqual(matches[0]["candidate_id"],"mira")
        d=self.p.draft(matches[0]["id"]);self.assertIn("Mira Shah",d["candidate"])
        self.assertEqual(d["candidate_id"],"mira");self.assertGreater(d["match_score"],0)
        self.assertIn("Draft created",[x["event"] for x in self.p.status()["audit"]])
    def test_score_exact_and_missing(self):
        score=score_job({"job_description":"Java and Kafka"},get_candidate("alex"))
        self.assertEqual(score["match_score"],50);self.assertEqual(score["skill_gaps"],["Kafka"])
    def test_approve_feed_guard_and_query(self):
        with self.assertRaises(ValueError):fetch_posts("Java Developer",False,{"APPROVED_FEED_URL":"https://example.invalid/api"})
        with self.assertRaises(ValueError):fetch_posts("Java Developer",True,{"APPROVED_FEED_URL":"http://example.invalid"})
        op=MagicMock();op.open.return_value.__enter__.return_value.read.return_value=json.dumps({"posts":sample_posts(NOW)}).encode()
        result=fetch_posts("Java Developer",True,{"APPROVED_FEED_URL":"https://example.invalid/api","APPROVED_FEED_TOKEN":"mock"},op)
        req=op.open.call_args.args[0];self.assertIn("hours=24",req.full_url);self.assertEqual(req.headers["Authorization"],"Bearer mock")
        self.assertEqual(result[0]["source"],"approved_api")
    def prepare_live(self):
        job=sample_posts(NOW)[0]|{"source":"approved_api","job_description":"Java Developer C2C Java. Contact approved@example.invalid"}
        candidate=get_candidate("alex")|{"id":"real","name":"Approved Candidate","fictional":False,"consent_confirmed":True}
        with patch("pipeline.get_candidate",return_value=candidate):
            self.p.run_search([job],now=NOW,candidate_id="real");d=self.p.draft(job["id"])
        return d
    def test_live_blocks_fictional_and_wrong_recipient(self):
        self.p.run_search(now=NOW);d=self.p.draft("demo-01")
        with self.assertRaises(ValueError):dispatch(self.p,d["draft_id"],"approved@example.invalid","SEND APPROVED",True,env=ENV)
        real=self.prepare_live()
        with self.assertRaises(ValueError):dispatch(self.p,real["draft_id"],"not-allowed@example.invalid","SEND APPROVED",True,env=ENV)
        with self.assertRaises(ValueError):dispatch(self.p,real["draft_id"],"approved@example.invalid","SEND APPROVED",False,env=ENV)
    def test_approved_smtp_and_thread_and_dedup(self):
        d=self.prepare_live()
        with patch("delivery.smtplib.SMTP_SSL") as smtp:
            r=dispatch(self.p,d["draft_id"],"approved@example.invalid","SEND APPROVED",True,env=ENV,now=NOW)
            m=smtp.return_value.__enter__.return_value.send_message.call_args.args[0]
            self.assertEqual(m["To"],"approved@example.invalid");self.assertEqual(len(list(m.iter_attachments())),1)
            self.assertEqual(r["status"],"sent_approved")
            with self.assertRaises(ValueError):dispatch(self.p,d["draft_id"],"approved@example.invalid","SEND APPROVED",True,env=ENV,now=NOW)
            with self.assertRaises(ValueError):dispatch(self.p,d["draft_id"],"approved@example.invalid","SEND APPROVED",True,True,env=ENV,now=NOW)
            follow=dispatch(self.p,d["draft_id"],"approved@example.invalid","SEND APPROVED",True,True,env=ENV,now=NOW+timedelta(days=7))
            m=smtp.return_value.__enter__.return_value.send_message.call_args.args[0]
            self.assertEqual(m["In-Reply-To"],r["message_id"]);self.assertEqual(follow["followup_count"],1)
    def test_ambiguous_delivery_blocks_retry(self):
        d=self.prepare_live()
        with patch("delivery.smtplib.SMTP_SSL",side_effect=OSError("mock timeout")) as smtp:
            for _ in range(2):
                with self.assertRaises(ValueError):dispatch(self.p,d["draft_id"],"approved@example.invalid","SEND APPROVED",True,env=ENV,now=NOW)
            self.assertEqual(smtp.call_count,1)
    def test_readonly_imap_exact_sender_and_thread(self):
        d=self.prepare_live()
        with patch("delivery.smtplib.SMTP_SSL"):
            h=dispatch(self.p,d["draft_id"],"approved@example.invalid","SEND APPROVED",True,env=ENV,now=NOW)
        with patch("delivery.imaplib.IMAP4_SSL") as cn:
            inbox=cn.return_value.__enter__.return_value;inbox.select.return_value=("OK",[]);inbox.search.return_value=("OK",[b"1"])
            inbox.fetch.return_value=("OK",[(b"1",("From: approved@example.invalid\r\nIn-Reply-To: "+h["message_id"]+"\r\n\r\n").encode())])
            self.assertEqual(sync_approved(self.p,"SYNC APPROVED",True,env=ENV)["updated"],1);inbox.select.assert_called_once_with("INBOX",readonly=True)
            self.assertEqual(sync_approved(self.p,"SYNC APPROVED",True,env=ENV)["updated"],0)
    def test_docx_template_format(self):
        self.p.run_search(now=NOW);d=self.p.draft("demo-01");doc=Document(self.p.root/"resumes"/(d["draft_id"]+".docx"))
        self.assertTrue(doc.paragraphs[1].runs[0].bold);self.assertNotIn("{{", "\n".join(p.text for p in doc.paragraphs))
    def test_api_batch_preview_and_candidates(self):
        with patch.object(api,"pipeline",self.p):
            client=TestClient(api.app)
            self.assertEqual(len(client.get("/api/candidates").json()["candidates"]),3)
            batch=client.post("/api/batch-preview").json()
            self.assertEqual(len(batch["summaries"]),3);self.assertEqual(self.p.status()["history"],[])
            self.assertEqual(client.post("/api/search",json={"source":"approved_api","authorised":False}).status_code,400)
            r=client.post("/api/search",json={"candidate_id":"mira","role":"Python Developer"}).json()
            self.assertEqual(sum(x["status"]=="matched" for x in r["results"]),5)
if __name__=="__main__":unittest.main()
