"""CLI for assignment workflow. No real LinkedIn scraping or cold outreach."""
import argparse
from pipeline import Pipeline
from sources import read_feed
from approved_feed import fetch_posts
from delivery import dispatch,sync_approved
from candidates import get_candidate,list_candidates
from analytics import write_report
from config import load_env
from pathlib import Path
def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command")
    serve=sub.add_parser("serve");serve.add_argument("--port",type=int,default=8000)
    search=sub.add_parser("search");search.add_argument("--role",default="Java Developer");search.add_argument("--feed");search.add_argument("--authorised",action="store_true");search.add_argument("--candidate",default="alex");search.add_argument("--approved-api",action="store_true")
    draft=sub.add_parser("draft");draft.add_argument("job_id")
    approve=sub.add_parser("approve");approve.add_argument("draft_id")
    follow=sub.add_parser("followups");follow.add_argument("--days",type=int,default=7)
    rep=sub.add_parser("reply");rep.add_argument("draft_id")
    gmail=sub.add_parser("gmail-self-test");gmail.add_argument("draft_id")
    live=sub.add_parser("approved-delivery");live.add_argument("draft_id");live.add_argument("recipient");live.add_argument("--permission",action="store_true");live.add_argument("--followup",action="store_true")
    for cmd in ["sync","report","status","demo","gmail-sync-self-test","candidates","sync-approved"]:sub.add_parser(cmd)
    a=p.parse_args();load_env();pipe=Pipeline()
    if a.command in (None,"serve"):
        import uvicorn
        uvicorn.run("api:app",host="127.0.0.1",port=getattr(a,"port",8000));return
    try:
        if a.command=="search":
            if a.feed and not a.authorised:raise ValueError("Use --authorised only for data you have permission to process.")
            results=pipe.run_search(fetch_posts(a.role,a.authorised) if a.approved_api else (read_feed(a.feed) if a.feed else None),a.role,candidate_id=a.candidate)
            for r in results:print(f"{r['id']:15} {r['status']:9} {r['role']:25} {r['reason']}")
        elif a.command=="draft":print(pipe.draft(a.job_id))
        elif a.command=="approve":print(pipe.approve(a.draft_id,input("Type SEND TEST to save a local .eml: ")))
        elif a.command=="followups":print("Local follow-ups:",pipe.followups(a.days))
        elif a.command=="reply":print("Test replies synced:",pipe.simulate_reply(a.draft_id))
        elif a.command=="sync":print("Replies synced:",pipe.sync_replies())
        elif a.command=="gmail-self-test":print(pipe.gmail_self_test(a.draft_id,input("Send one diagnostic to configured Gmail itself? Type SEND TO MYSELF: ")))
        elif a.command=="gmail-sync-self-test":print(pipe.gmail_sync_self_test(input("Read only self-test reply headers? Type SYNC MY TEST: ")))
        elif a.command=="candidates":
            for c in list_candidates():print(c["id"],c["name"],c["role"])
        elif a.command=="approved-delivery":
            print("Review recipient, draft contents and PDF before sending. Target:",a.recipient)
            print(dispatch(pipe,a.draft_id,a.recipient,input("Type SEND APPROVED: "),a.permission,a.followup))
        elif a.command=="sync-approved":print(sync_approved(pipe,input("Type SYNC APPROVED: "),input("Permission to read approved reply headers? Type yes: ")=="yes"))
        elif a.command=="report":print(write_report(pipe))
        elif a.command=="status":
            s=pipe.status();print("Posts:",len(s["results"]),"Drafts:",len(s["drafts"]),"Test history:",len(s["history"]))
        elif a.command=="demo":
            results=pipe.run_search();matched=[r for r in results if r["status"]=="matched"];print(f"Evaluated {len(results)} posts; {len(matched)} eligible.")
            h=pipe.status()["history"]
            first=next((r for r in matched if not any(x["recruiter_email"]==r["recruiter_email"] for x in h)),None)
            if first:
                d=pipe.draft(first["id"]);print("Draft:",d["subject"]);print(pipe.approve(d["draft_id"],"SEND TEST")["status"])
                print("Simulated replies:",pipe.simulate_reply(d["draft_id"]))
            else:print("All demo matches already have test history.")
            print("Report:",write_report(pipe))
    except (ValueError,OSError) as e:p.exit(2,f"Error: {e}\n")
if __name__=="__main__":main()
