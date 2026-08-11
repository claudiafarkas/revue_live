# Revue.ai

Revue.ai is a career-fit app. You paste job postings, upload a resume PDF, and get a structured report with strengths, gaps, and suggestions.

![Revue screenshot](image/README/1775005577414.png)

## What This Repo Runs

- Frontend: Next.js (Vercel)
- Backend: FastAPI (Render)
- Database: PostgreSQL (Supabase in production; Docker locally)
- Pipeline: in-process on the backend service

## How It Works (High Level)

At a high level, the app has four working parts:

- Frontend (Next.js): collects job postings and resume upload, then polls for report status.
- Backend API (FastAPI): handles auth verification, stores data in Postgres, and runs the report pipeline.
- PostgreSQL: stores users, job postings, resume file data, and generated reports.
- Optional LLM (Gemini): improves skill extraction and narrative output when a key is provided.

```mermaid
flowchart LR
	U[User Browser]
	FE[Frontend Next.js]
	BE[Backend FastAPI]
	DB[(PostgreSQL)]
	LLM[Gemini Optional]

	U --> FE
	FE -->|API requests| BE
	BE -->|read/write| DB
	BE -->|optional analysis| LLM
	FE -->|poll report status/content| BE
```

In short: frontend submits data, backend stores and processes the report, and frontend displays the final result.

## Quick Start

From the repo root:

```bash
make db-up
make db-migrate
make backend-dev
make frontend-dev
```

Open:

- Frontend: http://localhost:3101
- Backend: http://127.0.0.1:8011
- API docs: http://127.0.0.1:8011/docs

## Restart Commands

If frontend and backend are down, run each in its own terminal.

Backend:

```bash
cd backend
source ../.env
python -m uvicorn api.main:create_app --reload --port 8011
```

Frontend:

```bash
cd frontend
npm run dev -- --port 3101
```

## Common Fixes

### Port 8011 already in use

```bash
pkill -f "uvicorn api.main:create_app" || true
lsof -ti tcp:8011 | xargs kill -9 2>/dev/null || true
```

Then start backend again.

### Missing Python dependency (example: dotenv)

```bash
cd backend
pip install -r requirements.txt
```

### CORS error from LAN IP (for example 192.168.x.x)

Backend CORS accepts localhost and local-network origins used during device testing.

## Production Hosting (Vercel + Render + Supabase)

Hosted deployments run the pipeline in-process on Render. See `.env.example` for the full variable list.

**Vercel (frontend)**

- `NEXT_PUBLIC_API_BASE_URL` → Render backend URL, e.g. `https://your-api.onrender.com/api`
- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`

**Render (backend)**

- `APP_ENV=production`
- `GEMINI_API_KEY` — enables Gemini-enhanced narrative sections; without it reports use heuristics only
- `GEMINI_MODEL` — default tries flash-lite → flash → 3.1-flash-lite → 3.5-flash
- `CORS_ALLOW_ORIGINS` → your Vercel URL, e.g. `https://your-app.vercel.app`
- `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` → Supabase Postgres connection
- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`

**Browser workflow logs (testing)**

Open DevTools → Console and filter by `[Revue]` while walking through signup → postings → resume → processing → report. Logs show API calls, pipeline status, and whether the report used Gemini or heuristics.

## Optional LLM Mode

The pipeline works without an LLM key using heuristic matching.

To enable Gemini-enhanced analysis on Render, set `GEMINI_API_KEY` in the backend service environment (see `.env.example`).

When `GEMINI_API_KEY` is set, the pipeline attempts Gemini enhancement and report metadata shows `Analysis mode: Gemini-enhanced`.

## Project Structure

```text
revue_production/
├── frontend/          # Next.js app (Vercel)
├── backend/           # FastAPI API + in-process report pipeline
│   ├── api/routes/    # HTTP endpoints
│   ├── api/services/  # business logic, local_pipeline.py, pipeline_tasks/
│   ├── migrations/    # Postgres schema
│   └── tests/
├── docs/              # Roadmap and project docs
├── infra/             # Local Postgres (docker-compose)
├── image/             # README screenshots
└── Makefile
```
