"""Template-based DOCX generation preserving run/paragraph/table styles."""
from pathlib import Path
from docx import Document
from docx.shared import Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import os,shutil,subprocess,tempfile
ROOT=Path(__file__).resolve().parent
def create_default_template(path):
    doc=Document()
    section=doc.sections[0]
    section.top_margin=Pt(54);section.bottom_margin=Pt(54);section.left_margin=Pt(54);section.right_margin=Pt(54)
    normal=doc.styles["Normal"];normal.font.name="Calibri";normal.font.size=Pt(11)
    for name in ["Title","Heading 1","Heading 2"]:
        style=doc.styles[name];style.font.name="Calibri";style.font.color.rgb=RGBColor.from_string("176A62")
    doc.add_heading("{{NAME}}",0);doc.add_paragraph("{{ROLE}}").runs[0].bold=True
    for heading,key in [("PROFESSIONAL SUMMARY","SUMMARY"),("TECHNICAL SKILLS","SKILLS"),("PROJECT EXPERIENCE","PROJECTS")]:
        doc.add_heading(heading,1);doc.add_paragraph("{{"+key+"}}")
    note=doc.add_paragraph("{{NOTE}}");note.runs[0].italic=True;note.runs[0].font.size=Pt(9)
    Path(path).parent.mkdir(parents=True,exist_ok=True);doc.save(path)
def paragraphs(doc):
    yield from doc.paragraphs
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                yield from cell.paragraphs
def fill_template(path,profile,out):
    doc=Document(path)
    values={"NAME":profile["name"],"ROLE":profile["role"],"SUMMARY":profile["summary"],"SKILLS":", ".join(profile["skills"]),"PROJECTS":"\n".join(p["name"]+" — "+p["description"] for p in profile["projects"]),"NOTE":profile.get("note","")}
    found=set()
    for p in paragraphs(doc):
        for run in p.runs:
            for key,value in values.items():
                token="{{"+key+"}}"
                if token in run.text:
                    # Same run properties stay attached to replacement text.
                    run.text=run.text.replace(token,value);found.add(key)
    if not set(("NAME","ROLE","SUMMARY","SKILLS","PROJECTS")).issubset(found):raise ValueError("DOCX template is missing required placeholders. Keep each placeholder in one formatted run.")
    doc.save(out)
def styled_pdf(docx_path,pdf_path):
    # Opt-in LibreOffice, with isolated profile so concurrent conversions do not share state.
    if os.environ.get("ENABLE_TEMPLATE_PDF")!="1":return False
    exe=os.environ.get("SOFFICE_PATH") or shutil.which("soffice")
    if not exe:return False
    with tempfile.TemporaryDirectory() as temp:
        base=Path(temp)
        args=[exe,"-env:UserInstallation="+(base/"profile").as_uri(),"--headless","--convert-to","pdf","--outdir",str(base),str(Path(docx_path).resolve())]
        try:
            subprocess.run(args,check=True,timeout=30,capture_output=True)
            generated=base/(Path(docx_path).stem+".pdf")
            if generated.exists() and generated.read_bytes().startswith(b"%PDF"):
                shutil.copyfile(generated,pdf_path);return True
        except (OSError,subprocess.SubprocessError):return False
    return False
