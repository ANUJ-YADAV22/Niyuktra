"""RecruitFlow API and browser UI. Run on loopback only."""
from pathlib import Path
from fastapi import FastAPI,HTTPException,Request,Response
from fastapi.responses import FileResponse,RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Any
from pipeline import Pipeline
from sources import sample_posts,validate_posts,sample_candidate_posts
from candidates import list_candidates,get_candidate
from filtering import search,score_job
from approved_feed import configured as feed_configured,fetch_posts
from delivery import is_enabled,dispatch,sync_approved
from analytics import write_report
from config import load_env
from linkedin_auth import LinkedInAuth

load_env()
ROOT=Path(__file__).resolve().parent
app=FastAPI(title="RecruitFlow C2C API",version="2.0.0",description="Local C2C workspace with source validation, candidate matching, test delivery and opt-in approved individual delivery.")
app.mount("/static",StaticFiles(directory=ROOT/"static"),name="static")
pipeline=Pipeline();auth=LinkedInAuth()
class SearchInput(BaseModel):
    role:str=Field(default="Java Developer",min_length=1,max_length=100)
    posts:list[dict[str,Any]]|None=None
    authorised:bool=False
    candidate_id:str="alex"
    source:str="demo"
class DraftInput(BaseModel):
    job_id:str
    template:str|None=None
class ApproveInput(BaseModel):
    draft_id:str
    confirmation:str=""
class FollowInput(BaseModel):
    days:int=7
class DeliveryInput(BaseModel):
    draft_id:str
    recipient:str
    confirmation:str=""
    permission:bool=False
    followup:bool=False
class SyncInput(BaseModel):
    confirmation:str=""
    permission:bool=False
class ReplyInput(BaseModel):
    draft_id:str
def apply(fn):
    try:return fn()
    except (ValueError,KeyError,TypeError) as e:raise HTTPException(400,detail=str(e))
@app.get("/",include_in_schema=False)
def home():return FileResponse(ROOT/"static/index.html")
@app.get("/api/status")
def status():return pipeline.status()|{"oauth_configured":auth.configured(),"feed_configured":feed_configured(),"delivery_enabled":is_enabled()}
@app.get("/api/demo/posts")
def demo_posts():return sample_posts()
@app.get("/api/template")
def template():return {"template":(ROOT/"data/template.txt").read_text()}
@app.post("/api/search")
def search_posts(body:SearchInput):
    if body.posts is not None and not body.authorised:raise HTTPException(400,"Confirm permission to use imported data.")
    if body.source not in ("demo","import","approved_api"):raise HTTPException(400,"Unknown source.")
    if body.source=="import" and body.posts is None:raise HTTPException(400,"Attach an approved post feed.")
    def run():
        posts=fetch_posts(body.role,body.authorised) if body.source=="approved_api" else (validate_posts(body.posts) if body.posts is not None else None)
        return {"results":pipeline.run_search(posts,body.role,candidate_id=body.candidate_id)}
    return apply(run)
@app.get("/api/candidates")
def candidates():return apply(lambda:{"candidates":list_candidates()})
@app.post("/api/batch-preview")
def batch_preview():
    def run():
        summaries=[]
        for candidate in list_candidates():
            rows=search(sample_candidate_posts(candidate["role"]),candidate["role"])
            matched=[x for x in rows if x["status"]=="matched"]
            scores=[score_job(x,candidate)["match_score"] for x in matched];scores=[s for s in scores if s is not None]
            summaries.append({"candidate_id":candidate["id"],"name":candidate["name"],"role":candidate["role"],"evaluated":len(rows),"matched":len(matched),"average_match":round(sum(scores)/len(scores)) if scores else None})
        return {"summaries":summaries,"source":"synthetic_demo"}
    return apply(run)
@app.post("/api/delivery/approved")
def approved_delivery(body:DeliveryInput):return apply(lambda:dispatch(pipeline,body.draft_id,body.recipient,body.confirmation,body.permission,body.followup))
@app.post("/api/delivery/sync")
def approved_sync(body:SyncInput):return apply(lambda:sync_approved(pipeline,body.confirmation,body.permission))
@app.post("/api/drafts")
def drafts(body:DraftInput):return apply(lambda:pipeline.draft(body.job_id,body.template))
@app.post("/api/approve-test")
def approve(body:ApproveInput):return apply(lambda:pipeline.approve(body.draft_id,body.confirmation))
@app.post("/api/followups")
def followups(body:FollowInput):return apply(lambda:{"saved":pipeline.followups(body.days)})
@app.post("/api/demo/reply")
def reply_demo(body:ReplyInput):return apply(lambda:{"updated":pipeline.simulate_reply(body.draft_id)})
@app.post("/api/sync-replies")
def sync():return {"updated":pipeline.sync_replies()}
@app.get("/api/export/{kind}")
def export(kind:str):
    if kind=="report":path=write_report(pipeline)
    elif kind=="recruiters":path=pipeline.root/"recruiters.csv"
    elif kind=="history":path=pipeline.root/"email_sent_history.csv"
    else:raise HTTPException(404)
    if not path.exists():raise HTTPException(404,"Run a search or generate a test email first.")
    return FileResponse(path,filename=path.name)
@app.get("/api/download/{kind}/{draft_id}")
def download(kind:str,draft_id:str):
    if len(draft_id)!=32 or any(c not in "0123456789abcdef" for c in draft_id):raise HTTPException(404)
    mapping={"pdf":("resumes",".pdf"),"docx":("resumes",".docx"),"eml":("outbox",".eml"),"followup":("outbox","-followup.eml")}
    if kind not in mapping:raise HTTPException(404)
    folder,ext=mapping[kind];path=pipeline.root/folder/(draft_id+ext)
    if not path.exists():raise HTTPException(404)
    return FileResponse(path,filename=path.name)
@app.get("/auth/linkedin",include_in_schema=False)
def linkedin_connect(request:Request):
    url,state=apply(auth.begin)
    response=RedirectResponse(url,status_code=303)
    response.set_cookie("oauth_state",state,max_age=600,httponly=True,samesite="lax",secure=request.url.scheme=="https")
    return response
@app.get("/auth/callback",include_in_schema=False)
def linkedin_callback(request:Request,code:str="",state:str=""):
    try:auth.finish(code,state,request.cookies.get("oauth_state"))
    except Exception:
        response=RedirectResponse("/?oauth=failed",status_code=303)
    else:response=RedirectResponse("/?oauth=success",status_code=303)
    response.delete_cookie("oauth_state")
    return response
