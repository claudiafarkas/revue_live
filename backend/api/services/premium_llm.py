"""On-demand Gemini prompts for tier-gated premium report sections."""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any

from api.services.premium_sections import PremiumSectionKey, build_section_record

logger = logging.getLogger(__name__)

_MAX_RESUME_CHARS = 4000
_MAX_POSTING_CHARS = 2500

_REWRITE_LINE = re.compile(
    r'^Rewrite\s+"(?P<before>[\s\S]+?)"\s*->\s*"(?P<after>[\s\S]+?)"\s*\|\s*Why:\s*(?P<why>[\s\S]+)$',
    re.IGNORECASE,
)

_DEFAULT_GEMINI_MODEL_CANDIDATES: tuple[str, ...] = (
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash",
)

_GENERATOR_ORDER: tuple[PremiumSectionKey, ...] = (
    "target_role_snapshot",
    "target_role_deep_dive",
    "rewrite_tip",
    "rewrite_workspace",
    "interview_prep",
)


def _truncate(text: str, limit: int) -> str:
    cleaned = text.strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3].rstrip() + "..."


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _string_list(value: Any, *, limit: int = 12) -> list[str]:
    items: list[str] = []
    for item in _as_list(value):
        if isinstance(item, str) and item.strip():
            items.append(item.strip())
        if len(items) >= limit:
            break
    return items


def _resolve_target_posting_index(context: dict[str, Any]) -> int:
    postings = _as_list(context.get("postings"))
    explicit = context.get("target_posting_index")
    if isinstance(explicit, int) and 0 <= explicit < len(postings):
        return explicit

    report_json = _as_dict(context.get("report_json"))
    highlights = _as_dict(report_json.get("highlights"))
    similarities = _as_list(highlights.get("posting_similarities"))
    best_index = 0
    best_score = -1.0
    for index, score in enumerate(similarities):
        if isinstance(score, (int, float)) and float(score) > best_score:
            best_score = float(score)
            best_index = index
    if best_index < len(postings):
        return best_index
    return 0


def _target_posting_label(index: int) -> str:
    return f"Posting {index + 1}"


def _report_highlights(context: dict[str, Any]) -> dict[str, Any]:
    report_json = _as_dict(context.get("report_json"))
    return _as_dict(report_json.get("highlights"))


def _report_summary(context: dict[str, Any]) -> dict[str, Any]:
    report_json = _as_dict(context.get("report_json"))
    return _as_dict(report_json.get("summary"))


def _gemini_model_candidates() -> list[str]:
    configured = os.getenv("GEMINI_MODEL", "").strip()
    candidates: list[str] = []
    if configured:
        candidates.append(configured)
    for model_name in _DEFAULT_GEMINI_MODEL_CANDIDATES:
        if model_name not in candidates:
            candidates.append(model_name)
    return candidates


def _call_gemini_json(system_prompt: str, user_prompt: str) -> tuple[dict[str, Any] | None, str]:
    """Call Gemini and return parsed JSON plus source label."""
    try:
        from google import genai
        from google.genai import types as genai_types
    except ImportError:
        return None, "heuristic"

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None, "heuristic"

    client = genai.Client(api_key=api_key)
    full_prompt = system_prompt.strip() + "\n\n" + user_prompt.strip()

    for model_name in _gemini_model_candidates():
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=full_prompt,
                config=genai_types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.2,
                    max_output_tokens=4096,
                ),
            )
            raw = response.text or "{}"
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                logger.info("Premium Gemini generation succeeded: model=%s", model_name)
                return parsed, "gemini"
        except json.JSONDecodeError:
            logger.exception("Premium Gemini returned invalid JSON: model=%s", model_name)
            return None, "heuristic"
        except Exception:
            logger.warning("Premium Gemini model unavailable: model=%s", model_name, exc_info=True)
            continue

    return None, "heuristic"


def _build_target_role_snapshot_heuristic(context: dict[str, Any]) -> dict[str, Any]:
    highlights = _report_highlights(context)
    summary = _report_summary(context)
    target_index = _resolve_target_posting_index(context)
    similarities = [
        round(float(score), 4)
        for score in _as_list(highlights.get("posting_similarities"))
        if isinstance(score, (int, float))
    ]
    strengths = _string_list(highlights.get("section_three_strengths"), limit=3)
    gaps = _string_list(highlights.get("missing_keywords"), limit=5)
    narrative = _as_dict(_as_dict(context.get("report_json")).get("narrative"))
    role_positioning = _as_dict(narrative.get("role_positioning"))
    better_fit_roles = _string_list(role_positioning.get("better_fit_roles"), limit=3)
    current_read = str(role_positioning.get("current_resume_read") or "").strip()
    if not current_read:
        current_read = (
            "Your resume shows partial overlap with the target posting family, with clear room to strengthen "
            "posting-specific evidence."
        )

    target_score = similarities[target_index] if target_index < len(similarities) else summary.get("match_score")

    return {
        "primary_role": better_fit_roles[0] if better_fit_roles else None,
        "current_resume_read": current_read,
        "better_fit_roles": better_fit_roles,
        "target_posting_index": target_index,
        "target_posting_label": _target_posting_label(target_index),
        "target_posting_fit_score": target_score,
        "top_strengths": strengths,
        "top_gaps": gaps,
        "posting_similarities": similarities,
        "snapshot_summary": (
            f"Best match: {_target_posting_label(target_index)}. "
            f"Lead with {', '.join(strengths[:2]) or 'your strongest tools'} and close gaps around "
            f"{', '.join(gaps[:3]) or 'posting requirements'}."
        ),
    }


def _build_target_role_snapshot(context: dict[str, Any]) -> dict[str, Any]:
    highlights = _report_highlights(context)
    summary = _report_summary(context)
    target_index = _resolve_target_posting_index(context)
    postings = _as_list(context.get("postings"))
    target_posting = postings[target_index] if target_index < len(postings) else ""
    similarities = _as_list(highlights.get("posting_similarities"))

    system_prompt = (
        "You are a senior resume analyst. Return ONLY valid JSON matching the requested schema. "
        "Ground every claim in the supplied resume and postings."
    )
    user_prompt = f"""
Create a target-role snapshot for a Mid-tier report unlock.

Return JSON with keys:
- primary_role (string|null)
- current_resume_read (string, 2-3 sentences)
- better_fit_roles (array of up to 3 strings)
- target_posting_index (integer, use {target_index})
- target_posting_label (string)
- target_posting_fit_score (number 0-1 or null)
- top_strengths (array of up to 3 concise strings)
- top_gaps (array of up to 5 missing requirement strings)
- posting_similarities (array of numbers, preserve order when provided)
- snapshot_summary (string, one actionable paragraph)

Context:
- Match score: {summary.get("match_score")}
- Fit label: {summary.get("fit_label")}
- Matched keywords: {_string_list(highlights.get("matched_keywords"), limit=12)}
- Missing keywords: {_string_list(highlights.get("missing_keywords"), limit=12)}
- Posting similarities: {similarities[:12]}
- Target posting index: {target_index}

Resume:
{_truncate(str(context.get("resume_text") or ""), _MAX_RESUME_CHARS)}

Target posting:
{_truncate(str(target_posting), _MAX_POSTING_CHARS)}

All postings count: {len(postings)}
""".strip()

    parsed, source = _call_gemini_json(system_prompt, user_prompt)
    if parsed:
        parsed.setdefault("target_posting_index", target_index)
        parsed.setdefault("target_posting_label", _target_posting_label(target_index))
        parsed.setdefault("posting_similarities", similarities[:12])
        return build_section_record(status="ready", content=parsed, source=source)

    return build_section_record(
        status="ready",
        content=_build_target_role_snapshot_heuristic(context),
        source="heuristic",
    )


def _build_target_role_deep_dive_heuristic(context: dict[str, Any]) -> dict[str, Any]:
    snapshot = _build_target_role_snapshot_heuristic(context)
    highlights = _report_highlights(context)
    gaps = _string_list(highlights.get("missing_keywords"), limit=4)
    target_role = snapshot.get("primary_role") or "your target role"
    gap_label = ", ".join(gaps) if gaps else "core posting requirements"

    return {
        "positioning_statement": (
            f"Position yourself as a {target_role} candidate by making posting-aligned outcomes visible in the "
            f"first third of the resume and backing each claim with scope, tools, and measurable impact."
        ),
        "pivot_plan": [
            {
                "phase": "Reposition",
                "timeframe": "Week 1",
                "focus": "Make the target role legible in a quick recruiter scan.",
                "actions": [
                    {
                        "text": f"Rewrite the summary to name {target_role} and the business outcomes you own.",
                        "sub_points": [
                            "Keywords to lead with: business impact, stakeholder outcomes, scope owned.",
                            "Example opener: 'Data analyst delivering forecast accuracy and executive-ready insights.'",
                        ],
                    },
                    {
                        "text": "Move the strongest posting-aligned bullets to page one.",
                        "sub_points": [
                            "Pick 3 bullets that mirror the target posting language most directly.",
                        ],
                    },
                    {
                        "text": f"Mirror requirement language around {gap_label}.",
                        "sub_points": [
                            f"Use posting terms explicitly where true: {gap_label}.",
                        ],
                    },
                ],
            },
            {
                "phase": "Strengthen proof",
                "timeframe": "Weeks 2–3",
                "focus": "Close the highest-impact evidence gaps from this report.",
                "actions": [
                    {
                        "text": f"Add one quantified bullet showing {gaps[0] if gaps else 'a core requirement'} with stakeholder context."
                        if gaps
                        else "Add one quantified bullet per major role block.",
                        "sub_points": [
                            "Include tool, scope, stakeholder, and one measurable result.",
                            "Example project: rebuild a reporting workflow and cut manual prep time by 30%.",
                        ],
                    },
                    *[
                        {
                            "text": f"Complete a hands-on project implementing {gap}.",
                            "sub_points": [
                                f"Example project: apply {gap} to a small portfolio or work sample tied to the target role.",
                            ],
                        }
                        for gap in gaps[1:3]
                    ],
                    {
                        "text": "Rewrite resume bullets to emphasize opportunity sizing and business value over task completion.",
                        "sub_points": [
                            "Keywords to use: revenue impact, cost savings, forecast accuracy, stakeholder adoption, cycle time.",
                        ],
                    },
                ],
            },
            {
                "phase": "Target and iterate",
                "timeframe": "Week 4+",
                "focus": "Tailor versions for adjacent role families and re-run Revue after edits.",
                "actions": [
                    {
                        "text": f"Tailor a version for each adjacent role: {', '.join(snapshot.get('better_fit_roles') or [])}.",
                        "sub_points": [
                            "Save one resume variant per role family with the top 3 bullets reordered.",
                        ],
                    },
                    {
                        "text": "Rehearse gap stories using Interview Prep.",
                        "sub_points": [
                            "Prepare one STAR story per top gap before applying.",
                        ],
                    },
                    {
                        "text": "Run a second Revue after edits to measure score movement.",
                        "sub_points": [
                            "Compare match score and missing keywords against this report baseline.",
                        ],
                    },
                ],
            },
        ],
        "tailored_tips": [
            {
                "area": f"Gap: {gap}",
                "tip": f"Lead with {gap} in at least one recent-role bullet so ATS and recruiters see direct overlap.",
                "evidence_prompt": f"Describe a project where {gap} changed a team decision, workflow, or KPI.",
            }
            for gap in gaps
        ],
        "side_by_side": {
            "resume_signals": _string_list(highlights.get("resume_keywords"), limit=8),
            "posting_requirements": _string_list(highlights.get("posting_keywords"), limit=8),
            "alignment_notes": snapshot.get("snapshot_summary") or "",
        },
        "action_plan": [
            f"Update the summary to target {target_role}.",
            "Add one metric-backed bullet per top gap.",
            "Mirror the target posting language in your top three bullets.",
        ],
    }


def _infer_pivot_sub_points(text: str) -> list[str]:
    normalized = text.lower()
    if "a/b test" in normalized or "experimental design" in normalized:
        return [
            "Example project: simulate a pricing or feature rollout test in Python (statsmodels/scipy) and document lift, sample size, and significance.",
            "Keywords to use: experiment design, hypothesis testing, statistical significance, control group.",
        ]
    if "docker" in normalized or "ci/cd" in normalized or "production-ready" in normalized:
        return [
            "Example project: containerize a notebook model, add a GitHub Actions test step, and deploy a read-only inference endpoint.",
            "Keywords to use: MLOps, deployment pipeline, reproducibility, monitoring.",
        ]
    if "dbt" in normalized:
        return [
            "Example project: rebuild one reporting workflow as dbt models with tests and documentation.",
            "Keywords to use: ELT, data modeling, transformation layer, lineage.",
        ]
    if "rewrite resume" in normalized or "opportunity sizing" in normalized or "business value" in normalized:
        return [
            "Keywords to use: revenue impact, cost savings, forecast accuracy, stakeholder adoption, cycle time.",
            "Example rewrite: replace task language with scope, stakeholder, and one measurable result.",
        ]
    if "blog post" in normalized or "case study" in normalized:
        return [
            "Example outline: problem → approach → metric moved → lessons learned in 600–900 words.",
            "Keywords to use: product impact, technical depth, cross-functional outcome.",
        ]
    if "star" in normalized:
        return [
            "Example prompt: Situation, Task, Action, Result — one story per top gap.",
            "Prepare a 60-second and a 3-minute version for each story.",
        ]
    if "hands-on project" in normalized or "implementing" in normalized:
        return [
            "Keep scope small: one portfolio repo or work sample tied to the target posting language.",
            "Document tool stack, decision criteria, and one measurable outcome in the README.",
        ]
    if "summary" in normalized:
        return [
            "Keywords to lead with: business impact, stakeholder outcomes, scope owned.",
            "Name the target role and the outcome metric you influence in the first sentence.",
        ]
    if "bullet" in normalized or "quantified" in normalized:
        return [
            "Include tool, scope, stakeholder, and one measurable result in the same bullet.",
            "Example: reduce manual prep time by 30% for a named stakeholder group.",
        ]
    return [
        "Make this concrete: pick one tool, one stakeholder, and one metric you can cite in a bullet or project README.",
    ]


def _normalize_pivot_action(action: Any) -> dict[str, Any]:
    if isinstance(action, str) and action.strip():
        text = action.strip()
        return {"text": text, "sub_points": _infer_pivot_sub_points(text)}
    if isinstance(action, dict):
        text = action.get("text")
        if not isinstance(text, str) or not text.strip():
            return {"text": "", "sub_points": []}
        sub_points = [
            str(point).strip()
            for point in _as_list(action.get("sub_points"))
            if isinstance(point, str) and point.strip()
        ]
        if not sub_points:
            sub_points = _infer_pivot_sub_points(text.strip())
        return {"text": text.strip(), "sub_points": sub_points[:2]}
    return {"text": "", "sub_points": []}


def _normalize_pivot_plan(content: dict[str, Any]) -> dict[str, Any]:
    pivot_plan = content.get("pivot_plan")
    if not isinstance(pivot_plan, list):
        return content

    normalized_plan: list[dict[str, Any]] = []
    for milestone in pivot_plan:
        if not isinstance(milestone, dict):
            continue
        actions = [
            _normalize_pivot_action(action)
            for action in _as_list(milestone.get("actions"))
        ]
        actions = [action for action in actions if action.get("text")]
        normalized_plan.append(
            {
                "phase": str(milestone.get("phase", "")).strip(),
                "timeframe": str(milestone.get("timeframe", "")).strip(),
                "focus": str(milestone.get("focus", "")).strip(),
                "actions": actions,
            }
        )

    content["pivot_plan"] = normalized_plan
    return content


def _build_target_role_deep_dive(context: dict[str, Any]) -> dict[str, Any]:
    highlights = _report_highlights(context)
    target_index = _resolve_target_posting_index(context)
    postings = _as_list(context.get("postings"))
    target_posting = postings[target_index] if target_index < len(postings) else ""

    system_prompt = (
        "You are a senior career strategist. Return ONLY valid JSON. "
        "Provide a premium deep-dive with side-by-side alignment and a sequenced action plan."
    )
    user_prompt = f"""
Create a Premium target-role deep-dive.

Return JSON with keys:
- positioning_statement (string)
- pivot_plan (array of 3-4 objects: phase, timeframe, focus, actions[] where each action is an object with text and sub_points[]; include 3-4 actions per phase; every action MUST include 1-2 sub_points with concrete examples such as sample projects, keywords to use, or proof cues)
- tailored_tips (array of objects: area, tip, evidence_prompt)
- side_by_side (object: resume_signals[], posting_requirements[], alignment_notes)
- action_plan (array of 3-5 concise action strings)

Resume:
{_truncate(str(context.get("resume_text") or ""), _MAX_RESUME_CHARS)}

Target posting:
{_truncate(str(target_posting), _MAX_POSTING_CHARS)}

Matched keywords: {_string_list(highlights.get("matched_keywords"), limit=15)}
Missing keywords: {_string_list(highlights.get("missing_keywords"), limit=15)}
Strengths: {_string_list(highlights.get("section_three_strengths"), limit=5)}
""".strip()

    parsed, source = _call_gemini_json(system_prompt, user_prompt)
    if parsed:
        return build_section_record(status="ready", content=_normalize_pivot_plan(parsed), source=source)

    return build_section_record(
        status="ready",
        content=_normalize_pivot_plan(_build_target_role_deep_dive_heuristic(context)),
        source="heuristic",
    )


def _extract_rewrite_from_recommendations(context: dict[str, Any]) -> dict[str, str] | None:
    report_json = _as_dict(context.get("report_json"))
    for item in _as_list(report_json.get("recommendations")):
        if not isinstance(item, str):
            continue
        match = _REWRITE_LINE.match(item.strip())
        if match:
            return {
                "before": match.group("before").strip(),
                "after": match.group("after").strip(),
                "why": match.group("why").strip(),
            }
    return None


def _build_rewrite_tip_heuristic(context: dict[str, Any]) -> dict[str, Any]:
    existing = _extract_rewrite_from_recommendations(context)
    if existing:
        return existing

    highlights = _report_highlights(context)
    gaps = _string_list(highlights.get("missing_keywords"), limit=3)
    gap_label = gaps[0] if gaps else "posting requirements"
    resume_text = str(context.get("resume_text") or "")
    sample_line = ""
    for line in resume_text.splitlines():
        cleaned = line.strip("•*- \t")
        if len(cleaned.split()) >= 6:
            sample_line = cleaned
            break

    before = sample_line or "Delivered cross-functional projects with stakeholders across the business."
    after = (
        f"{before} Added explicit evidence for {gap_label}, including tools, scope, and a measurable outcome."
    )
    return {
        "before": before,
        "after": after,
        "why": f"Surfaces {gap_label} in a scannable bullet aligned to the target posting.",
    }


def _build_rewrite_tip(context: dict[str, Any]) -> dict[str, Any]:
    highlights = _report_highlights(context)
    system_prompt = (
        "You are a resume editor. Return ONLY valid JSON with one high-impact rewrite grounded in the resume."
    )
    user_prompt = f"""
Create ONE rewrite tip for a Mid-tier unlock.

Return JSON with keys:
- before (string, an existing or paraphrased resume bullet)
- after (string, improved bullet)
- why (string, one sentence)

Resume:
{_truncate(str(context.get("resume_text") or ""), _MAX_RESUME_CHARS)}

Missing keywords: {_string_list(highlights.get("missing_keywords"), limit=10)}
Matched keywords: {_string_list(highlights.get("matched_keywords"), limit=10)}
""".strip()

    parsed, source = _call_gemini_json(system_prompt, user_prompt)
    if parsed and all(isinstance(parsed.get(key), str) for key in ("before", "after", "why")):
        return build_section_record(status="ready", content=parsed, source=source)

    return build_section_record(
        status="ready",
        content=_build_rewrite_tip_heuristic(context),
        source="heuristic",
    )


def _build_rewrite_workspace_heuristic(context: dict[str, Any]) -> dict[str, Any]:
    highlights = _report_highlights(context)
    gaps = _string_list(highlights.get("missing_keywords"), limit=6)
    tip = _build_rewrite_tip_heuristic(context)
    rewrites = [{**tip, "section": "Experience"}]
    for gap in gaps[1:4]:
        rewrites.append(
            {
                "before": tip["before"],
                "after": f"{tip['after']} Emphasize {gap} with a metric or scope detail.",
                "why": f"Adds explicit overlap for {gap}.",
                "section": "Experience",
            }
        )

    resume_text = str(context.get("resume_text") or "").strip()
    keywords_added = gaps[:5]
    ats_resume = resume_text
    if keywords_added:
        ats_resume += "\n\nCore keywords: " + ", ".join(keywords_added)

    return {
        "rewrites": rewrites,
        "recruiter_glance": {
            "overall": "B+",
            "label": "Competitive with gaps",
            "headline": "Strong baseline profile; add posting-specific proof in the first third of the resume.",
            "signals": [
                {
                    "label": "Keyword alignment",
                    "score": "7/10",
                    "note": "Good overlap on core tools; missing orchestration and scope signals.",
                },
                {
                    "label": "Impact clarity",
                    "score": "6/10",
                    "note": "Several bullets describe tasks more than measurable outcomes.",
                },
            ],
        },
        "ats_resume_text": ats_resume,
        "formatting_notes": [
            "Use a plain-text or DOCX template without tables or text boxes.",
            "Keep section headers standard: Summary, Experience, Skills, Education.",
        ],
        "keywords_added": keywords_added,
    }


def _build_rewrite_workspace(context: dict[str, Any]) -> dict[str, Any]:
    highlights = _report_highlights(context)
    system_prompt = (
        "You are a resume strategist. Return ONLY valid JSON for a Premium rewrite workspace."
    )
    user_prompt = f"""
Create a Premium rewrite workspace.

Return JSON with keys:
- rewrites (array of 3-6 objects: before, after, why, section)
- recruiter_glance (object: overall, label, headline, signals[{label, score, note}])
- ats_resume_text (string, plain-text resume draft)
- formatting_notes (array of strings)
- keywords_added (array of strings)

Resume:
{_truncate(str(context.get("resume_text") or ""), _MAX_RESUME_CHARS)}

Missing keywords: {_string_list(highlights.get("missing_keywords"), limit=12)}
Matched keywords: {_string_list(highlights.get("matched_keywords"), limit=12)}
Strengths: {_string_list(highlights.get("section_three_strengths"), limit=5)}
""".strip()

    parsed, source = _call_gemini_json(system_prompt, user_prompt)
    if parsed and isinstance(parsed.get("rewrites"), list):
        return build_section_record(status="ready", content=parsed, source=source)

    return build_section_record(
        status="ready",
        content=_build_rewrite_workspace_heuristic(context),
        source="heuristic",
    )


def _build_interview_prep_heuristic(context: dict[str, Any]) -> dict[str, Any]:
    highlights = _report_highlights(context)
    target_index = _resolve_target_posting_index(context)
    postings = _as_list(context.get("postings"))
    target_posting = postings[target_index] if target_index < len(postings) else ""
    gaps = _string_list(highlights.get("missing_keywords"), limit=5)
    strengths = _string_list(highlights.get("section_three_strengths"), limit=5)

    return {
        "field_track": "general",
        "field_track_label": "General professional",
        "chosen_jd": {
            "index": target_index,
            "preview": _truncate(target_posting, 420),
            "role_title": None,
            "explicitly_chosen": isinstance(context.get("target_posting_index"), int),
            "posting_label": _target_posting_label(target_index),
        },
        "paths": {
            "primary_label": "Behavioral interview path",
            "primary_questions": [
                "Tell me about a time you translated ambiguous requirements into a deliverable stakeholders trusted.",
                "Describe a project where you had to learn a new tool quickly to meet a deadline.",
                "Walk me through a decision you made with incomplete data.",
            ],
            "secondary_label": "Role-depth interview path",
            "secondary_questions": [
                f"How have you applied {strengths[0]} in a production or client-facing context?"
                if strengths
                else "How do you validate that your work improved a business outcome?",
                f"Where is your evidence thinnest for {gaps[0]} and how would you address that in this role?"
                if gaps
                else "Which requirement in this posting would you need the most ramp-up time on?",
            ],
        },
        "personalized": {
            "strengths": strengths,
            "gap_questions": [
                f"Tell me about a time you used {gap} to improve a workflow or KPI." for gap in gaps[:4]
            ],
            "jd_specific_questions": [
                "Which requirement in this posting is already represented in your resume, and where?",
                "What would you build or improve in the first 30 days based on this JD?",
            ],
            "talking_points": [
                f"Lead with {strength} when discussing recent impact." for strength in strengths[:3]
            ],
        },
        "star_prompts": [
            {
                "question": f"Tell me about a time you demonstrated {gap}.",
                "situation_prompt": "Situation: team, scope, and constraint. Task: your responsibility. Action: steps you took. Result: metric or outcome.",
                "gap_area": gap,
            }
            for gap in gaps[:3]
        ],
    }


def _build_interview_prep(context: dict[str, Any]) -> dict[str, Any]:
    highlights = _report_highlights(context)
    target_index = _resolve_target_posting_index(context)
    postings = _as_list(context.get("postings"))
    target_posting = postings[target_index] if target_index < len(postings) else ""

    system_prompt = (
        "You are an interview coach. Return ONLY valid JSON for Premium interview preparation."
    )
    user_prompt = f"""
Create Premium interview prep personalized to the target posting and resume.

Return JSON with keys:
- field_track (string slug)
- field_track_label (string)
- chosen_jd (object: index, preview, role_title|null, explicitly_chosen, posting_label)
- paths (object: primary_label, primary_questions[], secondary_label, secondary_questions[])
- personalized (object: strengths[], gap_questions[], jd_specific_questions[], talking_points[])
- tool_prep (array of objects: tool, status [ready|brush_up|learn], status_label, practice_ideas[])
- questions_to_ask (object: jd_specific[], general[])
- star_prompts (array of objects: question, situation_prompt, gap_area)

Target posting index: {target_index}
Explicitly chosen: {isinstance(context.get("target_posting_index"), int)}

Resume:
{_truncate(str(context.get("resume_text") or ""), _MAX_RESUME_CHARS)}

Target posting:
{_truncate(str(target_posting), _MAX_POSTING_CHARS)}

Strengths: {_string_list(highlights.get("section_three_strengths"), limit=6)}
Missing keywords: {_string_list(highlights.get("missing_keywords"), limit=8)}
""".strip()

    parsed, source = _call_gemini_json(system_prompt, user_prompt)
    if parsed and isinstance(parsed.get("paths"), dict):
        return build_section_record(status="ready", content=parsed, source=source)

    return build_section_record(
        status="ready",
        content=_build_interview_prep_heuristic(context),
        source="heuristic",
    )


def generate_version_compare_narrative(
    *,
    context_a: dict[str, Any],
    context_b: dict[str, Any],
    score_delta: dict[str, Any],
    diffs: dict[str, Any],
) -> dict[str, Any]:
    """Generate or heuristic-fallback narrative explaining why report B is stronger."""
    report_json_a = _as_dict(context_a.get("report_json"))
    report_json_b = _as_dict(context_b.get("report_json"))
    summary_a = _as_dict(report_json_a.get("summary"))
    summary_b = _as_dict(report_json_b.get("summary"))
    highlights_a = _as_dict(report_json_a.get("highlights"))
    highlights_b = _as_dict(report_json_b.get("highlights"))

    system_prompt = """
You compare two resume report versions (A = earlier, B = later) for the same search.
Return strict JSON with keys:
- narrative (string, 2-4 sentences explaining why B is stronger/weaker and what changed)
- summary_points (array of 2-5 short bullet strings)
Be specific about keyword and gap movement. Do not invent facts beyond the inputs.
""".strip()

    user_prompt = f"""
Report A summary:
- match_score: {summary_a.get("match_score")}
- embedding_similarity: {summary_a.get("embedding_similarity")}
- fit_label: {summary_a.get("fit_label")}
- matched_keywords: {_string_list(highlights_a.get("matched_keywords"), limit=12)}
- missing_keywords: {_string_list(highlights_a.get("missing_keywords"), limit=12)}

Report B summary:
- match_score: {summary_b.get("match_score")}
- embedding_similarity: {summary_b.get("embedding_similarity")}
- fit_label: {summary_b.get("fit_label")}
- matched_keywords: {_string_list(highlights_b.get("matched_keywords"), limit=12)}
- missing_keywords: {_string_list(highlights_b.get("missing_keywords"), limit=12)}

Score delta (percent points): {score_delta}
Keyword diff: {diffs}
""".strip()

    parsed, source = _call_gemini_json(system_prompt, user_prompt)
    if parsed and isinstance(parsed.get("narrative"), str):
        content = {
            "narrative": parsed["narrative"].strip(),
            "summary_points": _string_list(parsed.get("summary_points"), limit=6),
        }
        return {
            "status": "ready",
            "generated_at": build_section_record(status="ready")["generated_at"],
            "source": source,
            "content": content,
        }

    from api.services.report_compare import build_heuristic_compare_narrative

    return {
        "status": "ready",
        "generated_at": build_section_record(status="ready")["generated_at"],
        "source": "heuristic",
        "content": build_heuristic_compare_narrative(score_delta=score_delta, diffs=diffs),
    }


_GENERATORS: dict[PremiumSectionKey, Any] = {
    "target_role_snapshot": _build_target_role_snapshot,
    "target_role_deep_dive": _build_target_role_deep_dive,
    "rewrite_tip": _build_rewrite_tip,
    "rewrite_workspace": _build_rewrite_workspace,
    "interview_prep": _build_interview_prep,
}


def generate_premium_section(context: dict[str, Any], section_key: PremiumSectionKey) -> dict[str, Any]:
    """Generate one premium section record from report context."""
    generator = _GENERATORS[section_key]
    try:
        return generator(context)
    except Exception as exc:
        logger.exception(
            "Premium section generation failed: job_id=%s section=%s",
            context.get("job_id"),
            section_key,
        )
        return build_section_record(status="failed", error=str(exc), source="error")


def generate_premium_sections_for_job(
    job_id: str,
    section_keys: list[PremiumSectionKey],
    *,
    user_uid: str | None = None,
) -> dict[str, dict[str, Any]]:
    """Generate and persist one or more premium sections for a report."""
    from api.services.premium_sections import (
        get_section_record,
        is_section_ready,
        load_report_generation_context,
        persist_premium_section,
    )

    context = load_report_generation_context(job_id, user_uid=user_uid)
    if context is None:
        raise ValueError(f"Unknown job_id '{job_id}'.")

    report_json = _as_dict(context.get("report_json"))
    results: dict[str, dict[str, Any]] = {}

    for section_key in section_keys:
        cached = get_section_record(report_json, section_key)
        if cached:
            cached_status = cached.get("status")
            if cached_status in {"ready", "failed"}:
                results[section_key] = cached
                continue

        if is_section_ready(report_json, section_key):
            record = get_section_record(report_json, section_key)
            if record:
                results[section_key] = record
                continue

        record = generate_premium_section(context, section_key)
        persist_premium_section(job_id, section_key, record)
        results[section_key] = record

        premium_sections = _as_dict(report_json.get("premium_sections"))
        premium_sections[section_key] = record
        report_json["premium_sections"] = premium_sections
        context["report_json"] = report_json

    return results


def ensure_premium_sections_for_tier(job_id: str, report_tier: str) -> None:
    """Generate all premium sections unlocked by a report tier if not already cached."""
    from api.services.premium_sections import sections_for_tier
    from api.services.tiers import normalize_report_tier

    normalized = normalize_report_tier(report_tier)
    unlocked = sections_for_tier(normalized)
    ordered = [key for key in _GENERATOR_ORDER if key in unlocked]
    if not ordered:
        return

    logger.info("Ensuring premium sections: job_id=%s tier=%s sections=%s", job_id, normalized, ordered)
    generate_premium_sections_for_job(job_id, ordered)
