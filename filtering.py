"""Time-aware C2C filtering; explicit rejection reasons."""
from datetime import datetime, timedelta
import re
from sources import utcnow
EMAIL=re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,63}(?![\w.-])")
CONTRACT=re.compile(r"\b(?:c2c|corp[-\s]+to[-\s]+corp|corporation[-\s]+to[-\s]+corporation)\b",re.I)
NO_C2C=re.compile(r"\b(?:no\s+c2c|not\s+(?:accepting|open to)\s+c2c|c2c\s+(?:not accepted|not allowed)|w\s*2\s+only|only\s+w\s*2|full[- ]time\s+(?:only|employment)|permanent\s+role)\b",re.I)
BENCH=re.compile(r"\b(?:hot\s*list|bench\s+sales|on\s+(?:my|our)\s+bench|(?:candidate|consultant)s?\s+available|available\s+(?:candidate|consultant)s?|marketing\s+(?:my|our)\s+consultant)\b",re.I)
TECHS=["Java","Spring Boot","REST APIs","PostgreSQL","SQL","Docker","Git","JUnit","Python","AWS","Kubernetes","React","Redis","Kafka","Microservices","JavaScript","FastAPI","Flask","Django","TypeScript","Node.js","Express","MongoDB","MySQL","Oracle","Azure","GCP","Spark","Airflow","Snowflake","Terraform","Jenkins","GitHub Actions","CI/CD","HTML","CSS","Next.js","C++","C#",".NET","Go","Rust","Ruby","PHP","Angular","Vue","Pandas","NumPy","TensorFlow","PyTorch","Selenium","Cypress","Playwright","GraphQL","gRPC","Linux","Bash","S3","Lambda","Elasticsearch","RabbitMQ","Flink","Hadoop","Scala","BigQuery","Power BI","Tableau","Maven","Gradle","Hibernate","Spring Security","OAuth","JWT","Kotlin","Swift"]
def has_term(text,term):
    return bool(re.search(r"(?<![\w])"+re.escape(term)+r"(?![\w])",text,re.I))
def extract_keywords(text):
    return [skill for skill in TECHS if has_term(text,skill)]
def score_job(post,candidate):
    requirements=extract_keywords(post["job_description"])
    matched=[s for s in requirements if any(x.casefold()==s.casefold() for x in candidate["skills"])]
    missing=[s for s in requirements if s not in matched]
    return {"match_score":round(100*len(matched)/len(requirements)) if requirements else None,"matched_skills":matched,"skill_gaps":missing,"score_basis":"Matched listed skills / recognized JD skills, not an ATS prediction"}
def evaluate(post, role="Java Developer", now=None):
    now=now or utcnow()
    dt=datetime.fromisoformat(post["posted_at"].replace("Z","+00:00"))
    desc=post["job_description"]; title=post["role"]
    text=title+" "+desc
    emails=sorted({e.lower().rstrip(".") for e in EMAIL.findall(desc) if ".." not in e and not any(label.startswith("-") or label.endswith("-") for label in e.split("@")[-1].split("."))})
    if not timedelta(0)<=now-dt<=timedelta(hours=24): reason="Outside last 24 hours"
    elif post["country"].strip().casefold() not in ("us","usa","united states","united states of america") or re.search(r"\b(?:india|canada|pune|noida|toronto|mumbai|bengaluru|bangalore|hyderabad|delhi|united kingdom|uk)\b",post["location"],re.I): reason="Non-US location"
    elif BENCH.search(text): reason="Bench sales / hotlist"
    elif NO_C2C.search(text) or not CONTRACT.search(text): reason="Not an eligible C2C engagement"
    elif not all(has_term(title,w) for w in role.split()): reason="Role mismatch"
    elif not emails: reason="No contact email in supplied post"
    elif len(emails)>1: reason="Multiple contacts; manual review required"
    else: reason=""
    return {**post,"recruiter_email":emails[0] if len(emails)==1 else "",
            "keywords":extract_keywords(desc),"status":"rejected" if reason else "matched",
            "reason":reason or "US • recent • C2C • target role"}
def search(posts, role="Java Developer", now=None):
    now=now or utcnow(); seen=set(); out=[]
    for p in sorted(posts,key=lambda p:datetime.fromisoformat(p["posted_at"]),reverse=True):
        item=evaluate(p,role,now)
        if item["status"]=="matched":
            key=item["recruiter_email"]
            if key in seen: item.update(status="rejected",reason="Duplicate recruiter in run")
            else: seen.add(key)
        out.append(item)
    return out
