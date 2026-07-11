# Revue.ai

Revue.ai is a local career-fit app. You paste job postings, upload a resume PDF, and get a structured report with strengths, gaps, and suggestions.

![Revue screenshot](image/README/1775005577414.png)

## What This Repo Runs

- Frontend: Next.js
- Backend: FastAPI
- Database: PostgreSQL (Docker)
- Pipeline: Airflow (Docker, LocalExecutor)

This setup is localhost-first. Cloud hosting config has been removed from the main dev flow.

## How It Works (High Level)

At a high level, the app has five working parts:

- Frontend (Next.js): collects job postings and resume upload, then polls for report status.
- Backend API (FastAPI): handles auth, stores data in Postgres, and triggers Airflow runs.
- PostgreSQL: stores users, job postings, resume file data, and generated reports.
- Airflow pipeline: processes one job_id through extraction, comparison, and report generation.
- Optional LLM (Gemini): improves skill extraction and narrative output when a key is provided.

```mermaid
flowchart LR
	U[User Browser]
	FE[Frontend Next.js]
	BE[Backend FastAPI]
	DB[(PostgreSQL)]
	AF[Airflow Pipeline]
	LLM[Gemini Optional]

	U --> FE
	FE -->|API requests| BE
	BE -->|read/write| DB
	BE -->|trigger by job_id| AF
	AF -->|read input + write report| DB
	AF -->|optional analysis| LLM
	FE -->|poll report status/content| BE
```

In short: frontend submits data, backend stores and triggers work, Airflow builds the report, and frontend displays the final result.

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
- Airflow UI: http://localhost:8080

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

Backend CORS now accepts localhost and local-network origins used during device testing.

### Pipeline stuck at 20%

Use the Docker Airflow stack with bind-mounted DAG and task folders so code updates are live:

```bash
docker compose -f infra/docker-compose.yml --env-file .env up -d airflow-scheduler airflow-webserver
```

If dependencies changed:

```bash
docker compose -f infra/docker-compose.yml --env-file .env build
docker compose -f infra/docker-compose.yml --env-file .env up -d
```

## Production Hosting (Vercel + Render + Supabase)

Hosted deployments use **local pipeline mode** (no Airflow). See `.env.example` for the full variable list.

**Vercel (frontend)**

- `NEXT_PUBLIC_API_BASE_URL` → Render backend URL, e.g. `https://your-api.onrender.com/api`
- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`

**Render (backend)**

- `APP_ENV=production`
- `PIPELINE_MODE=local` (or omit — this is the default)
- `GEMINI_API_KEY` — enables Gemini-enhanced narrative sections; without it reports use heuristics only
- `GEMINI_MODEL` — default `gemini-2.5-flash` (do not use deprecated `gemini-2.0-flash`)
- `CORS_ALLOW_ORIGINS` → your Vercel URL, e.g. `https://your-app.vercel.app`
- `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` → Supabase Postgres connection
- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`

**Browser workflow logs (testing)**

Open DevTools → Console and filter by `[Revue]` while walking through signup → postings → resume → processing → report. Logs show API calls, pipeline status, and whether the report used Gemini or heuristics.

## Optional LLM Mode

The pipeline works without an LLM key using heuristic matching.

To enable Gemini-enhanced analysis on Render, set `GEMINI_API_KEY` in the backend service environment (see `.env.example`).

## Pipeline Mode Toggle

Backend supports two processing modes:

- **Default / production:** `PIPELINE_MODE=local` (or unset) — in-process pipeline on the backend service. Use this for Render.
- **Local sandbox only:** `PIPELINE_MODE=airflow` — requires a reachable Airflow API (`AIRFLOW_URL`, `AIRFLOW_USERNAME`, `AIRFLOW_PASSWORD`).

When `GEMINI_API_KEY` is set in local mode, the pipeline attempts Gemini enhancement and report metadata shows `Analysis mode: Gemini-enhanced`.

## Project Structure

```text
revue/
├── frontend/
├── backend/
├── airflow/
├── infra/
├── vector_db/
├── Makefile
└── README.md
```