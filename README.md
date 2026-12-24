RecruitFlow v2 — C2C Intelligence
AI-assisted recruitment operations | Python · FastAPI · Gemini · LinkedIn OAuth
RecruitFlow is a full-stack, local-first workspace for identifying recent US corp-to-corp (C2C) opportunities, evaluating candidate-to-job skill alignment, preparing evidence-based resumes, and managing reviewed recruiter communication.
Developed by Anuj Yadav, Computer Engineering, Bajaj Institute of Technology, Wardha, for an API C2C internship assessment.
> Ready to run locally with fictional data. No credentials are required for the default demo, and it does not send emails to recruiters. Live data access and external delivery require separate authorization.
Highlights
Opportunity discovery: role and C2C keyword matching, strict 24-hour freshness and US location filters, bench/hotlist and W2-only/permanent exclusion, contact validation and deduplication.
Explainable matching: individual results include eligibility decisions, recognized skills, missing skills and coverage percentage.
Multi-candidate workspace: three fictional profiles, independent candidate histories and batch eligibility preview.
AI-assisted skill ranking: Gemini orders already-verified skills for synthetic examples, with exact-list validation and deterministic fallback.
Resume tailoring: verified skill and project ordering, styled DOCX templates and downloadable PDF files.
Outreach studio: editable email templates, draft review, downloadable EML files with resume attachments, and optional individually authorized delivery.
Reply and follow-up tracking: thread-aware reply matching, test reply simulation and controlled follow-up preparation.
Analytics: eligibility funnel, exclusion analysis, skill coverage, activity history, CSV/HTML reports and local audit trail.
Developer experience: responsive dark/light dashboard, REST API with OpenAPI documentation, CLI, and automated tests.
Integration and verification status
Capability	Verification
LinkedIn Sign In (OAuth 2.0 / OIDC)	Live identity connection verified locally
Gemini AI	Live skill-ranking call returned `gemini (validated)` using `gemini-3.5-flash-lite`
Gmail SMTP	Actual self-addressed diagnostic sent successfully
Gmail IMAP	Actual matching diagnostic reply detected (`updated: 1`)
Discovery, filtering, matching and recruiter extraction	Verified using fictional test posts
Resume PDF/DOCX, EML attachment, reports	Local output generation verified
Follow-ups, duplicate controls and recovery guards	Local and mocked integration tests
Employer-approved HTTPS search feed	Connector implemented; request contract tested with a mock, live access pending
External recruiter email delivery	Guarded implementation; not live-tested
Automated test suite	26 passing tests in the included development test record
The four live integration checks were run on the developer's Windows environment. The Gmail diagnostic is plain text and self-addressed; real recruiter email delivery with attachments is not claimed. LinkedIn OAuth authenticates identity, not unrestricted LinkedIn post searching. The included synthetic Java feed contains 15 posts, of which five are eligible under the implemented rules.
Quick start
Clone or download this repository, then open the project folder in VS Code.
Windows (PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py serve
```
Alternatively, double-click `START_WINDOWS.bat`.
Linux / macOS
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py serve
```
Interface	Local URL
Dashboard	http://127.0.0.1:8000
Interactive API documentation	http://127.0.0.1:8000/docs
OpenAPI schema	http://127.0.0.1:8000/openapi.json
The first clean dashboard visit initializes the fictional Java demonstration. If port 8000 is occupied, stop the old server or use `main.py serve --port 8001` (update the OAuth callback URI accordingly if testing OAuth). Keep the current single-user development server bound to loopback.
Demo workflow
Overview: inspect the evaluated and eligible opportunity counts, conversion funnel and analytics.
Discovery: select a fictional candidate, choose the target role and synthetic source, then run a search or preview all profiles.
Job matches: inspect matched and excluded posts, recruiter fields, skill coverage, freshness and decision reasons.
Outreach studio: prepare a draft, review the template-based message and download the PDF/DOCX resume.
Test email: approve a local EML export by typing `SEND TEST`. No network email is sent in this flow.
Activity history: simulate a reply, synchronize the test response and review follow-up eligibility.
Reports: export recruiter and history CSVs or an HTML report; inspect the audit trail and API documentation.
See `DEMO_VIDEO_SCRIPT.md` for a recording outline. To generate an independent fictional walkthrough with a deliberately aged test record for follow-ups:
```powershell
.\.venv\Scripts\python.exe demo_walkthrough.py --output walkthrough_output
```
System architecture
```mermaid
flowchart TD
    UI[Web dashboard or CLI] --> API[FastAPI REST API]
    API --> SRC[Source provider]
    SRC --> MOCK[Synthetic posts]
    SRC --> IMP[Authorized import]
    SRC --> FEED[Employer-approved HTTPS feed]
    MOCK --> FILTER[Validation and C2C filters]
    IMP --> FILTER
    FEED --> FILTER
    API --> CAND[Candidate registry]
    CAND --> MATCH[Explainable skill matching]
    FILTER --> MATCH
    MATCH --> AI[Optional Gemini ranking for fictional data]
    AI --> DOC[Resume and email preparation]
    DOC --> REVIEW[Human review]
    REVIEW --> EML[Local EML export]
    REVIEW --> DELIVERY[Authorized individual delivery]
    DELIVERY --> REPLY[Thread-aware reply sync]
    EML --> HIST[Local history and audit]
    REPLY --> HIST
    HIST --> REP[Dashboard and reports]
```
Layer	Technology
Frontend	HTML, CSS, vanilla JavaScript
Backend	Python, FastAPI, Uvicorn
AI	Google Gen AI SDK, whitelist validation
Identity	LinkedIn OAuth 2.0 / OpenID Connect
Email	Python SMTP/IMAP, MIME, TLS
Documents	python-docx, ReportLab; optional LibreOffice
Storage	Local JSON and CSV, atomic replacement and single-process locking
Testing	Python unittest, mocked external services
Optional configuration
Copy `.env.example` to `.env` and fill only the settings required for your own authorized test. Keep the file local and never commit it.
```env
LINKEDIN_CLIENT_ID=
LINKEDIN_CLIENT_SECRET=
LINKEDIN_REDIRECT_URI=http://127.0.0.1:8000/auth/callback

ENABLE_GEMINI_DEMO=0
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite

GMAIL_EMAIL=
GMAIL_APP_PASSWORD=

APPROVED_FEED_URL=
APPROVED_FEED_TOKEN=
LIVE_DELIVERY_ENABLED=0
APPROVED_RECIPIENTS=

ENABLE_TEMPLATE_PDF=0
SOFFICE_PATH=
```
LinkedIn OAuth
Use an approved developer application with Sign In with LinkedIn using OpenID Connect. Register the exact callback URI and configure the client locally. Select Connect LinkedIn (OAuth) in the dashboard to complete the state-validated authorization flow. The connection test obtains user information and discards the access token.
Official documentation: LinkedIn OpenID Connect · API access.
Gemini AI
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ai.txt
```
Set `ENABLE_GEMINI_DEMO=1`, configure your own API key and choose an accessible model. The validated live test used `gemini-3.5-flash-lite`. Model availability is account-dependent.
```powershell
.\.venv\Scripts\python.exe -c "from config import load_env; load_env(); from ai_ranker import rank_demo_skills; print(rank_demo_skills(['Java','Docker','Spring Boot'], 'Hiring Java Developer with Spring Boot and Docker'))"
```
A successful response includes `gemini (validated)`. Gemini only receives fictional job descriptions and fictional matched skill lists. It cannot introduce an unlisted skill: invalid responses or service failures fall back to deterministic ordering.
Gmail SMTP and IMAP
Configure your own Gmail address and an app password locally, if supported by your Google account. Leave `LIVE_DELIVERY_ENABLED=0` for diagnostics. After saving a local test draft, obtain its ID and run:
```powershell
.\.venv\Scripts\python.exe -c "from pipeline import Pipeline; print([h['draft_id'] for h in Pipeline().status()['history']])"
.\.venv\Scripts\python.exe main.py gmail-self-test DRAFT_ID
```
Replace `DRAFT_ID` with a returned value. Confirm using `SEND TO MYSELF`, then reply to the diagnostic in your own Gmail inbox.
```powershell
.\.venv\Scripts\python.exe main.py gmail-sync-self-test
```
Confirm with `SYNC MY TEST`. The SMTP test sends one plain diagnostic to your own account; the IMAP test selects the inbox read-only and checks matching self-test headers. Expected results: `self_test_sent` and `{'updated': 1}`.
External delivery requires explicitly approved source records, consented real candidate profiles, an exact recipient allowlist, individual review and deliberate confirmation. It refuses fictional recipients and duplicate outreach. Ambiguous SMTP outcomes block retry until investigated. SMTP acceptance does not guarantee receipt.
Source providers and filtering
The built-in mock feed generates fresh timestamps for a repeatable demo. A permitted JSON import can use this schema (replace the timestamp with a current timezone-aware value):
```json
[
  {
    "id": "example-1",
    "recruiter_name": "Fictional Recruiter",
    "role": "Java Developer",
    "country": "US",
    "location": "Dallas, TX",
    "posted_at": "2026-12-24T15:00:00Z",
    "post_url": "https://example.invalid/post/1",
    "job_description": "Hiring Java Developer C2C. Java and PostgreSQL. Contact recruiter@example.invalid"
  }
]
```
Only import data you have permission to process. The approved HTTPS connector accepts a list or an object containing a `posts` list, sends role/country/hours/engagement parameters, validates fields, bounds response size and rejects redirects. It must target an employer-authorized endpoint implementing that contract; it is not a generic LinkedIn search service.
The filter checks target title, explicit US country, contradictory locations, timestamps within the last 24 hours (not future timestamps), C2C eligibility, W2-only or permanent restrictions, bench/hotlist phrases, email presence, ambiguous contacts and duplicate recruiter emails. C2C-or-W2 is accepted if C2C is available. Rules are heuristic and should be reviewed against employer-specific definitions.
Skill coverage is the percentage of recognized job-description technology terms found in the candidate's verified list, not an ATS score or hiring recommendation.
Resume and email templates
Candidate definitions are stored in `data/candidates.json` and `data/candidate.json`. Fictional data is included; real candidate information requires authorization and should not be uploaded to a public repository. Candidate IDs isolate duplicate history.
The styled DOCX template is `data/templates/default.docx`. Optional per-candidate templates follow the `<id>.docx` naming convention. Required placeholders: `{{NAME}}`, `{{ROLE}}`, `{{SUMMARY}}`, `{{SKILLS}}`, `{{PROJECTS}}`; optional `{{NOTE}}`. The application preserves placeholder formatting and reorders verified content rather than inventing experience. PDF export uses ReportLab or optional LibreOffice conversion with `ENABLE_TEMPLATE_PDF=1` and `SOFFICE_PATH`.
The editable generic outreach template uses `{recruiter_name}`, `{role}`, `{location}`, `{hook}` and `{candidate}`. The hiring team's exact template has not been supplied to this project; replace the generic text when available. Editing affects new drafts only. The local test exports use fictional non-deliverable addresses.
REST API reference
Method	Endpoint	Purpose
GET	`/api/status`	Workspace state
GET	`/api/candidates`	Candidate registry
GET	`/api/demo/posts`	Fictional source data
GET	`/api/template`	Email template
POST	`/api/search`	Evaluate opportunities
POST	`/api/batch-preview`	Synthetic multi-candidate preview
POST	`/api/drafts`	Generate reviewed draft and documents
POST	`/api/approve-test`	Save local EML
POST	`/api/followups`	Prepare eligible follow-ups
POST	`/api/demo/reply`	Simulate test reply
POST	`/api/sync-replies`	Synchronize local test replies
POST	`/api/delivery/approved`	Guarded individual delivery
POST	`/api/delivery/sync`	Approved reply synchronization
GET	`/api/export/{kind}`	Recruiters, history or HTML report
GET	`/api/download/{kind}/{draft_id}`	Download document or email file
GET	`/auth/linkedin`	Start optional OAuth connection
For schemas and request bodies, use the interactive documentation at `/docs`.
Command-line interface
```powershell
.\.venv\Scripts\python.exe main.py candidates
.\.venv\Scripts\python.exe main.py search --candidate alex --role "Java Developer"
.\.venv\Scripts\python.exe main.py search --candidate mira --role "Python Developer"
.\.venv\Scripts\python.exe main.py demo
.\.venv\Scripts\python.exe main.py draft JOB_ID
.\.venv\Scripts\python.exe main.py approve DRAFT_ID
.\.venv\Scripts\python.exe main.py followups --days 7
.\.venv\Scripts\python.exe main.py reply DRAFT_ID
.\.venv\Scripts\python.exe main.py report
```
For permitted JSON/CSV input, use `search --feed approved.json --authorised`. For an authorized employer API, use `search --approved-api --authorised --candidate alex --role "Java Developer"`.
Project structure
```text
RecruitFlow/
├── main.py                  # CLI and local server entry point
├── api.py                   # FastAPI routes
├── pipeline.py              # Matching workflow and state
├── sources.py               # Synthetic / imported data
├── approved_feed.py         # Approved HTTPS feed adapter
├── filtering.py             # Eligibility and deduplication
├── candidates.py            # Candidate registry
├── ai_ranker.py             # Validated optional AI ranking
├── resume_customizer.py     # Evidence-based resume preparation
├── resume_template.py       # DOCX / PDF rendering
├── linkedin_auth.py         # Optional LinkedIn OAuth
├── delivery.py              # Approved SMTP / IMAP workflow
├── analytics.py             # Reports and analytics
├── static/                  # Dashboard assets
├── data/                    # Fictional profiles and templates
├── tests/                   # Automated tests
├── .env.example             # Empty credential placeholders
├── requirements.txt
├── requirements-ai.txt
├── requirements-dev.txt
├── START_WINDOWS.bat
└── README.md
```
Generated `output/` and walkthrough artifacts should be excluded from Git.
Testing
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
The included `test_results.txt` records 26 passing tests, Python compilation and JavaScript syntax checks. Tests cover time boundaries, filtering, skill gaps, candidate isolation, input/API validation, document formatting, MIME attachments, duplicate history, follow-up and reply behavior, mocked SMTP/IMAP, ambiguous delivery handling, REST operations and exports. The local dashboard was exercised on Windows after development. The separate live integration tests above do not establish external recruiter delivery or employer feed access.
Assignment coverage and remaining work
Requirement	Implementation	Remaining dependency
LinkedIn authentication	Official OAuth connection, live verified	Separate access for post search
Keyword-based recent US search	Mock, approved import and authorized feed adapter	Live employer API credentials/permission
Recruiter detail extraction	From permitted records, with provenance and validation	Authorized input source
Email template	Editable message with candidate skill evidence	Exact hiring-team template
Sending email	Local attachment export, verified SMTP self-test, guarded delivery path	External recipient approval and live validation
Resume customization	Verified skill ordering, DOCX/PDF, Gemini demo	Exact layouts may require LibreOffice
Reply tracking and follow-ups	Verified IMAP self-test, local follow-up tests	Approved external-thread integration testing
Analytics, reporting and API	Dashboard, CSV/HTML exports, CLI and OpenAPI	Ready for local demonstration
Safety and deployment
This is a local, single-user prototype, not a production-ready or deployed platform. It intentionally avoids unauthorized automated LinkedIn access, unrestricted contact harvesting and bulk cold email. It keeps credentials out of source control and separates fictional test history from approved outreach. Do not expose the current local server publicly. A production deployment would require authenticated users, tenant isolation, stable database and object storage, secured secrets, authorization checks, retention controls and provider-approved live integration testing.
Never commit `.env`, personal resumes, real recruiter records, session data, email exports or generated private reports.