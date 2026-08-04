# Revue.ai — Project scaffold (Notion-friendly)

**How to use in Notion:** Paste this page as-is, or import the `.md` file. Turn `- [ ]` lines into to-do blocks. Use toggles for large sections. Tag items with **Status:** `exists` | `planned` | `legacy`.

**Stack:** Vercel (Next.js) · Render (FastAPI) · Supabase (Auth + Postgres) · Gemini · Stripe

---

## Legend

| Tag | Meaning |
|-----|---------|
| 📦 | Exists in repo today |
| 🆕 | Planned — DS / portfolio work |
| 🗄️ | Legacy — keep but don’t extend |
| 🔗 | Production-critical path |

---

# 1. Repo tree (current + planned)

```
revue_production/
│
├── 📦 .env.example                    # Env var reference (prod + local)
├── 📦 .github/workflows/              # CI (tests, deploy hooks)
├── 📦 Makefile                        # Local dev shortcuts
├── 📦 README.md                       # Setup + hosting notes
│
├── 📦 docs/
│   ├── 📦 PROJECT_ROADMAP.md          # Product & security phases
│   └── 🆕 NOTION_PROJECT_SCAFFOLD.md  # This file
│
├── 📦 infra/
│   ├── 📦 docker-compose.yml          # Local Postgres
│   └── 📦 terraform/                  # Infra notes
│
├── 🆕 notebooks/                      # PUBLIC DS portfolio (GitHub)
│   ├── 🆕 01_eda_and_baselines.ipynb
│   ├── 🆕 02_embedding_evaluation.ipynb
│   ├── 🆕 03_model_benchmark.ipynb
│   └── 🆕 04_rag_prototype.ipynb
│
├── 🆕 eval/                           # OFFLINE evaluation (not user-facing)
│   ├── 🆕 README.md                   # Labeling rubric + metric definitions
│   ├── 🆕 data/
│   │   ├── 🆕 labels.csv              # Gold labels (30–50 rows)
│   │   ├── 🆕 raw/                    # Anonymized snippets (optional)
│   │   └── 🆕 predictions/            # Model outputs per benchmark run
│   ├── 🆕 scripts/
│   │   ├── 🆕 label_export.py         # Export template from match logs
│   │   └── 🆕 run_benchmark.py        # Heuristic vs ML vs LLM
│   ├── 🆕 reports/
│   │   ├── 🆕 benchmark_results.md
│   │   └── 🆕 case_study.md
│   └── 🆕 dashboard/                  # Tier 3 optional
│       └── 🆕 app.py                  # Streamlit metrics dashboard
│
├── 📦 frontend/                       # Next.js → Vercel
│   ├── 📦 pages/                      # Route files (thin wrappers)
│   │   ├── 📦 index.tsx               # Homepage
│   │   ├── 📦 postings.tsx            # Job postings input
│   │   ├── 📦 resume.tsx                # Resume upload
│   │   ├── 📦 processing.tsx          # Pipeline progress
│   │   ├── 📦 report.tsx              # Main report UI
│   │   ├── 📦 compare.tsx             # Resume version compare
│   │   ├── 📦 account.tsx             # Credits + settings
│   │   ├── 📦 admin.tsx               # Admin-only tools
│   │   ├── 📦 login.tsx / signup.tsx
│   │   ├── 📦 auth/                   # Supabase auth callbacks
│   │   └── 📦 share/[token].tsx       # Public share links
│   │
│   ├── 📦 src/
│   │   ├── 📦 pages/                  # Page components (real UI logic)
│   │   │   ├── 🔗 ProcessingPage.tsx
│   │   │   ├── 🔗 ReportPage.tsx
│   │   │   ├── JobPostingsPage.tsx
│   │   │   ├── ResumeUploadPage.tsx
│   │   │   └── …
│   │   │
│   │   ├── 📦 components/
│   │   │   ├── 📦 report/             # Report tabs & premium sections
│   │   │   │   ├── TargetRoleTab.tsx
│   │   │   │   ├── RewriteTab.tsx
│   │   │   │   ├── InterviewPrepTab.tsx
│   │   │   │   └── SourceDocumentsSection.tsx
│   │   │   ├── 📦 compare/
│   │   │   ├── TierPickerModal.tsx
│   │   │   ├── BuyCreditsModal.tsx
│   │   │   └── UsageCounter.tsx
│   │   │   └── 🆕 ReportChat.tsx      # Tier 2 — RAG chat on report page
│   │   │
│   │   ├── 📦 utils/
│   │   │   ├── 🔗 api.ts              # Backend API client
│   │   │   ├── 🔗 workflowLogger.ts   # DevTools: filter [Revue]
│   │   │   ├── fitMetrics.ts
│   │   │   └── reportAccess.ts
│   │   │
│   │   ├── 📦 hooks/                  # useRequireAuth, useAdminTierPreview
│   │   ├── 📦 context/                # RevueContext (job state)
│   │   ├── 📦 types/                  # credits, premiumSections, compare
│   │   └── 📦 lib/auth.ts             # Supabase client
│   │
│   └── 📦 public/                     # Static assets, how-it-works images
│
└── 📦 backend/                        # FastAPI → Render
    ├── 📦 Dockerfile
    ├── 📦 requirements.txt
    │
    ├── 📦 migrations/                 # Postgres schema (001–015)
    │   ├── 📦 007_add_tier_and_credits.sql
    │   ├── 📦 014_stripe_checkout_events.sql
    │   └── 🆕 016_embeddings_pgvector.sql   # Tier 1 — vector storage
    │
    ├── 📦 scripts/
    │   ├── 📦 run_migrations.py
    │   └── 📦 stripe_checkout_smoke.py
    │
    ├── 📦 tests/                      # pytest (product + security)
    │   ├── 📦 test_role_classification.py
    │   ├── 📦 test_stripe_payments.py
    │   ├── 📦 test_tiers.py
    │   └── 🆕 test_baselines.py
    │   └── 🆕 test_embeddings.py
    │
    └── 📦 api/
        ├── 🔗 main.py                 # App entry, CORS, routes
        │
        ├── 📦 routes/                 # HTTP endpoints
        │   ├── 🔗 resume.py           # Upload PDF
        │   ├── 🔗 job_postings.py     # Save postings
        │   ├── 🔗 report.py           # Fetch report, upgrade tier
        │   ├── 📦 payments.py         # Stripe checkout
        │   ├── 📦 user.py             # Account, credits
        │   ├── 📦 admin.py
        │   ├── 📦 share.py
        │   └── 🆕 report_chat.py      # Tier 2 — POST /report/{id}/chat
        │
        ├── 📦 schemas/                # Pydantic request/response models
        │
        ├── 📦 services/
        │   ├── 🔗 local_pipeline.py   # Production orchestrator
        │   ├── 📦 match_logger.py     # JSONL analytics logs → eval data
        │   ├── 📦 database.py
        │   ├── 📦 credits.py / tiers.py
        │   ├── 📦 stripe_payments.py
        │   ├── 📦 premium_llm.py      # On-demand premium sections
        │   ├── 📦 premium_sections.py
        │   ├── 📦 report_pdf*.py      # PDF generation
        │   ├── 📦 report_compare.py
        │   │
        │   ├── 🔗 pipeline_tasks/     # Report generation steps
        │   │   ├── 🔗 clean_text.py
        │   │   ├── 🔗 extract_resume_features.py
        │   │   ├── 🔗 compare_resume.py       # Heuristic baseline
        │   │   ├── 🔗 llm_analysis.py         # Gemini JSON analysis
        │   │   ├── 🔗 generate_embeddings.py  # Today: hash vectors → swap for real
        │   │   └── 🔗 generate_report.py    # Final report_json
        │   │
        │   └── 🆕 ml/                 # Reusable ML modules (Tier 1–2)
        │       ├── 🆕 __init__.py
        │       ├── 🆕 features.py     # Feature dict for sklearn
        │       ├── 🆕 baselines.py    # TF-IDF + logistic regression
        │       ├── 🆕 embeddings.py   # Real embedding client
        │       ├── 🆕 metrics.py      # precision / recall / F1
        │       ├── 🆕 retrieval.py    # Chunk + vector search
        │       └── 🆕 rag.py          # Grounded Q&A
        │
        └── 📦 static/                 # PDF fonts, logo
```

---

# 2. Production data flow

```
User (browser)
  → frontend/pages/* + src/pages/*
  → backend/api/routes/*
  → local_pipeline.py
       1. clean_text
       2. extract_resume_features
       3. compare_resume          ← heuristic baseline (Tier 1 benchmark arm)
       4. llm_analysis            ← Gemini (Tier 1 benchmark arm)
       5. generate_embeddings    ← replace with ml/embeddings.py (Tier 1)
       6. generate_report
       7. on_demand_llm          ← premium sections (Mid/Premium)
  → Postgres (report_json, credits, tiers)
  → match_logger (JSONL)         ← feed eval/ label_export.py
```

---

# 3. DS tier map → folders

## Tier 1 — Evaluation + real embeddings (weeks 1–6)

| Goal | Primary location | Also touches |
|------|------------------|--------------|
| Labeled eval set | `eval/data/labels.csv` | `eval/README.md` |
| Label export from prod logs | `eval/scripts/label_export.py` | `backend/api/services/match_logger.py` |
| Benchmark script | `eval/scripts/run_benchmark.py` | `compare_resume.py`, `llm_analysis.py`, `ml/baselines.py` |
| Public EDA notebook | `notebooks/01_eda_and_baselines.ipynb` | — |
| Sklearn baseline | `backend/ml/baselines.py` | `backend/ml/features.py` |
| Real embeddings | `backend/ml/embeddings.py` | `pipeline_tasks/generate_embeddings.py` |
| pgvector (optional) | `migrations/016_embeddings_pgvector.sql` | `ml/retrieval.py` (later) |
| Benchmark write-up | `eval/reports/benchmark_results.md` | Resume + interviews |

### Tier 1 checklist

- [ ] Create `eval/`, `notebooks/`, `backend/ml/` folders
- [ ] Write labeling rubric in `eval/README.md`
- [ ] Label 30 examples in `eval/data/labels.csv`
- [ ] Build `label_export.py` from match logs
- [ ] Notebook: EDA + heuristic baseline metrics
- [ ] Implement `features.py` + `baselines.py`
- [ ] Run `run_benchmark.py` → save `benchmark_results.md`
- [ ] Swap `generate_embeddings.py` to call `ml/embeddings.py`

---

## Tier 2 — ML baseline in prod + RAG chat (weeks 7–10)

| Goal | Primary location | Also touches |
|------|------------------|--------------|
| Feature importance / SHAP | `notebooks/03_model_benchmark.ipynb` | `ml/features.py` |
| Optional score blend | `pipeline_tasks/generate_report.py` | `ml/baselines.py` |
| Chunk + retrieve | `backend/ml/retrieval.py` | report `source_documents` |
| RAG answer function | `backend/ml/rag.py` | Gemini with grounded prompt |
| Chat API | `backend/api/routes/report_chat.py` | `main.py` router |
| Chat UI | `frontend/src/components/ReportChat.tsx` | `report.tsx` / `ReportPage.tsx` |
| RAG eval (20 Qs/sample) | `eval/data/` + notebook | manual 0/1 grounding score |

### Tier 2 checklist

- [ ] SHAP / feature importance in notebook
- [ ] `retrieval.py` — chunk resume + postings + report sections
- [ ] `rag.py` — answer only from retrieved context
- [ ] `report_chat.py` route + auth
- [ ] `ReportChat.tsx` on report page
- [ ] Log retrieval misses for error analysis

---

## Tier 3 — Extras (weeks 11+)

| Goal | Primary location |
|------|------------------|
| Skill NER experiment | `notebooks/` + optional `ml/ner_skills.py` |
| Posting clustering | `eval/scripts/cluster_postings.py` |
| Cost vs quality analysis | `eval/reports/cost_quality.md` |
| Metrics dashboard | `eval/dashboard/app.py` (Streamlit) |
| Portfolio case study | `eval/reports/case_study.md` |

### Tier 3 checklist

- [ ] NER prototype on skill extraction
- [ ] Cluster job posting themes
- [ ] Streamlit dashboard over `eval/data/predictions/`
- [ ] Publish case study + link from GitHub README

---

# 4. Folder ownership (who works where)

| You are… | Work mainly in… | Avoid (for now) |
|----------|-----------------|-----------------|
| Learning DS | `notebooks/`, `eval/` | Rewriting Stripe/admin |
| Shipping ML to prod | `backend/ml/` → thin wrappers in `pipeline_tasks/` | Duplicating logic in notebooks forever |
| Product / UI | `frontend/src/` | `airflow/` |
| Infra / deploy | `.env`, Render, Vercel, `migrations/` | Big notebook-only experiments |

---

# 5. Key files quick reference

## Frontend (user-facing)

| File | Role |
|------|------|
| `src/context/RevueContext.tsx` | Job ID, postings, resume state |
| `src/utils/api.ts` | All backend calls |
| `src/pages/ProcessingPage.tsx` | Polls pipeline status |
| `src/pages/ReportPage.tsx` | Renders fit report + premium tabs |
| `src/utils/workflowLogger.ts` | Console debug: `[Revue]` |
| `src/components/report/*Tab.tsx` | Mid/Premium section UIs |

## Backend (report pipeline)

| File | Role |
|------|------|
| `services/local_pipeline.py` | Runs all pipeline steps in order |
| `pipeline_tasks/compare_resume.py` | Keyword/heuristic skill overlap |
| `pipeline_tasks/llm_analysis.py` | Gemini structured JSON |
| `pipeline_tasks/generate_report.py` | Assembles final `report_json` |
| `services/match_logger.py` | Append-only JSONL for analytics |
| `services/credits.py` / `tiers.py` | Monetization logic |
| `services/premium_llm.py` | Interview prep, rewrite, target role |

## Planned ML layer

| File | Role |
|------|------|
| `ml/features.py` | One feature dict per job_id |
| `ml/baselines.py` | Train/predict fit band |
| `ml/embeddings.py` | sentence-transformers or Gemini embeddings |
| `ml/retrieval.py` | Top-k chunks for RAG |
| `ml/rag.py` | Grounded chat answers |

---

# 6. Learning plan (6–8 hrs/week)

## Phase A — Weeks 1–2: Evaluation mindset

**Learn:** pandas, precision/recall/F1, train/val split

**Build:**
- [ ] `eval/README.md` — define columns: `matched_skill`, `missing_skill`, `fit_band`
- [ ] `eval/data/labels.csv` — start with 10 rows, grow to 30
- [ ] `notebooks/01_eda_and_baselines.ipynb` — score current heuristic

**Done when:** You can quote baseline precision on your labeled set.

---

## Phase B — Weeks 3–4: Classical ML baseline

**Learn:** scikit-learn Pipeline, TfidfVectorizer, LogisticRegression

**Build:**
- [ ] `backend/ml/features.py`
- [ ] `backend/ml/baselines.py`
- [ ] `eval/scripts/run_benchmark.py`
- [ ] `eval/reports/benchmark_results.md`

**Done when:** Table compares heuristic vs TF-IDF+LR vs Gemini.

---

## Phase C — Weeks 5–6: Real embeddings

**Learn:** cosine similarity, embedding models, pgvector basics

**Build:**
- [ ] `backend/ml/embeddings.py`
- [ ] Update `generate_embeddings.py` (keep hash fallback behind env flag)
- [ ] `notebooks/02_embedding_evaluation.ipynb`
- [ ] Optional: `016_embeddings_pgvector.sql`

**Done when:** Embedding similarity beats keyword overlap on eval set (or you document honest tradeoffs).

---

## Phase D — Weeks 7–8: RAG chatbot

**Learn:** chunking, top-k retrieval, grounded prompts

**Build:**
- [ ] `ml/retrieval.py` + `ml/rag.py`
- [ ] `routes/report_chat.py`
- [ ] `components/ReportChat.tsx`

**Done when:** Demo “Why is SQL a gap?” with cited resume chunk.

---

## Phase E — Weeks 9–10: Portfolio packaging

**Build:**
- [ ] `eval/reports/case_study.md`
- [ ] GitHub README “ML evaluation” section
- [ ] Resume bullet with metrics from `benchmark_results.md`

---

# 7. Promotion path (research → production)

```
notebooks/ experiment
    ↓
backend/ml/ function + test
    ↓
pipeline_tasks/ thin wrapper
    ↓
eval/run_benchmark.py confirms improvement
    ↓
deploy (Render env vars only if needed)
```

**Rule:** Never ship notebook code directly to prod. Always add an eval row first.

---

# 8. Env vars (DS-relevant)

| Variable | Where | Purpose |
|----------|-------|---------|
| `GEMINI_API_KEY` | Render backend | LLM analysis + RAG |
| `GEMINI_MODEL` | Render backend | Pin working model (e.g. gemini-3.1-flash-lite) |
| `PIPELINE_MODE=local` | Render backend | In-process pipeline (prod default) |
| `MATCH_LOG_DIR` | Render backend | Path for JSONL match logs → eval export |
| 🆕 `EMBEDDING_MODEL` | Render backend | e.g. all-MiniLM-L6-v2 or Gemini embedding |
| 🆕 `USE_REAL_EMBEDDINGS` | Render backend | Feature flag for Tier 1 rollout |

---

# 9. What to ignore

| Path | Reason |
|------|--------|
| `airflow/` | Legacy sandbox duplicate — not production |
| `.conda/` | Local Python env — not in git |
| `frontend/node_modules/`, `.next/` | Build artifacts |

---

# 10. Suggested Notion page structure

Duplicate this layout as Notion sub-pages:

1. **🏠 Revue — Overview** — stack diagram + data flow (Section 2)
2. **📁 Repo map** — Section 1 tree (toggle per top-level folder)
3. **🔬 DS Tier 1** — Section 3 Tier 1 + Phase A–C checklists
4. **🤖 DS Tier 2** — RAG + chat checklist
5. **📊 DS Tier 3** — dashboard + case study
6. **📅 Learning calendar** — Section 6 week-by-week
7. **🚀 Product roadmap** — link or embed `PROJECT_ROADMAP.md`

---

*Last updated: Aug 2026 · Repo: `claudiafarkas/revue_live`*
