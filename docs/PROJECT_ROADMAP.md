# Revue.ai — Product & security roadmap

**Stack:** Vercel (Next.js) · Supabase (Auth + Postgres) · Render (FastAPI)  
**External:** Gemini API · GitHub Actions · Sentry (optional) · future Stripe/webhooks  
**Architecture:** Browser → Vercel; API with Bearer JWT → Render; auth via Supabase; app data via direct Postgres from Render (not Supabase client/RLS today).

**How to use in Notion:** Paste sections as needed. Turn `- [ ]` lines into to-do blocks if import does not convert them automatically. Link each phase to a sprint or project board.

**Repo progress (manual):** Product Phase 1 (backend credits/tiers) and Phase 2 (homepage pricing rewrite) are implemented in code; check items off in Notion as you verify in staging/production.

---

# Part A — Product & monetization (Phases 1–12)

## Product model (locked in)

- [ ] Free = trial of Basic (not a separate plan)
- [ ] 3 lifetime trial credits on signup — no credit card, no commitment
- [ ] Pay-as-you-go credits (no subscriptions)
- [ ] After trial credits run out: user picks Basic, Mid, or Premium (not forced to Basic)
- [ ] `report_tier` enum: `trial | basic | mid | premium`
- [ ] Credit costs: Basic = 1 ($2) · Mid = 2 ($3) · Premium = 3 ($5)
- [ ] All tiers get the full current report; higher tiers add NEW sections only
- [ ] Teasers (blurred) for tiers above the user’s level
- [ ] Shareable link: all tiers
- [ ] No email report feature (redundant with PDF + share)
- [ ] No upsell on processing page — only end-of-report + homepage
- [ ] Usage counter: "2/3 free reports used" in nav, postings page, report footer
- [ ] Tier picker: Option A modal when trial credits = 0
- [ ] Mid-report upgrades: Basic→Mid (+1 credit) · Mid→Premium (+1 credit) · Basic→Premium (+2 credits)
- [ ] Compare pricing (v1 vs v2 narrative): circle back later — Premium for now
- [ ] Admin page: env-locked to my UID only

---

## Tier feature matrix (reference)

### Trial (3 free credits)

- [ ] Full current Revue Report (fit score, strengths, gaps, keywords, recommendations, narrative)
- [ ] Shareable link
- [ ] 3 postings max (min 3 required)
- [ ] Mid + Premium tab teasers (blurred)
- [ ] No PDF download
- [ ] No long-term storage (history while trial lasts)

### Basic — $2 / 1 credit

- [ ] Everything in trial
- [ ] PDF download ★ main upgrade from trial
- [ ] 30-day storage
- [ ] 5 postings max
- [ ] Mid + Premium tab teasers (blurred)

### Mid — $3 / 2 credits

- [ ] Everything in Basic
- [ ] 8 postings max
- [ ] Target role snapshot (pinned posting, fit score, top gaps/strengths)
- [ ] 1 rewrite tip (single before/after bullet)
- [ ] 30-day storage
- [ ] Premium tab teasers only (blurred)

### Premium — $5 / 3 credits

- [ ] Everything in Mid
- [ ] 10 postings max
- [ ] Target role deep-dive (full side-by-side + action plan)
- [ ] Full rewrite workspace (editable, all sections)
- [ ] Interview prep (questions, STAR prompts, gap scripts)
- [ ] Full version compare (resume v1 vs v2 narrative)
- [ ] Permanent storage
- [ ] No teasers

### Credit bundles

- [ ] Starter Pack: 5 credits — $9
- [ ] Job Search Bundle: 8 + 2 bonus = 10 credits — $15
- [ ] Premium Focus: 5 Premium reports = 15 credits — $20
- [ ] Career Sprint: 2 Basic + 2 Mid + 1 Premium = 9 credits — $14

---

## Product Phase 1 — Database & backend foundation

- [ ] Add `free_reports_remaining` (default 3) and `credit_balance` (default 0) to users table / `user_credits`
- [ ] Add `report_tier` enum (`trial | basic | mid | premium`) to reports table
- [ ] Add `share_token` (uuid, nullable) to reports table
- [ ] Add `expires_at` (timestamp, nullable) to reports table
- [ ] Create `credit_transactions` table
- [ ] Define bundle constants in backend config
- [ ] Update job postings schema: min 3 always; max by tier (3 trial / 5 basic / 8 mid / 10 premium)
- [ ] Create `GET /api/user/credits` — balance + trial credits remaining
- [ ] Create `GET /api/report/{id}/access` — unlock map per tier for frontend gating
- [ ] Create `POST /api/user/workflow/start` — validate tier, return posting limits
- [ ] Enforce trial quota server-side (decrement on resume upload / pipeline start)
- [ ] Set `expires_at` on report creation: trial = none · basic/mid = +30 days · premium = null (permanent)
- [ ] Return tier-aware access from API for locked sections (not just frontend hiding)
- [ ] Run migration `007_add_tier_and_credits.sql` on local **and** Supabase Postgres (production)

---

## Product Phase 2 — Homepage rewrite

- [ ] Remove monthly subscription pricing (Explorer / Pathfinder / Trailblazer)
- [ ] Hero CTA: "Start with 3 free reports — no credit card"
- [ ] 3 plan cards: Basic ($2) · Mid ($3) · Premium ($5) — no "Free plan" card
- [ ] Free trial callout above plan cards
- [ ] Credit bundle section (Starter, Job Search, Premium Focus, Career Sprint)
- [ ] Rewrite comparison table (posting limits, storage, features, credits)
- [ ] Replace FAQ (credits, posting limits, trial vs Basic, PDF vs browser print, mid-report upgrade)
- [ ] Remove all "/month" and "cancel anytime" language
- [ ] Premium unlock note under plan comparison (not a full section)
- [ ] PDF vs browser print callout
- [ ] Hero mission block (clarity over overwhelm); sample report carousel; expanded use cases; social proof near footer

---

## Product Phase 3 — Usage counter & tier picker modal

- [ ] Build `UsageCounter` component ("2/3 free reports used")
- [ ] Show in site nav when logged in
- [ ] Show on postings page with upgrade link
- [ ] Show on report footer when ≤1 trial credit remaining
- [ ] Build tier picker modal (Option A) — triggered when `free_reports_remaining === 0`
- [ ] Modal options: Basic (1 credit) · Mid (2 credits) · Premium (3 credits)
- [ ] Show credit balance in modal; "Buy credits" link when balance = 0
- [ ] Pass selected `workflow_tier` through RevueContext → postings → resume → processing
- [ ] Allow user to pick any tier (not forced to Basic)
- [ ] Frontend: send `workflow_tier` on `POST /api/job-postings`

---

## Product Phase 4 — Postings page (tier-aware)

- [ ] Enforce min 3 postings for all tiers
- [ ] Enforce max by tier: 3 (trial) / 5 (basic) / 8 (mid) / 10 (premium)
- [ ] Disable "Add another posting" when at tier max
- [ ] Show tier badge on page ("Trial" / "Basic — 1 credit" / etc.)
- [ ] Show posting count indicator ("3 of 5 postings")
- [ ] Target role picker ("Which role are you targeting most?")
- [ ] Update backend validation to reject over-limit postings per tier

---

## Product Phase 5 — Report hub (tabs, teasers, upsell)

- [ ] Add tab bar: Overview | Target Role | Rewrite | Interview Prep
- [ ] Overview tab = full current report (unchanged content)
- [ ] Build `LockedSection` component (blurred preview + unlock CTA)
- [ ] Target Role tab: teaser (trial/basic) · snapshot (mid) · deep-dive (premium)
- [ ] Rewrite tab: teaser (trial/basic) · 1 tip (mid) · full workspace (premium)
- [ ] Interview tab: teaser (trial/basic/mid) · full (premium)
- [ ] End-of-report upsell cards (NOT on processing page)
- [ ] PDF download button: disabled + CTA (trial) · enabled (basic+)
- [ ] Share link button: enabled all tiers
- [ ] Mid-report upgrade buttons: Basic→Mid (+1) · Mid→Premium (+1) · Basic→Premium (+2)
- [ ] Create `POST /api/report/{id}/upgrade` — deduct credit, update tier, trigger on-demand LLM
- [ ] Create `POST /api/report/{id}/share` — generate share token

---

## Product Phase 6 — PDF download & share links

- [ ] Gate PDF download by tier (trial = disabled, basic+ = enabled)
- [ ] Formatted PDF export (proper layout, page breaks — not browser print)
- [ ] Market PDF vs Cmd+P in disabled button CTA copy
- [ ] Build `/share/[token]` public read-only page (overview tab only)
- [ ] Create `GET /api/share/{token}` — public endpoint, overview only, no premium leakage
- [ ] Share page CTA: "Create your own Revue report — 3 free"

---

## Product Phase 7 — Stripe payments

- [ ] Stripe one-time checkout (not subscriptions)
- [ ] Single purchases: 1 credit ($2) · 2 credits ($3) · 3 credits ($5)
- [ ] Bundle: Starter Pack (5 credits, $9)
- [ ] Bundle: Job Search (10 credits, $15)
- [ ] Bundle: Premium Focus (15 credits, $20)
- [ ] Bundle: Career Sprint (9 credits, $14)
- [ ] Webhook: update `credit_balance` on successful payment
- [ ] Log all transactions in `credit_transactions`
- [ ] Build buy credits modal (singles + bundles)
- [ ] Show credit balance in nav + account page

---

## Product Phase 8 — Premium LLM sections (on-demand only)

- [ ] Target role snapshot LLM prompt + endpoint (mid tier, on unlock)
- [ ] Target role deep-dive LLM prompt + endpoint (premium, on unlock)
- [ ] 1 rewrite tip LLM prompt + endpoint (mid tier, on unlock)
- [ ] Full rewrite workspace LLM prompt + UI (premium, on unlock)
- [ ] Interview prep LLM prompt + UI (premium, on unlock)
- [ ] Do NOT run at pipeline time — generate only when tier unlocks
- [ ] Cache generated content on report record once created
- [ ] Surface `posting_similarities` in Mid snapshot UI where useful

---

## Product Phase 9 — Account page rewrite

- [ ] Remove old monthly plan cards (Explorer / Pathfinder / Trailblazer)
- [ ] Show credit balance + buy credits button
- [ ] Show bundle options
- [ ] Report history: tier badge, fit score, expiry warning (basic/mid), permanent badge (premium)
- [ ] Multi-select two reports → "Compare" button → `/compare?a=&b=`
- [ ] Contextual compare banner on new report if prior similar report exists (one line, dismissible)

---

## Product Phase 10 — Version compare

- [ ] Build `/compare` page (score delta, keyword diff, gap diff)
- [ ] Premium: full "why v2 is better" narrative
- [ ] Trial/basic/mid: teaser or score-only per plan
- [ ] NOTE: Compare pricing model — circle back later

---

## Product Phase 11 — Admin page

- [ ] Create `/admin` route — not in public nav
- [ ] `ADMIN_UIDS` env allowlist on all `/api/admin/*` routes
- [ ] Return 404 (not 403) for unauthorized access
- [ ] Frontend gate: redirect non-admin to `/`
- [ ] `robots.txt` disallow `/admin`
- [ ] Dashboard: total users, reports today/week, credit revenue, trial→paid conversion
- [ ] User search by email + manual credit grant
- [ ] Report list: job_id, user, tier, status, LLM health, expires_at
- [ ] Credit transaction log
- [ ] Pipeline failure log + avg processing time
- [ ] Audit log for all admin actions
- [ ] Security review: no admin via DB flag, RLS, share tokens, or frontend-only gate

---

## Product Phase 12 — Polish & launch prep

- [ ] Signup page copy: "3 free reports included"
- [ ] Resume page: tier badge ("Basic — 1 credit")
- [ ] Processing page: confirm NO upsell banners
- [ ] Confirm Cmd+P works but looks bad — PDF CTA references this
- [ ] Test trial → basic → mid → premium upgrade flow end-to-end
- [ ] Test mid-report upgrade without re-running pipeline
- [ ] Test all bundle purchases via Stripe test mode
- [ ] Test admin access with non-admin account (should 404)
- [ ] Test share links: public, read-only, no premium content leaked
- [ ] Test 30-day expiry on basic/mid reports
- [ ] Test posting max limits per tier (3/5/8/10)
- [ ] Test trial credit exhaustion → tier picker modal
- [ ] Test new-account workaround: still capped at 3 trial reports

---

# Part B — Security & platform (Phases 1–13)

## Cross-cutting principles (all security phases)

- **Fail closed:** auth, tier, and credit checks deny by default.
- **Server is source of truth:** never rely on frontend-only gating for paid features or PII.
- **Least privilege:** separate keys per environment; minimal DB role permissions.
- **Stateless API:** no in-memory session state on Render workers; use DB/Redis for shared state.
- **Observable:** every phase ships with a log/metric/alert or test that proves it works.

---

## Security Phase 1 — Baseline, secret management & audit readiness

**Goal:** Know what you have, where secrets live, and what “secure production” means for this repo.

**Tools:** Render env · Vercel env · Supabase dashboard · GitHub · `.env.example`

### Checklist

- [ ] Inventory all secrets: `DB_*`, `SUPABASE_SERVICE_ROLE_KEY`, `JWT_SECRET`, `GEMINI_API_KEY`, `SENTRY_DSN`, `REVUE_ADMIN_*`
- [ ] Confirm **only** `NEXT_PUBLIC_*` on Vercel; **never** service role or DB password in frontend
- [ ] Separate envs: local / staging / production with different DB and Supabase projects (or strict staging project)
- [ ] Document rotation procedure: Supabase service role, DB password, Gemini key, JWT secret
- [ ] Verify `.gitignore` covers `.env*`; scan repo history for leaked keys (GitHub secret scanning / trufflehog once)
- [ ] Align `.env.example` with Render + Vercel dashboards (single source doc)
- [ ] **Audits:** baseline checklist — who can access Render/Vercel/Supabase; enable 2FA on all three
- [ ] **Stateless deployment:** confirm API stores nothing critical only in process memory (credits/flags in Postgres)

**Success criteria:** Secret matrix doc exists; no secrets in git; admins use 2FA.

---

## Security Phase 2 — Authentication

**Goal:** One auth path in production; tokens verified correctly; reduced account-abuse surface.

**Tools:** Supabase Auth · Render `jwt_auth.py` · Vercel `AuthContext` / `api.ts`

### Checklist

- [x] Production uses **Supabase only** — legacy `/api/auth/signup` and `/api/auth/login` removed (`test_security.py`)
- [ ] Supabase: require **email confirmation** before trial/workflow
- [ ] Supabase: enable **auth rate limits**; add **CAPTCHA** (Turnstile/hCaptcha) on signup
- [ ] Supabase: password policy + leaked-password protection if available
- [ ] Backend: prefer **JWKS (RS256)** verification; service role only for fallback `/auth/v1/user`
- [ ] Frontend: token refresh on 401 (already in `api.ts`); remove or gate **production console logging** of auth/API config
- [ ] Decide token strategy: keep Bearer + `sessionStorage` short term; roadmap **httpOnly cookies** or tighter CSP if XSS risk grows
- [ ] Trial abuse: block disposable domains (Supabase hook or manual list); optional soft IP cap on trial starts (Security Phase 5)
- [ ] Document **authentication** flow for onboarding (diagram in Notion)

**Success criteria:** No dual-auth in prod; unverified emails cannot consume credits; pen-test auth section passes.

---

## Security Phase 3 — API intentions, authorization & tier enforcement

**Goal:** Every endpoint has a clear contract; users only read/write what they own and what their tier allows.

**Tools:** FastAPI routes · `database.py` ownership filters · `tiers.py` · share routes (future)

### Checklist

- [ ] **API intentions:** maintain an internal API catalog (route, auth, idempotent?, rate limit, tier, PII level)
- [ ] Disable FastAPI **`/docs` and `/redoc`** when `APP_ENV=production`
- [ ] **Server-side tier filtering** on `GET /report/{job_id}/content` (mirror share sanitization for locked sections)
- [ ] Verify every mutating route uses `get_current_user` + **`user_uid` in SQL** (reports, resume, postings, upgrade)
- [ ] Review public routes: `/api/share/{token}`, `/health`, `/user/bundles` — document why each is public; minimize data returned
- [ ] Admin: `REVUE_ADMIN_*` only in prod when needed; audit admin actions in logs
- [ ] **402/403** consistent responses for credits vs tier vs ownership
- [ ] Align trial credits: DB default `free_reports_remaining` vs `TRIAL_REPORTS_INCLUDED` in code

**Success criteria:** Direct API call cannot fetch premium report JSON on basic tier; OpenAPI not public in prod.

---

## Security Phase 4 — Input sanitization & validation

**Goal:** No injection, oversized payloads, or malicious uploads breaking app or PDF pipeline.

**Tools:** Pydantic schemas · `resume.py` · PDF generation (future) · `report.py`

### Checklist

- [ ] Keep/enforce posting length (20–20k) and tier posting counts
- [ ] Resume: PDF-only, content-type, **`MAX_RESUME_UPLOAD_BYTES`**, virus scan optional (ClamAV later)
- [ ] Validate `job_id` prefix and UUID formats on all path params
- [ ] **PDF POST path:** remove client HTML or sanitize with strict allowlist before PDF renderer; prefer server-generated HTML only
- [ ] Escape user-derived strings in server-built PDF HTML (`html.escape` on server path)
- [ ] JSON depth/size limits on large payloads if you add new endpoints
- [ ] Frontend: avoid `dangerouslySetInnerHTML`; sanitize any rich text if added later

**Success criteria:** OWASP-style input tests pass; no raw client HTML to PDF renderer.

---

## Security Phase 5 — Rate limiting, idempotency & credit abuse

**Goal:** Stop read/write spam, duplicate charges, and trial farming.

**Tools:** Render FastAPI · **Upstash Redis** (recommended) or Postgres counters · Supabase auth limits

### Rate limiting (suggested starting limits)

- [ ] Global per IP: ~100 req/min (Render or edge)
- [ ] Per user: job postings 10/h; resume upload 5/h; report content 60/min; upgrade 10/h
- [ ] Stricter limits on unauthenticated routes (share: per IP + token)
- [ ] Return **429** with `Retry-After`; log rate-limit events

### Idempotency

- [ ] **`credits_consumed` flag** on resume — document as idempotency key; verify retries don’t double-charge
- [ ] Workflow start: idempotent job batch creation or dedupe by user + posting hash if needed
- [ ] Upgrade endpoint: atomic SQL; add idempotency key header for client retries (`Idempotency-Key`)
- [ ] Report generation trigger: one active pipeline per `job_id` (lock row or status guard)

### Credit abuse

- [ ] Consume or **reserve credit at workflow start**, not only at resume upload (evaluate vs current design)
- [ ] Cap orphan `job_batches` without resume (count + TTL cleanup job)

**Success criteria:** Load test shows 429 under abuse; double POST resume does not deduct twice.

---

## Security Phase 6 — DDoS defense, DNS & network maturity

**Goal:** Reduce volumetric and application-layer attacks; mature edge and origin config.

**Tools:** Vercel · Render · Supabase · DNS registrar · optional Cloudflare in front

### Checklist

- [ ] **DNS:** correct A/CNAME for Vercel; API subdomain to Render; enable DNSSEC at registrar if supported
- [ ] **CORS:** production allowlist only your Vercel domain(s); no wildcard with credentials
- [ ] Render: HTTPS only; no sensitive data on `/health` `/ready`
- [ ] Vercel: **security headers** (CSP, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`)
- [ ] Consider **Cloudflare** (or Vercel DDoS + WAF on Pro) in front of API if attacks grow — rate limit at edge
- [ ] Supabase: use **connection pooler** (6543) on Render to avoid connection exhaustion
- [ ] Postgres **`sslmode=require`** in production connection string
- [ ] **Network maturity:** document trust boundaries (browser / Vercel / Render / Supabase / Gemini); no DB port public

**Success criteria:** Shodan-style scan shows no open DB; CORS fails from random origins.

---

## Security Phase 7 — Caching, CDN, edge computing & web performance

**Goal:** Fast, cheap reads where safe; never cache private report data at CDN incorrectly.

**Tools:** Vercel Edge/CDN · Next.js · optional Redis cache on Render

### Checklist

- [ ] **CDN (Vercel):** static assets `_next/static`, fonts, images — long cache; immutable
- [ ] **Do not CDN-cache** authenticated API responses (Render) unless explicit private cache rules — default **no cache** on `/api/*`
- [ ] Cache-safe public endpoints only: e.g. bundle catalog `GET /user/bundles` with short `Cache-Control: public, max-age=300` if unchanged often
- [ ] **Edge computing:** use Vercel middleware only for redirects, geo, A/B — not for secrets; auth stays Supabase + Bearer to Render
- [ ] **Web performance:** Core Web Vitals on marketing/home; lazy-load heavy report tabs; compress API JSON where large
- [ ] Optional Redis: cache JWKS keys with TTL; cache tier/access map per job_id briefly after upgrade
- [ ] Gemini: cache deterministic heuristic sections server-side if repeated calls (cost control)

**Success criteria:** Lighthouse improvement on static pages; zero leaked user reports via CDN cache headers audit.

---

## Security Phase 8 — Load handling, stress testing & fail tolerance

**Goal:** Know breaking points; degrade gracefully under pipeline/LLM slowness.

**Tools:** Render scaling · k6/Locust · Supabase pool limits · Gemini quotas

### Load handling

- [ ] Define SLOs: e.g. p95 API < 500ms excluding report generation; pipeline async acceptable
- [ ] Render: multiple workers/instances; set **request timeouts** for long PDF/LLM paths
- [ ] Queue or background task pattern for pipeline if sync blocks workers (future: Render background worker or separate service)

### Stress testing

- [ ] **Stress test** staging: concurrent logins, posting bursts, report content reads, share link hits
- [ ] Test **Gemini failure**: pipeline completes with heuristics; user sees clear status
- [ ] Test **DB pool exhaustion** recovery

### Fail tolerance

- [ ] **Stateless deployment:** any Render instance can serve any request; sticky sessions not required
- [ ] Migrations on startup: backup before migrate in prod runbook; backward-compatible migrations
- [ ] Circuit breaker or fallback when Supabase auth JWKS unreachable (cached keys + short outage window)
- [ ] Idempotent pipeline retries; `job` status `failed` with user-visible message

**Success criteria:** Staging k6 report documented; single instance kill doesn’t corrupt credits.

---

## Security Phase 9 — Backups & futureproof data modeling

**Goal:** Recover from disaster; schema evolves without locking you in.

**Tools:** Supabase backups · SQL migrations · `backend/migrations/`

### Backups

- [ ] Enable Supabase **Pro backups** (or verify free tier limits); test **restore to staging** once per quarter
- [ ] Export critical config (env names, not values) and migration history to Notion
- [ ] Runbook: RTO/RPO targets (e.g. RPO 24h on Pro daily backup)

### Futureproof data modeling

- [ ] **`credit_transactions` ledger** — append-only; balance derived or reconciled; supports Stripe later
- [ ] **`report_tier`** and feature flags in DB, not hardcoded only in frontend
- [ ] Version **`report_json`** schema (`schema_version` field) for migrations of report shape
- [ ] Soft-delete or retention policy for expired basic/mid reports (30-day rule — automate purge job)
- [ ] Optional **RLS** on Supabase tables as defense-in-depth if you ever expose Supabase client
- [ ] Dedicated Postgres **app role** with table-level GRANTs (not superuser)

**Success criteria:** Successful staging restore drill; new tier added without breaking old reports.

---

## Security Phase 10 — Monitoring, analytics & alerting

**Goal:** Detect abuse, outages, and cost spikes before users complain.

**Tools:** Sentry · Render logs · Supabase logs · Vercel Analytics · optional Datadog

### Monitoring

- [ ] Enable **Sentry** on Render (`send_default_pii=false`) and optionally Vercel frontend
- [ ] Alerts: 5xx rate, auth failure spike, 429 spike, credit deduction errors, pipeline failure rate
- [ ] Log correlation: keep **`X-Request-ID`**; never log Bearer tokens
- [ ] Uptime checks: Vercel home, Render `/health`, critical `GET` with synthetic auth in staging

### Analytics

- [ ] Product analytics (Plausible/Posthog/Vercel Analytics) — **no PII in events** (hash user id); document consent if EU
- [ ] Business metrics: trials started, credits consumed, upgrades, share link views
- [ ] Gemini usage/cost dashboard in Google AI Studio with budget alert

**Success criteria:** On-call runbook + one test alert fired successfully.

---

## Security Phase 11 — Automated testing & CI quality gates

**Goal:** Regressions caught before deploy; security-sensitive paths have tests.

**Tools:** GitHub Actions (`ci.yml`, `release.yml`) · pytest · frontend tests if any

### Checklist

- [ ] CI: `pytest` on every PR; include `test_tiers`, `test_admin`, auth/credits cases
- [ ] Add tests: tier-filtered report content; share sanitization; credit idempotency; CORS settings in prod config
- [ ] CI: `npm audit` / Dependabot; fail on high severity or waivers documented
- [ ] Staging deploy gate before production (release workflow placeholder → real deploy)
- [ ] Contract tests: OpenAPI snapshot internal only (generated in CI, not exposed in prod)

**Success criteria:** PR cannot merge with failing tests; tier bypass test exists and passes.

---

## Security Phase 12 — Webhooks, payments & external integrations

**Goal:** Safe future Stripe/billing and third-party callbacks without trusting client-side payment state.

**Tools:** Stripe (future) · Supabase Auth hooks · Render webhook routes · Gemini API

### Webhooks

- [ ] Stripe (when added): verify **signature**; idempotent processing by `event.id`; grant credits in `credit_transactions` only from webhook
- [ ] Supabase **Database Webhooks** or Auth hooks: optional sync user metadata; secure with secret header
- [ ] No webhook endpoints without auth/signature; rate limit webhook routes separately

### API intentions (integrations)

- [ ] Gemini: key only on Render; per-user quota tied to credits server-side
- [ ] Document all **outbound** calls: Supabase JWKS, Gemini, Sentry, future Stripe

**Success criteria:** Payment simulation in Stripe test mode grants credits exactly once per checkout.

---

## Security Phase 13 — Pen testing, continuous audits & program maturity

**Goal:** Validate the whole program; repeat on a schedule; close the loop on Security Phases 1–12.

**Tools:** External pentest or DIY OWASP · bug bounty later · quarterly review

### Pen testing (scope)

- [ ] Authenticated tier bypass (`/content`, PDF, upgrade)
- [ ] IDOR on `job_id`, resume files, workflow history
- [ ] Share token enumeration / oversharing
- [x] Legacy auth routes removed (`test_legacy_auth_routes_removed`)
- [ ] XSS on frontend → token theft
- [ ] SSRF/injection via PDF HTML path
- [ ] Admin bypass via env misconfiguration
- [ ] Supabase: anon key cannot read tables (confirm no PostgREST exposure if enabled)

### Stress testing (production-like)

- [ ] Annual or pre-launch **load test** against staging at 2–3× expected peak
- [ ] DDoS simulation: rate limits and edge behavior (coordinate with provider ToS)

### Audits (recurring)

- [ ] **Quarterly:** access review (Render/Vercel/Supabase/GitHub)
- [ ] **Quarterly:** secret rotation for at least one critical key
- [ ] **Quarterly:** dependency audit + backup restore drill
- [ ] **Annually:** external pen test or retest after major feature (payments, new PII)

### Maturity checklist (capstone)

- [ ] All Security Phase 1–12 success criteria marked done or waived with risk acceptance
- [ ] Incident response runbook: key rotation, disable signup, tighten rate limits, user notification
- [ ] Privacy: data retention map (reports, resumes, logs); align with privacy policy
- [ ] **Stateless deployment** verified under rolling Render deploy (no dropped auth if using refresh)
- [ ] Notion dashboard: phase status, owner, last verified date

**Success criteria:** Pen test report with no critical open items; quarterly audit calendar booked.

---

# Reference — maps & timeline

## Topic → phase (security)

| Topic | Primary phase |
|--------|----------------|
| Authentication | Security 2 |
| Analytics | Security 10 |
| DNS | Security 6 |
| Stress testing | Security 8, 13 |
| Pen testing | Security 13 |
| Load handling | Security 8 |
| Fail tolerance | Security 8 |
| Backups | Security 9 |
| Futureproof data modeling | Security 9 |
| DDoS defense | Security 5, 6 |
| Input sanitization | Security 4 |
| Rate limiting | Security 5 |
| Caching | Security 7 |
| Edge computing | Security 7 |
| Web performance | Security 7 |
| CDN | Security 7 |
| Monitoring | Security 10 |
| Network maturity | Security 6 |
| API intentions | Security 3, 12 |
| Idempotency | Security 5 |
| Automated testing | Security 11 |
| Webhooks | Security 12 |
| Secret management | Security 1 |
| Audits | Security 1, 13 |
| Stateless deployment | Security 1, 8, 13 |

## Product vs security alignment

| Product phase | Run security work in parallel |
|---------------|------------------------------|
| Product 1 (DB/credits) | Security 1, 3, 9 |
| Product 3–5 (workflow/tiers UI) | Security 2, 3, 5 |
| Product 6–7 (PDF/share/Stripe) | Security 4, 12 |
| Product 11 (admin) | Security 3, 13 |
| Product 12 (launch) | Security 6–8, 11, 13 |

## Suggested timeline (solo/small team)

| Track | Rough effort |
|--------|----------------|
| Product 1–3 | Now — workflow gating + UI |
| Product 4–7 | Next — report hub + payments |
| Security 1–3 | Week 1–2 (before marketing push) |
| Security 4–6 | Week 2–4 |
| Security 7–8 | Week 4–6 |
| Security 9–10 | Week 6–8 |
| Security 11–12 | Before Stripe / public launch |
| Security 13 | Before launch + quarterly |
| Product 8–12 | After core monetization path works |

## Render · Vercel · Supabase responsibility split

| Concern | Vercel | Render | Supabase | External |
|---------|--------|--------|----------|----------|
| DDoS / CDN | Primary for static | Origin protection; scale | Auth/DB host | Cloudflare optional |
| Secrets | Public env only | All backend secrets | Auth + DB creds | Gemini, Stripe, Sentry |
| Rate limit | Edge middleware (light) | App + Redis | Auth limits | — |
| Backups | Deploy history | — | Postgres backups | — |
| Auth | Supabase client | JWT verify | Identity | CAPTCHA |
| Monitoring | Analytics | Logs + Sentry | Dashboard metrics | Gemini billing |
