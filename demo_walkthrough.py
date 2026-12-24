"""Generate an isolated fictional walkthrough including an aged test and threaded follow-up."""
from datetime import timedelta
from pathlib import Path
from pipeline import Pipeline
from sources import utcnow
from analytics import write_report
def walkthrough(output):
    pipe=Pipeline(output);now=utcnow()
    results=pipe.run_search(now=now)
    matches=[x for x in results if x["status"]=="matched"]
    first=pipe.draft(matches[0]["id"])
    second=pipe.draft(matches[1]["id"])
    pipe.approve(first["draft_id"],"SEND TEST",now-timedelta(days=8))
    pipe.approve(second["draft_id"],"SEND TEST",now)
    pipe.followups(7,now)
    pipe.simulate_reply(second["draft_id"])
    write_report(pipe)
    return pipe.status()
if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",default="walkthrough_output")
    args=parser.parse_args()
    if Path(args.output).exists():
        parser.error("Use a fresh output directory to avoid mixing walkthrough data.")
    state=walkthrough(args.output)
    print("Posts",len(state["results"]),"Eligible",sum(x["status"]=="matched" for x in state["results"]),"Test outreach",len(state["history"]),"Test follow-ups",sum(x["followup_count"] for x in state["history"]),"Test replies",sum(x["replied"] for x in state["history"]))
