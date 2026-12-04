# GrowthPilot AI

An evidence-led AI growth operations platform. The first milestone crawls one public homepage, extracts observable SEO/content signals, asks Gemini for a structured analysis, and displays prioritised findings.

## Current milestone

- Next.js dashboard for submitting a website, business context and growth goal.
- FastAPI endpoint for the audit workflow.
- Public URL validation and SSRF protections (no local/private IP targets, credentialed URLs or non-standard ports; every redirect destination is revalidated).
- Homepage extraction: title, meta description, canonical URL, H1–H6 headings, links, image alt coverage and visible text.
- Deterministic, page-level checks for missing metadata, heading issues, canonical URLs and image alt coverage, separate from AI recommendations.
- Gemini structured output validated against Pydantic models.
- Explicit evidence and limitations in the AI response.

Implemented locally: workspace and business records, audit history, deterministic task creation, task approval/revision/execution state controls, idempotent safe internal actions, agent-run logs, an initial versioned evaluation dataset, and persisted dashboard metrics.

Not implemented yet: authentication and workspace membership enforcement, multi-page crawling, a Redis worker runtime, live Gemini evaluation, and a deployed managed-service environment.

## Prerequisites

- Python 3.11 or 3.12
- Node.js 20.9+
- A Gemini API key from Google AI Studio: https://aistudio.google.com/app/apikey

## Run locally

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Add your `GEMINI_API_KEY` to `backend/.env`. Then:

```bash
uvicorn app.main:app --reload --port 8000
```

API health: http://localhost:8000/health  
Swagger docs: http://localhost:8000/docs

### 2. Frontend (new terminal)

```bash
cd frontend
npm install
cp .env.local.example .env.local
npm run dev
```

Open http://localhost:3000.

## First API request

```bash
curl -X POST http://localhost:8000/api/v1/audits \
  -H "Content-Type: application/json" \
  -d '{"website_url":"https://example.com","business_name":"Example","industry":"Technology","growth_goal":"Generate more qualified leads"}'
```

## Tests

```bash
cd backend
pytest -q
```

Run the repeatable evaluation fixture with:

```bash
cd backend
python -c "from app.evaluations.runner import run_evaluations; print(run_evaluations())"
```

## Database and deployment

Local development uses SQLite by default. For production, set `DATABASE_URL` to a managed PostgreSQL connection string, set `AUTO_CREATE_LOCAL_SCHEMA=false`, then run `alembic upgrade head` before deploying the API or worker. Configure a managed Redis instance through `REDIS_URL` for background processing.

For a local worker stack, copy the environment example, set `RUN_AUDITS_INLINE=false`, run `docker compose up -d postgres redis`, run `alembic upgrade head` from `backend/`, then start the API and `python -m app.workers.audit_worker` in separate terminals. `docker compose up --build` also defines API and worker services.

The GitHub Actions workflow runs backend tests and migrations plus frontend lint/build. The repository includes deployment-ready configuration only; no cloud services have been provisioned from this workspace.

## Authentication

Register through `POST /api/v1/auth/register` with an email and a password of at least 12 characters, then send the returned token as `Authorization: Bearer <token>` on product API requests. A workspace creator becomes its owner; viewers cannot modify its businesses or tasks. Set a long, random `AUTH_SECRET` and `ENVIRONMENT=production` for any deployment. The API refuses to start in production with the development secret.

## Security notes

This is a development-stage, single-page crawler. It blocks non-public resolved IP addresses, checks each redirect before requesting it, keeps redirects on the submitted hostname, uses response-size limits, and honours a basic `Disallow: /` robots policy. Production deployment still requires DNS-rebinding-resistant egress controls, rate limiting, request quotas, authentication, abuse monitoring, a complete robots parser, crawl depth limits and stricter egress controls. Never expose the Gemini API key to the browser.

## Deployment outline

- Deploy `backend/` as a Docker web service on Render. Set `GEMINI_API_KEY`, `GEMINI_MODEL`, `FRONTEND_ORIGIN` and resource limits as environment variables.
- Deploy `frontend/` on Vercel. Set `NEXT_PUBLIC_API_URL` to the deployed API URL.
- Add managed PostgreSQL and Redis in the next milestone before adding accounts, audit history and background agent jobs.

## Product principles

1. Distinguish observed evidence from AI inference.
2. Do not fabricate traffic, rankings, conversions or competitor metrics.
3. Require human approval before any external change is executed.
4. Track model, prompt version, latency, token usage and evaluation outcomes.
