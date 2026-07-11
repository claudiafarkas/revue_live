"""LLM-powered skill extraction and narrative report generation using Gemini.

Replaces the heuristic token-frequency comparison with a Gemini Flash call that:
  1. Extracts real skills / tools / requirements from both resume and postings.
  2. Matches them semantically (handles synonyms and close equivalents).
  3. Produces analyst-grade narrative paragraphs and specific recommendations.

The module degrades gracefully — if the ``google-genai`` package is not installed or
``GEMINI_API_KEY`` is not set the pipeline continues unchanged using the
heuristic results from compare_resume.

Get a free API key at https://aistudio.google.com (no billing required for the free tier).
"""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any

try:
    from tasks.compare_resume import filter_meaningful_keywords
except ModuleNotFoundError:  # pragma: no cover - supports local direct imports
    from .compare_resume import filter_meaningful_keywords

logger = logging.getLogger(__name__)

_MAX_RESUME_CHARS = 4000
_MAX_POSTINGS_CHARS = 6000

_ROLE_TAXONOMY: dict[str, tuple[str, ...]] = {
    "Software Engineer": (
        "software engineer",
        "backend",
        "frontend",
        "full stack",
        "api",
        "node",
        "react",
        "typescript",
        "system design",
    ),
    "AI Infrastructure Engineer": (
        "ai infrastructure",
        "llm",
        "model serving",
        "inference",
        "vector database",
        "gpu",
        "prompt",
        "ml platform",
    ),
    "MLOps Engineer": (
        "mlops",
        "model deployment",
        "kubernetes",
        "docker",
        "airflow",
        "ml pipeline",
        "monitoring",
        "feature store",
    ),
    "Data Engineer": (
        "data engineer",
        "etl",
        "elt",
        "spark",
        "warehouse",
        "dbt",
        "airflow",
        "pipeline",
        "snowflake",
        "bigquery",
    ),
    "Data Analyst": (
        "data analyst",
        "dashboard",
        "tableau",
        "power bi",
        "insights",
        "kpi",
        "a/b test",
        "business intelligence",
        "excel",
    ),
    "Business Analyst": (
        "business analyst",
        "requirements gathering",
        "stakeholder management",
        "process improvement",
        "business process",
        "user stories",
        "gap analysis",
    ),
    "Product Manager": (
        "product manager",
        "product roadmap",
        "prioritization",
        "go to market",
        "customer discovery",
        "feature strategy",
    ),
    "Project Manager": (
        "project manager",
        "project planning",
        "timeline",
        "risk management",
        "pmp",
        "delivery",
    ),
    "DevOps Engineer": (
        "devops",
        "ci/cd",
        "infrastructure as code",
        "terraform",
        "cloud",
        "observability",
        "incident",
    ),
    "Cloud Engineer": (
        "cloud engineer",
        "aws",
        "azure",
        "gcp",
        "serverless",
        "cloud architecture",
    ),
    "Cybersecurity Analyst": (
        "security analyst",
        "siem",
        "soc",
        "threat detection",
        "incident response",
        "vulnerability",
    ),
    "Financial Analyst": (
        "financial analyst",
        "forecasting",
        "budget",
        "financial model",
        "variance analysis",
        "p&l",
    ),
    "Accountant": (
        "accountant",
        "gaap",
        "journal entry",
        "reconciliation",
        "accounts payable",
        "accounts receivable",
    ),
    "Marketing Manager": (
        "marketing",
        "campaign",
        "seo",
        "paid media",
        "content strategy",
        "brand",
    ),
    "Sales Representative": (
        "sales",
        "pipeline generation",
        "quota",
        "crm",
        "prospecting",
        "closing",
    ),
    "Customer Success Manager": (
        "customer success",
        "onboarding",
        "retention",
        "account management",
        "renewal",
    ),
    "UX/UI Designer": (
        "ux",
        "ui",
        "figma",
        "wireframe",
        "prototyping",
        "design system",
        "user research",
    ),
    "Graphic Designer": (
        "graphic design",
        "adobe",
        "photoshop",
        "illustrator",
        "branding",
        "visual design",
    ),
    "Laboratory Technician": (
        "laboratory",
        "lab technician",
        "sample preparation",
        "quality control",
        "pipette",
        "assay",
        "microscopy",
        "lims",
        "specimen",
    ),
    "Registered Nurse": (
        "registered nurse",
        "patient care",
        "clinical",
        "medication",
        "triage",
        "charting",
    ),
    "Teacher": (
        "teacher",
        "curriculum",
        "classroom",
        "lesson plan",
        "student assessment",
    ),
    "Research Scientist": (
        "research",
        "publication",
        "experiment",
        "hypothesis",
        "statistical analysis",
        "peer reviewed",
    ),
    "HR Specialist": (
        "human resources",
        "recruiting",
        "onboarding",
        "employee relations",
        "benefits",
        "talent acquisition",
    ),
    "Operations Manager": (
        "operations",
        "sop",
        "workflow optimization",
        "inventory",
        "process efficiency",
        "vendor management",
    ),
    "Legal Counsel": (
        "legal",
        "contracts",
        "compliance",
        "litigation",
        "regulatory",
        "policy",
    ),
}

_NON_ADJACENT_ROLE_PAIRS: set[tuple[str, str]] = {
    ("Data Analyst", "Laboratory Technician"),
    ("Data Analyst", "Registered Nurse"),
    ("Software Engineer", "Laboratory Technician"),
}

_ROLE_HARD_EVIDENCE: dict[str, tuple[str, ...]] = {
    "AI Infrastructure Engineer": (
        "model serving",
        "inference",
        "vector database",
        "gpu",
        "ml platform",
        "embedding pipeline",
        "llmops",
    ),
    "MLOps Engineer": (
        "model deployment",
        "feature store",
        "ml pipeline",
        "model monitoring",
        "kubernetes",
    ),
}

_ANALYST_SIGNAL_TERMS: tuple[str, ...] = (
    "data analyst",
    "dashboard",
    "tableau",
    "power bi",
    "excel",
    "kpi",
    "reporting",
    "insights",
    "sql",
    "business intelligence",
)

_SYSTEM_PROMPT = """\
You are a precise, professional resume analyst with deep expertise in talent acquisition.
When given a resume and job postings you reason from the resume narrative first — reading
job titles, summary language, bullet verb patterns, and stakeholder context — before
counting tool keywords. A candidate who uses dbt to build dashboards for a business
team is an analyst. A candidate who builds dbt infrastructure for other engineers is an
analytics engineer. Context determines role identity, not tool presence alone.
Always respond with valid JSON only — no markdown fences, no extra explanation.\
"""

_USER_PROMPT_TEMPLATE = """\
Analyze the resume and job postings below. Return a single JSON object with \
exactly these keys:

{{
  "resume_skills": [...],
  "posting_requirements": [...],
  "matched_skills": [...],
    "strengths_for_section_03": [...],
  "missing_skills": [...],
  "resume_experience_level": "junior|mid|senior|principal",
  "posting_experience_level": "junior|mid|senior|principal",
  "fit_assessment": "strong|moderate|emerging",
  "overview": "3-4 sentence analyst-grade overall assessment of fit.",
  "strengths_summary": "2-3 sentences on what the candidate does well relative to these roles.",
  "gaps_summary": "2-3 sentences on gaps or under-represented experience.",
    "role_positioning": {{
        "current_resume_read": "1-2 sentences describing what role the resume currently reads closest to.",
        "better_fit_roles": ["role 1", "role 2", "role 3"],
        "pivot_summary": "2-3 sentences explaining how to pivot toward the target role or improve fit for the current role family.",
        "pivot_tips": [
            "specific tip 1",
            "specific tip 2",
            "specific tip 3"
        ]
    }},
  "recommendations": [
        "Rewrite \"<actual resume phrase>\" -> \"<improved resume bullet>\" | Why: <short rationale tied to posting requirements>",
        "Rewrite \"<actual resume phrase>\" -> \"<improved resume bullet>\" | Why: <short rationale tied to posting requirements>",
        "Rewrite \"<actual resume phrase>\" -> \"<improved resume bullet>\" | Why: <short rationale tied to posting requirements>",
        "Add bullet under <section>: \"<new bullet with tool + scope + metric>\" | Why: <gap addressed>",
        "Add targeted summary line: \"<summary line aligned with role language>\" | Why: <fit improvement>"
  ]
}}

Field definitions:
- resume_skills: every specific skill, tool, technology, certification, or qualification found in the resume.
- posting_requirements: every specific skill, tool, or requirement extracted from the job postings (deduplicated across all postings).
- matched_skills: skills clearly present in the resume that address a job requirement — allow synonyms and close equivalents (e.g. "Postgres" matches "relational databases").
- strengths_for_section_03: 4-8 items that should appear in report section "Where Your Resume Is Strongest".
    - Include ONLY concrete tools, technologies, or specific skill phrases clearly evidenced in the resume.
    - NEVER include: personal names, surnames, email addresses, phone numbers, profile URLs, company names,
      geographic locations, job titles, role descriptors (e.g. "full-stack", "developer", "engineer",
      "senior", "junior", "analyst" as standalone words), or generic adjectives.
    - Good examples: "python", "sql", "tableau", "kpi reporting", "data modeling", "bigquery", "a/b testing".
    - Bad examples: "alex", "cucos", "full-stack", "developer", "remote", "new york", "gmail.com".
- missing_skills: requirements from the postings not adequately represented in the resume.
- fit_assessment: overall fit band — "strong" (clear match), "moderate" (partial overlap), or "emerging" (significant gaps).
- overview / strengths_summary / gaps_summary: written for the candidate, professional tone, specific to the actual content.
- role_positioning: YOU are the single authoritative source for this section. No downstream code will override your output.
  Read the full resume text carefully before answering. Your reasoning must follow these steps in order:

  STEP 1 — Establish the primary identity from stated evidence:
    a) What does the candidate's own summary/objective say? That language anchors the role family.
    b) What are their actual job titles (most recent first)?
    c) What is the dominant verb pattern in bullets? ("analysed", "reported", "presented" → analyst;
       "built", "architected", "deployed", "migrated" → engineer/builder)
    d) Who is the work for? Stakeholders/business teams = analyst work. Other engineers/infra = engineering work.

  STEP 2 — Classify tools by HOW they are used, not just that they appear:
    - Using dbt/Snowflake/BigQuery to answer business questions = analyst/analytics-engineer skill layer.
    - Building and maintaining dbt/Snowflake/BigQuery infrastructure for others = analytics engineer/data engineer.
    - A resume that mentions dbt and Snowflake but whose bullets are about KPI dashboards, ad-hoc queries,
      and presenting findings to leadership is a Data Analyst resume with engineering skills, NOT an Analytics Engineer.

  STEP 3 — Pick the single best primary role label that fits the overall narrative:
    - The primary label should match how a recruiter would screen the resume on first read.
    - If analyst evidence (summary, titles, business-impact bullets, stakeholder work) outweighs
      engineering evidence (build/deploy/architect bullets), the label must include "Analyst".
    - Only label as a pure engineering role (Analytics Engineer, Data Engineer, etc.) when engineering
      execution evidence dominates the resume, not merely appears.
    - ALWAYS include "Data Analyst" or "Business Analyst" in better_fit_roles for any resume that has
      meaningful analytical work, even if other roles are also listed.

  STEP 4 — Write current_resume_read:
    - 2-3 sentences. State the primary role label and cite 2-3 concrete pieces of evidence from the resume
      (actual job titles or actual bullet phrases) that justify it.
    - Example for an analyst-with-engineering-skills resume:
      "Your resume reads most clearly as a Data Analyst with strong analytics engineering skills. The analyst
       identity is primary — your summary, stakeholder-facing impact bullets, and KPI reporting language
       dominate. dbt, Snowflake, and BigQuery appear as tools you use to answer business questions, not as
       infrastructure you own and build."
    - DO NOT write generic text like "Your resume reads as a [Role] profile because it emphasizes [tool list]."
      That tells the candidate nothing useful. Explain the narrative, not just the tools.

- role_positioning.better_fit_roles: 2-4 role titles the candidate is plausibly competitive for TODAY.
    - Always list the most conservative accurate title first (closest match to what they are now).
    - Adjacent means realistic next-step, not aspirational leap (Data Analyst → Analytics Engineer is adjacent;
      Data Analyst → AI Infrastructure Engineer is not without ML infrastructure evidence).
    - For any resume with analyst work, "Data Analyst" or "Business Analyst" MUST appear in this list.
- role_positioning.pivot_summary: 2-3 sentences. Explain specifically what is missing from the resume
    relative to the job postings (reference actual items from missing_skills). Be concrete, not generic.
- role_positioning.pivot_tips: Exactly 3 tips. Each must reference a real gap from missing_skills or a
    real weakness observed in the resume. NEVER write generic tips like "Rewrite your summary" unless
    you also specify what the new summary should emphasise based on the actual posting requirements.
- recommendations: highly specific resume edits referencing real gaps from the analysis — NOT generic advice.
    - At least 3 recommendations must be explicit before/after rewrites in this exact style:
        Rewrite "<actual phrase from resume>" -> "<improved phrase>" | Why: <reason>
    - The "<actual phrase from resume>" must be a verbatim substring from the resume text (copy exact words, do not paraphrase).
    - If you cannot find a suitable verbatim phrase for a rewrite, use a non-rewrite recommendation instead.
    - Never invent technologies, projects, outcomes, or certifications that are not present in resume/postings.
    - Keep each recommendation to 1-2 sentences max.

RESUME:
{resume}

JOB POSTINGS:
{postings}\
"""


def _build_prompt(resume_text: str, postings: list[str]) -> str:
    combined_postings = "\n---\n".join(postings)[:_MAX_POSTINGS_CHARS]
    resume_snippet = resume_text[:_MAX_RESUME_CHARS]
    return _USER_PROMPT_TEMPLATE.format(resume=resume_snippet, postings=combined_postings)


# Standalone words that are role descriptors, not skills/tools — block them
# from being stored in resume_skills or strengths_for_section_03.
_ROLE_LABEL_TOKENS: frozenset[str] = frozenset({
    "developer", "engineer", "analyst", "manager", "specialist", "architect",
    "consultant", "intern", "lead", "associate", "senior", "junior", "staff",
    "principal", "director", "coordinator", "designer", "scientist",
    "full-stack", "fullstack", "frontend", "backend", "full stack",
    "remote", "hybrid", "onsite", "contract", "part-time", "full-time",
})


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s/+.-]", " ", value.lower())).strip()


def _is_role_label_or_personal(value: str, resume_text: str) -> bool:
    """Return True when a skill string is a role descriptor, personal name, or contact artifact."""
    normalized = _normalize_text(value)
    if not normalized or len(normalized) <= 2:
        return True
    if "@" in normalized or ".com" in normalized or ".io" in normalized:
        return True
    if len(normalized) > 40:
        return True
    if normalized in _ROLE_LABEL_TOKENS:
        return True
    # Block standalone short words that appear only in the resume header
    # (likely first/last name).  Check first 3 lines for ≤3-word sequences.
    first_lines = [ln.strip() for ln in resume_text.splitlines() if ln.strip()][:3]
    for line in first_lines:
        if any(ch.isdigit() for ch in line):
            continue
        words = re.findall(r"[a-zA-Z]+", line)
        if 1 <= len(words) <= 3:
            if normalized in {w.lower() for w in words}:
                return True
    return False


def _filter_section_three_candidates(
    skills: list[str], resume_text: str
) -> list[str]:
    """Remove personal names, role labels, and contact artifacts from section-03 candidates."""
    return [
        skill for skill in skills
        if not _is_role_label_or_personal(skill, resume_text)
    ]


def _is_skill_evidenced_in_resume(skill: str, resume_text: str, resume_skills: list[str]) -> bool:
    """Return True when a matched skill is directly evidenced by resume text or extracted resume skills."""
    normalized_skill = _normalize_text(skill)
    if not normalized_skill:
        return False

    normalized_resume = _normalize_text(resume_text)
    if normalized_skill in normalized_resume:
        return True

    normalized_resume_skills = [_normalize_text(item) for item in resume_skills if isinstance(item, str)]
    return any(normalized_skill in candidate or candidate in normalized_skill for candidate in normalized_resume_skills)


def _filter_evidenced_matches(matched_skills: list[str], resume_text: str, resume_skills: list[str]) -> list[str]:
    """Drop matched skills that are not lexically evidenced in the resume."""
    return [
        skill
        for skill in matched_skills
        if _is_skill_evidenced_in_resume(skill, resume_text, resume_skills)
    ]


def _extract_role_from_current_read(value: str) -> str | None:
    if not value:
        return None
    match = re.search(
        r"\b(?:reads(?:\s+most\s+clearly)?\s+as|as)\s+(?:an?|the)\s+([a-z][a-z0-9/\-\s]+?)(?:\s+profile\b|\s+role\b|\s+because\b|[.,;]|$)",
        value,
        re.IGNORECASE,
    )
    if not match:
        return None
    extracted = re.sub(r"\s+", " ", match.group(1)).strip(" .,:;-")
    return extracted.title() if extracted else None


def _infer_role_candidates(resume_text: str, resume_skills: list[str]) -> list[dict[str, Any]]:
    normalized_resume = _normalize_text(resume_text)
    normalized_skills = [_normalize_text(skill) for skill in resume_skills if isinstance(skill, str)]
    scored: list[dict[str, Any]] = []

    for role, keywords in _ROLE_TAXONOMY.items():
        score = 0
        matched_terms: list[str] = []
        for keyword in keywords:
            normalized_keyword = _normalize_text(keyword)
            in_resume = bool(normalized_keyword and normalized_keyword in normalized_resume)
            in_skills = any(normalized_keyword and normalized_keyword in skill for skill in normalized_skills)
            if in_resume or in_skills:
                score += 1
                matched_terms.append(keyword)

        if score > 0:
            scored.append({"role": role, "score": score, "matched_terms": matched_terms[:6]})

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored


def _are_roles_non_adjacent(left: str, right: str) -> bool:
    pair = (left, right)
    reverse_pair = (right, left)
    return pair in _NON_ADJACENT_ROLE_PAIRS or reverse_pair in _NON_ADJACENT_ROLE_PAIRS


def _count_role_hard_evidence(role: str, normalized_resume: str, normalized_skills: list[str]) -> int:
    """Count strong role-specific evidence terms in resume text/skills."""
    required_terms = _ROLE_HARD_EVIDENCE.get(role, ())
    evidence_count = 0
    for term in required_terms:
        normalized_term = _normalize_text(term)
        in_resume = bool(normalized_term and normalized_term in normalized_resume)
        in_skills = any(normalized_term and normalized_term in skill for skill in normalized_skills)
        if in_resume or in_skills:
            evidence_count += 1
    return evidence_count


def _count_analyst_signals(normalized_resume: str, normalized_skills: list[str]) -> int:
    """Count analyst-oriented role signals in resume text/skills."""
    count = 0
    for term in _ANALYST_SIGNAL_TERMS:
        normalized_term = _normalize_text(term)
        in_resume = bool(normalized_term and normalized_term in normalized_resume)
        in_skills = any(normalized_term and normalized_term in skill for skill in normalized_skills)
        if in_resume or in_skills:
            count += 1
    return count


def _pick_calibration_candidate(candidates: list[dict[str, Any]], resume_text: str, resume_skills: list[str]) -> dict[str, Any] | None:
    """Pick top candidate, but avoid infra-heavy roles without strong resume evidence."""
    if not candidates:
        return None

    normalized_resume = _normalize_text(resume_text)
    normalized_skills = [_normalize_text(skill) for skill in resume_skills if isinstance(skill, str)]

    for candidate in candidates:
        role = str(candidate.get("role", ""))
        if role in _ROLE_HARD_EVIDENCE and _count_role_hard_evidence(role, normalized_resume, normalized_skills) < 2:
            continue
        return candidate

    return candidates[0]


def _calibrate_role_positioning(result: dict[str, Any], resume_text: str, resume_skills: list[str]) -> None:
    candidates = _infer_role_candidates(resume_text, resume_skills)
    if not candidates:
        return

    top_candidate = _pick_calibration_candidate(candidates, resume_text, resume_skills)
    if top_candidate is None:
        return

    top_role = str(top_candidate["role"])
    top_score = int(top_candidate["score"])
    adjacent_roles = [str(item["role"]) for item in candidates[:3]]
    evidence_terms = [str(item) for item in top_candidate.get("matched_terms", [])]
    normalized_resume = _normalize_text(resume_text)
    normalized_skills = [_normalize_text(skill) for skill in resume_skills if isinstance(skill, str)]
    hard_evidence_count = _count_role_hard_evidence(top_role, normalized_resume, normalized_skills)
    analyst_signal_count = _count_analyst_signals(normalized_resume, normalized_skills)

    role_positioning = result.get("role_positioning")
    if not isinstance(role_positioning, dict):
        role_positioning = {}
        result["role_positioning"] = role_positioning

    llm_current_read = role_positioning.get("current_resume_read")
    llm_primary_role = _extract_role_from_current_read(llm_current_read) if isinstance(llm_current_read, str) else None

    should_override = False
    # The LLM reads the full resume text and is the authoritative source for
    # role positioning.  We never replace a role the LLM produced; we only
    # back-fill `better_fit_roles` when it is absent.
    if llm_primary_role is not None:
        # LLM provided a role reading — preserve it entirely, only fill gaps.
        if not role_positioning.get("better_fit_roles") and adjacent_roles:
            role_positioning["better_fit_roles"] = adjacent_roles
        logger.debug(
            "Keeping LLM role positioning: llm_primary=%s top_heuristic=%s",
            llm_primary_role,
            top_role,
        )
        return

    # No LLM role reading at all — use taxonomy as a last-resort fallback.
    if top_score >= 3:
        evidence_clause = f" because it emphasizes {', '.join(evidence_terms[:4])}" if evidence_terms else ""
        role_positioning["current_resume_read"] = (
            f"Your resume currently reads most clearly as a {top_role} profile{evidence_clause}."
        )
        role_positioning["better_fit_roles"] = adjacent_roles
        logger.info(
            "Role positioning filled from taxonomy (no LLM reading): top_role=%s score=%d",
            top_role,
            top_score,
        )
    elif not role_positioning.get("better_fit_roles") and adjacent_roles:
        role_positioning["better_fit_roles"] = adjacent_roles


def _api_error_reason(exc: Exception) -> str:
    """Map Gemini SDK failures to internal skip-reason codes for logs and diagnostics."""
    code = getattr(exc, "code", None)
    if code == 429:
        return "api_error_429_quota"
    if code == 401:
        return "api_error_401_unauthorized"
    if code == 403:
        return "api_error_403_forbidden"
    if code == 404:
        return "api_error_404_model_not_found"
    if code == 400:
        return "api_error_400_bad_request"
    if code in {500, 502, 503, 504}:
        return f"api_error_{code}_unavailable"
    if code is not None:
        return f"api_error_{code}"
    return "api_error"


_DEFAULT_GEMINI_MODEL_CANDIDATES: tuple[str, ...] = (
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash",
)


def _gemini_model_candidates() -> list[str]:
    """Build an ordered list of Gemini models to try for this deployment."""
    configured = os.getenv("GEMINI_MODEL", "").strip()
    candidates: list[str] = []
    if configured:
        candidates.append(configured)
    for model_name in _DEFAULT_GEMINI_MODEL_CANDIDATES:
        if model_name not in candidates:
            candidates.append(model_name)
    return candidates


def _generate_gemini_json(
    client: Any,
    *,
    model_name: str,
    full_prompt: str,
    genai_types: Any,
) -> dict[str, Any]:
    """Call Gemini and parse a JSON object response."""
    response = client.models.generate_content(
        model=model_name,
        contents=full_prompt,
        config=genai_types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.15,
            max_output_tokens=4096,
        ),
    )
    raw = response.text or "{}"
    result: dict[str, Any] = json.loads(raw)
    if not isinstance(result, dict):
        raise ValueError("LLM returned a non-dict JSON response")
    return result


def _skip_llm(payload: dict[str, Any], reason: str) -> dict[str, Any]:
    """Return payload unchanged but record why Gemini was not applied."""
    updated = dict(payload)
    updated["llm_skip_reason"] = reason
    logger.warning("LLM analysis skipped: job_id=%s reason=%s", payload.get("job_id"), reason)
    return updated


def analyze_with_llm(payload: dict[str, Any]) -> dict[str, Any]:
    """Run Gemini-based skill extraction and narrative generation.

    Returns an enriched copy of ``payload`` with two new keys:
    - ``llm_analysis``: raw structured output from Gemini.
    - ``comparison``: patched in-place with LLM-quality skill lists and a
      recalculated ``match_score``.

    If the call cannot be made (missing package/key, API error) the original
    payload is returned unmodified so downstream heuristic steps still run.
    """
    try:
        from google import genai  # lazy — keeps module importable without google-genai
        from google.genai import types as genai_types
    except ImportError:
        return _skip_llm(payload, "google_genai_not_installed")

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return _skip_llm(payload, "gemini_api_key_not_set")

    resume_text = payload.get("resume_text", "")
    postings = payload.get("postings", [])

    if not isinstance(resume_text, str) or not resume_text.strip():
        return _skip_llm(payload, "empty_resume_text")
    if not isinstance(postings, list) or not postings:
        return _skip_llm(payload, "no_postings")

    client = genai.Client(api_key=api_key)
    full_prompt = _SYSTEM_PROMPT + "\n\n" + _build_prompt(resume_text, postings)
    model_candidates = _gemini_model_candidates()
    logger.info(
        "Starting Gemini analysis: job_id=%s model_candidates=%s",
        payload.get("job_id"),
        model_candidates,
    )

    result: dict[str, Any] | None = None
    model_used: str | None = None
    last_reason = "api_error_404_model_not_found"

    for model_name in model_candidates:
        try:
            result = _generate_gemini_json(
                client,
                model_name=model_name,
                full_prompt=full_prompt,
                genai_types=genai_types,
            )
            model_used = model_name
            logger.info("Gemini analysis succeeded: job_id=%s model=%s", payload.get("job_id"), model_name)
            break
        except json.JSONDecodeError:
            logger.exception(
                "LLM returned invalid JSON; falling back to heuristic pipeline: job_id=%s model=%s",
                payload.get("job_id"),
                model_name,
            )
            return _skip_llm(payload, "invalid_json_response")
        except Exception as exc:
            last_reason = _api_error_reason(exc)
            if last_reason == "api_error_404_model_not_found":
                logger.warning(
                    "Gemini model unavailable; trying next candidate: job_id=%s model=%s",
                    payload.get("job_id"),
                    model_name,
                )
                continue
            logger.exception(
                "LLM analysis call failed; falling back to heuristic pipeline: job_id=%s model=%s reason=%s",
                payload.get("job_id"),
                model_name,
                last_reason,
            )
            return _skip_llm(payload, last_reason)

    if result is None or model_used is None:
        logger.error(
            "All Gemini model candidates unavailable: job_id=%s candidates=%s last_reason=%s",
            payload.get("job_id"),
            model_candidates,
            last_reason,
        )
        return _skip_llm(payload, last_reason)

    llm_matched_raw = [s for s in result.get("matched_skills", []) if isinstance(s, str)]
    llm_section_three_raw = [s for s in result.get("strengths_for_section_03", []) if isinstance(s, str)]
    llm_missing_raw = [s for s in result.get("missing_skills", []) if isinstance(s, str)]
    llm_posting_reqs_raw = [s for s in result.get("posting_requirements", []) if isinstance(s, str)]
    llm_resume_skills_raw = [s for s in result.get("resume_skills", []) if isinstance(s, str)]

    llm_matched = filter_meaningful_keywords(llm_matched_raw)
    llm_section_three = filter_meaningful_keywords(llm_section_three_raw)
    llm_missing = filter_meaningful_keywords(llm_missing_raw)
    llm_posting_reqs = filter_meaningful_keywords(llm_posting_reqs_raw)
    # Strip role labels and personal names from resume_skills before they
    # propagate into comparison["resume_keywords"] and the heuristic pool.
    llm_resume_skills = [
        s for s in filter_meaningful_keywords(llm_resume_skills_raw)
        if not _is_role_label_or_personal(s, resume_text)
    ]

    llm_matched = _filter_evidenced_matches(llm_matched, resume_text, llm_resume_skills)
    # Clean section-03 candidates: evidence check + role-label/personal filter.
    llm_section_three = _filter_section_three_candidates(
        _filter_evidenced_matches(llm_section_three, resume_text, llm_resume_skills),
        resume_text,
    )
    if not llm_section_three:
        llm_section_three = _filter_section_three_candidates(llm_matched[:8], resume_text)

    # Persist the section-specific strengths list for downstream report rendering.
    result["strengths_for_section_03"] = llm_section_three

    _calibrate_role_positioning(result, resume_text, llm_resume_skills)

    logger.info(
        "Gemini analysis complete: job_id=%s matched=%d missing=%d resume_skills=%d posting_requirements=%d "
        "has_overview=%s fit_assessment=%s section_three=%d",
        payload.get("job_id"),
        len(llm_matched),
        len(llm_missing),
        len(llm_resume_skills),
        len(llm_posting_reqs),
        bool(result.get("overview")),
        result.get("fit_assessment"),
        len(llm_section_three),
    )

    updated_payload = dict(payload)
    updated_payload["llm_analysis"] = result
    updated_payload["llm_model_used"] = model_used

    # Patch the comparison dict with LLM-quality skill lists and recalculate score.
    comparison = dict(payload.get("comparison", {}))
    if llm_matched or llm_missing:
        denominator = max(len(llm_posting_reqs), len(llm_matched) + len(llm_missing), 1)
        comparison["matched_keywords"] = llm_matched
        comparison["missing_keywords"] = llm_missing
        comparison["posting_keywords"] = llm_posting_reqs
        comparison["resume_keywords"] = llm_resume_skills
        comparison["match_score"] = round(len(llm_matched) / denominator, 3)
        updated_payload["comparison"] = comparison

    return updated_payload
