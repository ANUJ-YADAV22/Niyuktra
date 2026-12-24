"""Local API fixtures and validation for a permitted JSON/CSV post feed."""
from datetime import datetime, timezone, timedelta
import re, json, csv
from pathlib import Path

UTC = timezone.utc
def utcnow():
    return datetime.now(UTC)

def sample_posts(now=None):
    now = now or utcnow()
    rows = [
        ("Ava Taylor","Java Developer","US","Dallas, TX",2,"Hiring Java Developer for C2C. Java, Spring Boot, REST APIs, PostgreSQL.","ava"),
        ("Jordan Lee","Senior Java Developer","US","New York, NY",5,"Immediate Java Developer C2C opening. Java, SQL, Docker, Git.","jordan"),
        ("Maya Chen","Java Backend Developer","US","Chicago, IL",9,"Corp-to-corp Java Backend Developer contract. Java, REST APIs, JUnit.","maya"),
        ("Sam Patel","Java Developer","US","Austin, TX",14,"Java Developer C2C contract. Spring Boot and PostgreSQL.","sam"),
        ("Ava Taylor","Java Developer","US","Dallas, TX",4,"Java Developer C2C. Java and Spring Boot.","ava"),
        ("Taylor Reed","Java Developer","US","Seattle, WA",27,"Java Developer C2C hiring. Java, SQL.","taylor"),
        ("Casey Wu","Java Developer","IN","Pune, India",3,"Java Developer C2C hiring.","casey"),
        ("Blair Kim","Java Developer","US","Boston, MA",3,"Java Developer W2 only. Full-time employment.","blair"),
        ("Drew Singh","Java Developer","US","Houston, TX",7,"Hotlist: consultants available on my bench. Java Developer C2C.","drew"),
        ("Riley Quinn","QA Engineer","US","Denver, CO",6,"Hiring QA Engineer C2C. Java Selenium testing.","riley"),
        ("Robin Park","Bench Sales Executive","US","Miami, FL",8,"Bench sales specialist needed for Java developer hotlist C2C.","robin"),
        ("Jamie Fox","Java Developer","US","Phoenix, AZ",12,"Hiring Java Developer C2C. Java and Spring Boot.",None),
        ("Morgan Davis","Java Developer","CA","Toronto, Canada",6,"Hiring Java Developer C2C. Java and SQL.","morgan"),
        ("Alex Rivera","Java Developer","US","San Jose, CA",1,"Java Developer C2C or W2. Java, Spring Boot, Docker.","rivera"),
        ("Zoe White","Java Developer","US","Raleigh, NC",4,"Java Developer full-time permanent role; no C2C.","zoe")
    ]
    return [{"id":f"demo-{i+1:02d}","recruiter_name":name,"role":role,"country":country,"location":loc,
             "posted_at":(now-timedelta(hours=age)).isoformat(), "post_url":f"https://example.invalid/post/{i+1}",
             "job_description":desc+(f" Contact: {email}@example.invalid" if email else ""),
             "source":"synthetic_demo"} for i,(name,role,country,loc,age,desc,email) in enumerate(rows)]

FIELDS=("id","recruiter_name","role","country","location","posted_at","post_url","job_description")
def validate_posts(rows):
    if not isinstance(rows,list) or len(rows)>500:
        raise ValueError("Feed must be a list of at most 500 posts.")
    result=[]; ids=set()
    for index,row in enumerate(rows):
        if not isinstance(row,dict) or any(not isinstance(row.get(k),str) or not row[k].strip() for k in FIELDS):
            raise ValueError(f"Post {index+1}: every required field must be a non-empty string: {', '.join(FIELDS)}")
        clean={k:row[k].strip() for k in FIELDS}
        if len(clean["job_description"])>20000 or any(len(clean[k])>500 for k in FIELDS if k!="job_description"):
            raise ValueError(f"Post {index+1} exceeds field length limits.")
        if clean["id"] in ids: raise ValueError("Feed post IDs must be unique.")
        ids.add(clean["id"])
        dt=datetime.fromisoformat(clean["posted_at"].replace("Z","+00:00"))
        if dt.tzinfo is None: raise ValueError("posted_at must include a time zone.")
        clean["posted_at"]=dt.astimezone(UTC).isoformat()
        clean["source"]="authorised_import"
        result.append(clean)
    return result

def read_feed(path):
    p=Path(path)
    with p.open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f)) if p.suffix.lower()==".csv" else json.load(f)
    return validate_posts(rows)

def sample_candidate_posts(role,now=None):
    if role.casefold()=="java developer":return sample_posts(now)
    now=now or utcnow()
    tech="Python, FastAPI, PostgreSQL, Docker" if "python" in role.casefold() else "Python, SQL, Spark, Airflow, AWS"
    template=sample_posts(now)
    return [x|{"id":x["id"]+"-"+role.lower().replace(" ","-"),"role":role if x["role"] in ("Java Developer","Senior Java Developer","Java Backend Developer") else x["role"],
               "job_description":x["job_description"].replace("Java Developer",role).replace("Java Backend Developer",role).replace("Java, Spring Boot, REST APIs, PostgreSQL",tech).replace("Java, SQL, Docker, Git",tech).replace("Java, REST APIs, JUnit",tech).replace("Spring Boot and PostgreSQL",tech).replace("Java, Spring Boot, Docker",tech)} for x in template]
