import unittest,tempfile
from unittest.mock import patch
from fastapi.testclient import TestClient
import api
from pipeline import Pipeline
class APITests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.patch=patch.object(api,"pipeline",Pipeline(self.temp.name));self.patch.start();self.client=TestClient(api.app)
    def tearDown(self):
        self.client.close();self.patch.stop();self.temp.cleanup()
    def test_api_end_to_end(self):
        self.assertEqual(self.client.get("/").status_code,200)
        posts=self.client.get("/api/demo/posts").json()
        self.assertEqual(len(posts),15)
        r=self.client.post("/api/search",json={"role":"Java Developer"}).json()["results"]
        match=next(x for x in r if x["status"]=="matched")
        d=self.client.post("/api/drafts",json={"job_id":match["id"]}).json()
        self.assertEqual(self.client.post("/api/approve-test",json={"draft_id":d["draft_id"],"confirmation":"bad"}).status_code,400)
        self.assertEqual(self.client.post("/api/approve-test",json={"draft_id":d["draft_id"],"confirmation":"SEND TEST"}).status_code,200)
        self.assertEqual(self.client.get("/api/download/pdf/"+d["draft_id"]).content[:4],b"%PDF")
        self.assertEqual(self.client.get("/api/download/eml/"+d["draft_id"]).status_code,200)
        self.assertEqual(self.client.post("/api/demo/reply",json={"draft_id":d["draft_id"]}).json()["updated"],1)
        self.assertEqual(self.client.get("/api/export/report").status_code,200)
        self.assertEqual(self.client.get("/api/export/recruiters").status_code,200)
        self.assertEqual(self.client.get("/docs").status_code,200)
    def test_import_requires_permission(self):
        posts=self.client.get("/api/demo/posts").json()
        self.assertEqual(self.client.post("/api/search",json={"posts":posts}).status_code,400)
        self.assertEqual(self.client.post("/api/search",json={"posts":posts,"authorised":True}).status_code,200)
if __name__=="__main__":unittest.main()
