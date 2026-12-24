
# 🚀 RecruitFlow — C2C Intelligence

### AI-Assisted Recruitment Automation Platform

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini_AI-4285F4?style=for-the-badge&logo=google&logoColor=white)
![LinkedIn](https://img.shields.io/badge/LinkedIn_OAuth-0077B5?style=for-the-badge&logo=linkedin&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-26_Passed-success?style=for-the-badge)

## 📌 Project Overview

RecruitFlow is an AI-assisted recruitment operations platform designed to identify relevant US-based Corp-to-Corp (C2C) job opportunities, evaluate candidate compatibility, customize resumes and streamline reviewed recruiter communication.

The platform combines intelligent filtering, Gemini-powered skill ranking, recruitment analytics and email workflow management into a unified dashboard.

Developed as an API C2C internship assessment project.

## ✨ Key Features

- LinkedIn OAuth 2.0 authentication
- Keyword-based recruitment discovery
- US location and last 24-hour opportunity filters
- Recruiter information extraction from permitted records
- Intelligent C2C eligibility filtering
- Gemini-powered skill ranking
- Multi-candidate matching
- Explainable skill coverage analysis
- Evidence-based resume customization
- PDF and DOCX resume generation
- Customizable email templates
- Gmail SMTP and IMAP integration
- Thread-aware reply and follow-up tracking
- Interactive recruitment analytics
- CSV and HTML report generation
- Dark and light dashboard themes
- Interactive REST API documentation

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[Recruitment Dashboard] --> B[FastAPI Backend]
    B --> C[Source Provider]
    C --> D[Job Filtering Engine]
    D --> E[Candidate Matching]
    E --> F[Gemini AI Skill Ranking]
    F --> G[Resume and Email Generation]
    G --> H[Human Review]
    H --> I[Local Test Email]
    H --> J[Authorized SMTP Delivery]
    J --> K[IMAP Reply Tracking]
    I --> L[Analytics and Reports]
    K --> L
```

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI |
| Artificial Intelligence | Google Gemini API |
| Authentication | LinkedIn OAuth 2.0 / OIDC |
| Email Delivery | Gmail SMTP |
| Reply Tracking | Gmail IMAP |
| Document Generation | ReportLab, python-docx |
| Storage | JSON, CSV |
| API Documentation | Swagger UI, OpenAPI |
| Testing | Python unittest |

## ✅ Integration Verification

| Integration | Status |
|---|---|
| LinkedIn OAuth | Live verified |
| Gemini AI | Live verified |
| Gmail SMTP | Self-addressed live email verified |
| Gmail IMAP | Live reply detection verified |
| Job Filtering | Demo verified |
| Resume Generation | Verified |
| PDF and DOCX Export | Verified |
| Follow-up Tracking | Demo verified |
| Automated Tests | 26 Passed |
| Live LinkedIn Post Discovery | Requires separate authorized API access |

## 📁 Project Structure

```text
RecruitFlow/
├── main.py
├── api.py
├── pipeline.py
├── ai_ranker.py
├── filtering.py
├── candidates.py
├── linkedin_auth.py
├── delivery.py
├── analytics.py
├── approved_feed.py
├── resume_customizer.py
├── resume_template.py
├── static/
├── data/
├── tests/
├── requirements.txt
├── requirements-ai.txt
├── .env.example
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/ANUJ-YADAV22/RecruitFlow.git
cd RecruitFlow
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
pip install -r requirements-ai.txt
```

### 4. Configure optional integrations

Create a `.env` file using `.env.example`.

```env
LINKEDIN_CLIENT_ID=
LINKEDIN_CLIENT_SECRET=
LINKEDIN_REDIRECT_URI=http://127.0.0.1:8000/auth/callback

ENABLE_GEMINI_DEMO=1
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite

GMAIL_EMAIL=
GMAIL_APP_PASSWORD=

LIVE_DELIVERY_ENABLED=0
```

Never commit private API keys or passwords.

### 5. Run the application

```bash
python main.py serve
```

Open the following URLs:

- Dashboard: http://127.0.0.1:8000
- API Documentation: http://127.0.0.1:8000/docs

## 🧪 Automated Testing

```bash
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

The included development test run contains 26 passing automated tests covering filtering, candidate matching, document generation, email preparation, reply tracking and REST API operations.

## 🔒 Responsible Automation

RecruitFlow uses fictional demonstration data by default. Official LinkedIn OAuth provides identity authentication, not unrestricted access to LinkedIn posts.

Live job discovery requires an authorized source. External email delivery requires explicit recipient authorization and human review. Gmail integration has been verified through self-addressed diagnostics rather than live recruiter outreach.

The project is designed as a local-first prototype and requires additional authentication and persistent storage before public production deployment.

## 🔮 Future Enhancements

- Employer-authorized live recruitment API integration
- PostgreSQL and cloud object storage
- Multi-user authentication and role-based access
- Secure cloud deployment
- Advanced recruitment analytics
- Permission-based scheduled workflows

## 👨‍💻 Developer

**Anuj Yadav**

Computer Engineering  
Bajaj Institute of Technology, Wardha

[GitHub](https://github.com/ANUJ-YADAV22)

---

Built with Python, FastAPI and AI-assisted automation.
