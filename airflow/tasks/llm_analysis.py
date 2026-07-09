"""LLM-powered skill extraction and narrative report generation using Gemini.

Replaces the heuristic token-frequency comparison with a gemini-2.0-flash call that:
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

_AI_INFRA_EVIDENCE_TERMS: tuple[str, ...] = (
    "model serving",
    "inference",
    "vector database",
    "gpu",
    "ml platform",
    "embedding pipeline",
    "llmops",
)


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
    first_lines = [ln.strip() for ln in resume_text.splitlines() if ln.strip()][:3]
    for line in first_lines:
        if any(ch.isdigit() for ch in line):
            continue
        words = re.findall(r"[a-zA-Z]+", line)
        if 1 <= len(words) <= 3:
            if normalized in {w.lower() for w in words}:
                return True
    return False


def _filter_section_three_candidates(skills: list[str], resume_text: str) -> list[str]:
    """Remove personal names, role labels, and contact artifacts from section-03 candidates."""
    return [skill for skill in skills if not _is_role_label_or_personal(skill, resume_text)]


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


def _apply_role_guardrails(result: dict[str, Any], resume_text: str) -> None:
    """Prevent AI-infra labeling unless resume shows strong infra-specific evidence."""
    role_positioning = result.get("role_positioning")
    if not isinstance(role_positioning, dict):
        return

    current_read = role_positioning.get("current_resume_read")
    if not isinstance(current_read, str):
        return

    normalized_current = current_read.lower()
    if "ai infrastructure" not in normalized_current:
        return

    normalized_resume = _normalize_text(resume_text)
    evidence_count = 0
    for term in _AI_INFRA_EVIDENCE_TERMS:
        normalized_term = _normalize_text(term)
        if normalized_term and normalized_term in normalized_resume:
            evidence_count += 1

    if evidence_count >= 2:
        return

    role_positioning["current_resume_read"] = (
        "Your resume currently reads most clearly as a Data Analyst profile based on reporting, KPI, and analytics-oriented evidence."
    )
    better_fit = [item for item in role_positioning.get("better_fit_roles", []) if isinstance(item, str)]
    if not better_fit:
        role_positioning["better_fit_roles"] = ["Data Analyst", "Business Analyst", "Financial Analyst"]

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
- overview / strengths_summary / gaps_summary: written for the candidate, professional tone, specific to the actual content.
- role_positioning: YOU are the single authoritative source for this section. No downstream code will override your output.
  Read the full resume text carefully before answering. Your reasoning must follow these steps in order:

  STEP 1 — Establish the primary identity from stated evidence:
    a) What does the candidate’s own summary/objective say? That language anchors the role family.
    b) What are their actual job titles (most recent first)?
    c) What is the dominant verb pattern in bullets? (“analysed”, “reported”, “presented” → analyst;
       “built”, “architected”, “deployed”, “migrated” → engineer/builder)
    d) Who is the work for? Stakeholders/business teams = analyst work. Other engineers/infra = engineering work.

  STEP 2 — Classify tools by HOW they are used, not just that they appear:
    - Using dbt/Snowflake/BigQuery to answer business questions = analyst/analytics-engineer skill layer.
    - Building and maintaining dbt/Snowflake/BigQuery infrastructure for others = analytics engineer/data engineer.
    - A resume that mentions dbt and Snowflake but whose bullets are about KPI dashboards, ad-hoc queries,
      and presenting findings to leadership is a Data Analyst resume with engineering skills, NOT an Analytics Engineer.

  STEP 3 — Pick the single best primary role label that fits the overall narrative:
    - If analyst evidence (summary, titles, business-impact bullets, stakeholder work) outweighs engineering
      evidence (build/deploy/architect bullets), the label must include “Analyst”.
    - Only label as a pure engineering role when engineering execution evidence dominates, not merely appears.
    - ALWAYS include “Data Analyst” or “Business Analyst” in better_fit_roles for any resume with meaningful analytical work.

  STEP 4 — Write current_resume_read:
    - 2-3 sentences. State the primary role label and cite 2-3 concrete pieces of evidence (actual job titles
      or actual bullet phrases) that justify it. Explain the narrative, not just the tool list.
    - DO NOT write “Your resume reads as a [Role] profile because it emphasizes [tool list].” That is not useful.

- role_positioning.better_fit_roles: 2-4 role titles competitive today. Always list the most conservative accurate
    title first. “Data Analyst” or “Business Analyst” MUST appear for any resume with analyst work.
- role_positioning.pivot_summary: 2-3 sentences. Reference actual items from missing_skills. Be concrete.
- role_positioning.pivot_tips: Exactly 3 tips. Each must reference a real gap from missing_skills or the
    resume. NEVER write purely generic tips without tying them to the specific posting requirements.
- recommendations: highly specific resume edits referencing real gaps from the analysis — NOT generic advice.
    - At least 3 recommendations must be explicit before/after rewrites in this exact style:
        Rewrite "<actual phrase from resume>" -> "<improved phrase>" | Why: <reason>
    - Use phrases that actually appear in the resume when possible; avoid inventing technologies not present in resume or postings.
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
        logger.warning("google-genai package not installed; skipping LLM analysis")
        return payload

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.warning("GEMINI_API_KEY not set; skipping LLM analysis")
        return payload

    resume_text = payload.get("resume_text", "")
    postings = payload.get("postings", [])

    if not isinstance(resume_text, str) or not resume_text.strip():
        logger.warning("Empty resume_text; skipping LLM analysis")
        return payload
    if not isinstance(postings, list) or not postings:
        logger.warning("No postings available; skipping LLM analysis")
        return payload

    client = genai.Client(api_key=api_key)
    full_prompt = _SYSTEM_PROMPT + "\n\n" + _build_prompt(resume_text, postings)

    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=full_prompt,
            config=genai_types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.15,
                max_output_tokens=1800,
            ),
        )
        raw = response.text or "{}"
        result: dict[str, Any] = json.loads(raw)
    except Exception:
        logger.exception("LLM analysis call failed; falling back to heuristic pipeline")
        return payload

    if not isinstance(result, dict):
        logger.error("LLM returned a non-dict response; skipping LLM analysis")
        return payload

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

    _apply_role_guardrails(result, resume_text)

    logger.info(
        "Gemini analysis complete: job_id=%s matched=%d missing=%d resume_skills=%d posting_requirements=%d",
        payload.get("job_id"),
        len(llm_matched),
        len(llm_missing),
        len(llm_resume_skills),
        len(llm_posting_reqs),
    )

    updated_payload = dict(payload)
    updated_payload["llm_analysis"] = result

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
