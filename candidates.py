"""Local candidate registry. Real profiles require explicit consent attestation."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def validate_candidate(row):
    if not isinstance(row,dict):raise ValueError("Candidate must be an object.")
    for k in ("id","name","role","summary"):
        if not isinstance(row.get(k),str) or not row[k].strip() or len(row[k])>1000:raise ValueError("Candidate requires valid "+k)
    if not row["id"].replace("-","").replace("_","").isalnum() or len(row["id"])>40:raise ValueError("Invalid candidate ID.")
    skills=row.get("skills")
    if not isinstance(skills,list) or not skills or len(skills)>100 or not all(isinstance(s,str) and 0<len(s)<=80 for s in skills):raise ValueError("Provide up to 100 verified skills.")
    projects=row.get("projects")
    if not isinstance(projects,list) or len(projects)>30 or any(not isinstance(p,dict) or any(not isinstance(p.get(k),str) or not p[k] or len(p[k])>2000 for k in ("name","description")) for p in projects):raise ValueError("Invalid project list.")
    if row.get("fictional") is not True and row.get("consent_confirmed") is not True:raise ValueError("Real profile requires confirmed candidate consent.")
    return {k:row[k] for k in ("id","name","role","summary","skills","projects")}|{"fictional":row.get("fictional") is True,"consent_confirmed":row.get("consent_confirmed") is True,"note":str(row.get("note",""))[:1000]}
def list_candidates():
    base=json.loads((ROOT/"data/candidate.json").read_text(encoding="utf-8"))|{"id":"alex","fictional":True}
    others=json.loads((ROOT/"data/candidates.json").read_text(encoding="utf-8"))
    result=[validate_candidate(x) for x in [base,*others]]
    if len({x["id"] for x in result})!=len(result):raise ValueError("Candidate IDs must be unique.")
    return result
def get_candidate(candidate_id="alex"):
    candidate=next((x for x in list_candidates() if x["id"]==candidate_id),None)
    if candidate is None:raise ValueError("Unknown candidate.")
    return candidate
