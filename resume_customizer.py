"""Evidence-only tailoring: order existing skills and projects, never invent facts."""
import json
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from xml.sax.saxutils import escape
from filtering import has_term
from docx import Document
from ai_ranker import rank_demo_skills
from resume_template import fill_template,styled_pdf

ROOT=Path(__file__).resolve().parent
def load_candidate():
    return json.loads((ROOT/"data/candidate.json").read_text(encoding="utf-8"))
def tailor(candidate, job_text, allow_demo_ai=False):
    existing=candidate["skills"]
    matching=[s for s in existing if has_term(job_text,s)]
    ranked=matching+[s for s in existing if s not in matching]
    method="deterministic"
    if allow_demo_ai and matching and (candidate.get("fictional") is True or candidate.get("name")=="Alex Morgan (fictional)"):
        matching,method=rank_demo_skills(matching,job_text)
        ranked=matching+[s for s in existing if s not in matching]
    projects=sorted(candidate["projects"],key=lambda p:sum(has_term(p["description"],s) for s in matching),reverse=True)
    return {**candidate,"skills":ranked,"projects":projects,"matched_skills":matching,"tailoring_method":method}
def export_resume(candidate, job_text, folder, stem, allow_demo_ai=False):
    profile=tailor(candidate,job_text,allow_demo_ai); folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    template=ROOT/"data"/"templates"/(profile.get("id","default")+".docx")
    if not template.exists():template=ROOT/"data"/"templates"/"default.docx"
    docx_path=folder/(stem+".docx")
    fill_template(template,profile,docx_path)
    pdf=folder/(stem+".pdf")
    if styled_pdf(docx_path,pdf):
        profile["pdf_layout"]="Word template via LibreOffice"
        return profile,pdf
    profile["pdf_layout"]="Built-in PDF layout; Word template retained in DOCX"
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name="SectionRF",parent=styles["Heading2"],textColor=colors.HexColor("#157a73"),spaceBefore=14))
    parts=[Paragraph(escape(profile["name"]),styles["Title"]),Paragraph(escape(profile["role"]),styles["Normal"]),Spacer(1,12)]
    for heading,body in [("Professional summary",profile["summary"]),("Technical skills",", ".join(profile["skills"]))]:
        parts += [Paragraph(heading,styles["SectionRF"]),Paragraph(escape(body),styles["BodyText"])]
    parts.append(Paragraph("Project experience",styles["SectionRF"]))
    for p in profile["projects"]:
        parts += [Paragraph(escape(p["name"]),styles["Heading3"]),Paragraph(escape(p["description"]),styles["BodyText"])]
    parts += [Spacer(1,16),Paragraph(escape(profile.get("note","")),styles["Italic"])]
    pdf=folder/(stem+".pdf")
    SimpleDocTemplate(str(pdf),pagesize=A4,title="RecruitFlow candidate profile",author="RecruitFlow demo").build(parts)
    return profile,pdf
