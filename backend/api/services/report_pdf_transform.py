"""Transform full report payloads into a de-duplicated PDF-only view model."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from api.schemas.report_pdf import ReportPdfDocument, ReportPdfRewriteEntry, ReportPdfSection


@dataclass
class PdfOverviewView:
    headline_verdict: str
    why_explanation: str
    bio: str
    highlight_bullets: list[str] = field(default_factory=list)
    tool_chips: list[str] = field(default_factory=list)
    strength_chips: list[str] = field(default_factory=list)
    gap_chips: list[str] = field(default_factory=list)


@dataclass
class PdfPivotMilestone:
    phase: str
    timeframe: str
    focus: str
    actions: list[str]


@dataclass
class PdfTargetRoleView:
    verdict: str
    strength_chips: list[str] = field(default_factory=list)
    gap_chips: list[str] = field(default_factory=list)
    adjacent_roles: list[str] = field(default_factory=list)
    pivot_plan: list[PdfPivotMilestone] = field(default_factory=list)
    tailored_tips: list[dict[str, str]] = field(default_factory=list)
    positioning_statement: str | None = None


@dataclass
class PdfRecruiterGlanceView:
    overall: str
    label: str
    headline: str
    score_takeaway: str


@dataclass
class PdfRewriteView:
    verdict: str
    glance: PdfRecruiterGlanceView | None = None
    rewrites: list[ReportPdfRewriteEntry] = field(default_factory=list)
    ats_export_note: str = (
        "Full ATS-friendly resume draft is available in your Revue Rewrite tab — "
        "this PDF includes only the changed bullets."
    )


@dataclass
class PdfInterviewView:
    verdict: str
    source_label: str
    role_title: str
    jd_excerpt: str
    questions: list[str] = field(default_factory=list)
    extra_question_count: int = 0
    talking_points: list[str] = field(default_factory=list)


@dataclass
class PdfReportView:
    """Condensed, de-duplicated content used only for PDF rendering."""

    job_id: str
    status_label: str
    report_tier: str
    report_summary: dict[str, str]
    overview: PdfOverviewView
    target_role: PdfTargetRoleView | None = None
    rewrite: PdfRewriteView | None = None
    interview: PdfInterviewView | None = None
    access: Any = None
    unlock_hints: dict[str, Any] = field(default_factory=dict)
    target_role_locked: dict[str, str] | None = None
    rewrite_locked: dict[str, str] | None = None
    interview_locked: dict[str, str] | None = None


def _cap_sentences(text: str, max_sentences: int = 3) -> str:
    cleaned = " ".join(text.split())
    if not cleaned:
        return ""
    parts = re.split(r"(?<=[.!?])\s+", cleaned)
    return " ".join(part for part in parts[:max_sentences] if part).strip()


def _word_set(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def _overlap_ratio(left: str, right: str) -> float:
    left_words = _word_set(left)
    right_words = _word_set(right)
    if not left_words or not right_words:
        return 0.0
    return len(left_words & right_words) / min(len(left_words), len(right_words))


def _section_by_title(sections: list[ReportPdfSection], *titles: str) -> ReportPdfSection | None:
    lowered = {title.lower() for title in titles}
    for section in sections:
        if section.title.lower() in lowered:
            return section
    return None


def _first_item(items: list[str] | None) -> str:
    if not items:
        return ""
    for item in items:
        if isinstance(item, str) and item.strip():
            return item.strip()
    return ""


def _dedupe_strings(values: list[str], limit: int | None = None) -> list[str]:
    seen: set[str] = set()
    cleaned: list[str] = []
    for value in values:
        if not isinstance(value, str):
            continue
        text = value.strip()
        key = text.lower()
        if not text or key in seen:
            continue
        seen.add(key)
        cleaned.append(text)
        if limit is not None and len(cleaned) >= limit:
            break
    return cleaned


def _extract_top_strength(doc: ReportPdfDocument) -> str:
    snapshot = doc.target_role_snapshot if isinstance(doc.target_role_snapshot, dict) else {}
    strengths = snapshot.get("top_strengths") if isinstance(snapshot.get("top_strengths"), list) else []
    picked = _first_item([str(item) for item in strengths if isinstance(item, str)])
    if picked:
        return picked

    section = _section_by_title(doc.core_sections, "Where Your Resume Is Strongest")
    if section and section.items:
        return _first_item(section.items)
    if section and section.body:
        return _cap_sentences(section.body, 1)

    return _first_item(doc.matched_keywords)


def _extract_top_gap(doc: ReportPdfDocument) -> str:
    snapshot = doc.target_role_snapshot if isinstance(doc.target_role_snapshot, dict) else {}
    gaps = snapshot.get("top_gaps") if isinstance(snapshot.get("top_gaps"), list) else []
    picked = _first_item([str(item) for item in gaps if isinstance(item, str)])
    if picked:
        return picked

    section = _section_by_title(doc.core_sections, "What's Missing or Under-Emphasized")
    if section and section.items:
        return _first_item(section.items)
    if section and section.body:
        return _cap_sentences(section.body, 1)

    return _first_item(doc.missing_keywords)


def _extract_next_step(doc: ReportPdfDocument) -> str:
    others = doc.grouped_recommendations.get("others") if isinstance(doc.grouped_recommendations, dict) else []
    if isinstance(others, list):
        picked = _first_item([str(item) for item in others if isinstance(item, str)])
        if picked:
            return picked

    if doc.recommendation_section and doc.recommendation_section.items:
        return _first_item(doc.recommendation_section.items)
    if doc.recommendation_section and doc.recommendation_section.body:
        return _cap_sentences(doc.recommendation_section.body, 1)

    role = doc.role_guidance
    if role and role.pivot_tips:
        return _first_item(role.pivot_tips)
    if role and role.pivot_summary:
        return _cap_sentences(role.pivot_summary, 1)

    return "Prioritize the top missing requirement with one quantified bullet."


def _extract_bio(doc: ReportPdfDocument) -> str:
    assessment = _section_by_title(doc.core_sections, "Overall Assessment")
    if assessment and assessment.body:
        return _cap_sentences(assessment.body, 3)

    role = doc.role_guidance
    if role and role.current_resume_read:
        return _cap_sentences(role.current_resume_read, 3)

    if assessment and assessment.items:
        return _cap_sentences(_first_item(assessment.items), 3)

    return ""


def _fit_reason_sentence(doc: ReportPdfDocument) -> str:
    guidance = ""
    if isinstance(doc.active_fit_band, dict):
        guidance = str(doc.active_fit_band.get("guidance", "") or "")
    if not guidance:
        guidance = doc.legend_guidance
    if not guidance and doc.fit_guide_body:
        guidance = doc.fit_guide_body
    return _cap_sentences(guidance, 1) or "Solid enough to apply now with targeted improvements."


def _build_overview(doc: ReportPdfDocument) -> PdfOverviewView:
    summary = doc.report_summary
    role_name = doc.role_guidance.primary_role if doc.role_guidance and doc.role_guidance.primary_role else "this role"
    fit_label = summary.fit_label.title() if summary.fit_label else "Unknown"
    combined = summary.combined_fit_score or "n/a"
    reason = _fit_reason_sentence(doc)

    headline = f"{fit_label} fit ({combined}) for {role_name}. {reason}"

    why_parts = []
    if doc.fit_guide_body:
        why_parts.append(_cap_sentences(doc.fit_guide_body, 2))
    band_guidance = ""
    if isinstance(doc.active_fit_band, dict):
        band_guidance = str(doc.active_fit_band.get("guidance", "") or "")
    if band_guidance:
        why_parts.append(_cap_sentences(band_guidance, 1))
    why_explanation = _cap_sentences(" ".join(part for part in why_parts if part), 3)

    top_strength = _extract_top_strength(doc)
    top_gap = _extract_top_gap(doc)
    next_step = _extract_next_step(doc)

    bullets = _dedupe_strings(
        [
            f"Top strength: {top_strength}" if top_strength else "",
            f"Top gap: {top_gap}" if top_gap else "",
            f"Next step: {next_step}" if next_step else "",
        ],
        limit=3,
    )

    tools_section = _section_by_title(doc.core_sections, "Most Common Tools and Requirements")
    strengths_section = _section_by_title(doc.core_sections, "Where Your Resume Is Strongest")
    gaps_section = _section_by_title(doc.core_sections, "What's Missing or Under-Emphasized")

    return PdfOverviewView(
        headline_verdict=headline,
        why_explanation=why_explanation,
        bio=_extract_bio(doc),
        highlight_bullets=bullets,
        tool_chips=_dedupe_strings(tools_section.items if tools_section else doc.matched_keywords, limit=10),
        strength_chips=_dedupe_strings(strengths_section.items if strengths_section else [top_strength], limit=8),
        gap_chips=_dedupe_strings(gaps_section.items if gaps_section else [top_gap], limit=8),
    )


def _build_target_role(doc: ReportPdfDocument, overview: PdfOverviewView) -> PdfTargetRoleView | None:
    access = doc.access.target_role_tab
    if access in {"teaser", "none"} or not doc.role_guidance:
        return None

    role = doc.role_guidance
    role_family = role.primary_role or "your target role family"
    top_strength = _first_item(overview.strength_chips) or _extract_top_strength(doc)
    top_gap = _first_item(overview.gap_chips) or _extract_top_gap(doc)

    verdict = (
        f"For {role_family}, your strongest angle is {top_strength or 'your existing core skills'}. "
        f"Your biggest gap to close is {top_gap or 'the top missing requirement from your Overview'}."
    )

    snapshot = doc.target_role_snapshot if isinstance(doc.target_role_snapshot, dict) else {}
    snapshot_strengths = snapshot.get("top_strengths") if isinstance(snapshot.get("top_strengths"), list) else []
    snapshot_gaps = snapshot.get("top_gaps") if isinstance(snapshot.get("top_gaps"), list) else []

    view = PdfTargetRoleView(
        verdict=verdict,
        strength_chips=_dedupe_strings([str(item) for item in snapshot_strengths if isinstance(item, str)] or overview.strength_chips, limit=6),
        gap_chips=_dedupe_strings([str(item) for item in snapshot_gaps if isinstance(item, str)] or overview.gap_chips, limit=6),
        adjacent_roles=_dedupe_strings(role.better_fit_roles, limit=6),
    )

    if access != "full":
        if role.pivot_tips:
            view.pivot_plan = [
                PdfPivotMilestone(
                    phase="Quick pivot tips",
                    timeframe="Now",
                    focus="As shown in your Overview — focus on the top gap first.",
                    actions=role.pivot_tips[:2],
                )
            ]
        return view

    premium = doc.premium_target_role if isinstance(doc.premium_target_role, dict) else {}
    positioning = premium.get("positioning_statement")
    if isinstance(positioning, str) and positioning.strip():
        overlap = max(_overlap_ratio(positioning, overview.bio), _overlap_ratio(positioning, overview.headline_verdict))
        if overlap < 0.45:
            view.positioning_statement = _cap_sentences(positioning.strip(), 3)

    pivot_plan = premium.get("pivot_plan")
    if isinstance(pivot_plan, list):
        milestones: list[PdfPivotMilestone] = []
        for milestone in pivot_plan[:4]:
            if not isinstance(milestone, dict):
                continue
            actions = milestone.get("actions") if isinstance(milestone.get("actions"), list) else []
            milestones.append(
                PdfPivotMilestone(
                    phase=str(milestone.get("phase", "")),
                    timeframe=str(milestone.get("timeframe", "")),
                    focus=_cap_sentences(str(milestone.get("focus", "")), 2),
                    actions=[str(action) for action in actions if isinstance(action, str)][:2],
                )
            )
        view.pivot_plan = milestones

    tips = premium.get("tailored_tips")
    if isinstance(tips, list):
        view.tailored_tips = [
            {
                "area": str(tip.get("area", "")),
                "tip": _cap_sentences(str(tip.get("tip", "")), 2),
                "evidence_prompt": _cap_sentences(str(tip.get("evidence_prompt", "")), 2),
            }
            for tip in tips[:4]
            if isinstance(tip, dict)
        ]

    return view


def _score_takeaway(label: str, combined: str) -> str:
    normalized = label.lower()
    if "strong" in normalized or "excellent" in normalized:
        return f"{combined} — strong signal, polish impact stories"
    if "moderate" in normalized or "emerging" in normalized:
        return f"{combined} — credible to apply, close key gaps"
    return f"{combined} — needs stronger requirement alignment"


def _build_rewrite(doc: ReportPdfDocument, overview: PdfOverviewView) -> PdfRewriteView | None:
    access = doc.access.rewrite_tab
    if access in {"teaser", "none"}:
        return None

    rewrites = doc.rewrite_recommendations[:1] if access == "one_tip" else doc.rewrite_recommendations
    if not rewrites:
        return None

    summary = doc.report_summary
    verdict = (
        f"As shown in your Overview ({summary.combined_fit_score} {summary.fit_label.title()} fit), "
        f"these rewrites target your biggest gap first."
    )

    view = PdfRewriteView(verdict=verdict, rewrites=rewrites)
    if access != "full":
        return view

    premium = doc.premium_rewrite if isinstance(doc.premium_rewrite, dict) else {}
    glance = premium.get("glance") if isinstance(premium.get("glance"), dict) else {}
    if glance:
        view.glance = PdfRecruiterGlanceView(
            overall=str(glance.get("overall", "")),
            label=str(glance.get("label", "")),
            headline=_cap_sentences(str(glance.get("headline", "")), 2),
            score_takeaway=_score_takeaway(summary.fit_label, summary.combined_fit_score),
        )
    return view


def _build_interview(doc: ReportPdfDocument, overview: PdfOverviewView) -> PdfInterviewView | None:
    access = doc.access.interview_tab
    if access in {"teaser", "none"} or not doc.interview_prep:
        return None

    prep = doc.interview_prep
    chosen = prep.chosen_jd if isinstance(prep.chosen_jd, dict) else {}
    paths = prep.paths if isinstance(prep.paths, dict) else {}
    personalized = prep.personalized if isinstance(prep.personalized, dict) else {}

    summary = doc.report_summary
    role_title = str(chosen.get("role_title") or chosen.get("posting_label") or "Primary posting")
    source_label = (
        "Based on your chosen JD from the postings page"
        if chosen.get("explicitly_chosen")
        else "Based on your primary posting for this report"
    )
    preview = str(chosen.get("preview") or "")
    jd_excerpt = preview[:420].rstrip()
    if len(preview) > 420:
        jd_excerpt += "…"

    verdict = (
        f"{summary.fit_label.title()} fit ({summary.combined_fit_score}) — rehearse these priority questions for {role_title}."
    )

    primary = paths.get("primary_questions") if isinstance(paths.get("primary_questions"), list) else []
    secondary = paths.get("secondary_questions") if isinstance(paths.get("secondary_questions"), list) else []
    gap_questions = personalized.get("gap_questions") if isinstance(personalized.get("gap_questions"), list) else []
    jd_questions = personalized.get("jd_specific_questions") if isinstance(personalized.get("jd_specific_questions"), list) else []

    pool: list[str] = []
    for bucket in (primary, gap_questions, jd_questions, secondary):
        for item in bucket:
            if isinstance(item, str) and item.strip():
                pool.append(item.strip())

    deduped_pool = _dedupe_strings(pool)
    max_visible = 4 if access != "full" else 5
    visible = deduped_pool[:max_visible]
    extra = max(0, len(deduped_pool) - len(visible))

    top_strength = _first_item(overview.strength_chips) or _extract_top_strength(doc)
    top_gap = _first_item(overview.gap_chips) or _extract_top_gap(doc)
    talking_points = _dedupe_strings(
        [
            f"Lead with {top_strength} and tie it to a quantified result." if top_strength else "",
            f"Address {top_gap} with a concrete example or learning plan." if top_gap else "",
            _cap_sentences(_first_item(personalized.get("talking_points") if isinstance(personalized.get("talking_points"), list) else []), 1),
        ],
        limit=3,
    )

    return PdfInterviewView(
        verdict=verdict,
        source_label=source_label,
        role_title=role_title,
        jd_excerpt=jd_excerpt,
        questions=visible,
        extra_question_count=extra,
        talking_points=talking_points if access == "full" else talking_points[:2],
    )


def _format_pipeline_status(status: str, stage: str) -> str:
    return f"{(status or 'unknown').replace('_', ' ').title()} · {(stage or 'unknown').replace('_', ' ').title()}"


def transform_report_for_pdf(doc: ReportPdfDocument) -> PdfReportView:
    """Build a de-duplicated PDF-only view from the validated report payload."""
    overview = _build_overview(doc)
    target_role = _build_target_role(doc, overview)
    rewrite = _build_rewrite(doc, overview)
    interview = _build_interview(doc, overview)

    target_role_locked = None
    if doc.access.target_role_tab in {"teaser", "none"}:
        target_role_locked = {
            "title": "Target role deep-dive",
            "description": "Unlock a 4-week pivot plan, tailored tips, and premium positioning guidance beyond the Overview conclusion.",
        }

    rewrite_locked = None
    if doc.access.rewrite_tab in {"teaser", "none"}:
        rewrite_locked = {
            "title": "Quick-win rewrite tip",
            "description": "Unlock actionable rewrites grounded in your resume text and top missing keywords.",
        }

    interview_locked = None
    if doc.access.interview_tab in {"teaser", "none"}:
        interview_locked = {
            "title": "Full interview prep",
            "description": "Unlock JD-personalized questions and resume-backed talking points.",
        }

    return PdfReportView(
        job_id=doc.job_id,
        status_label=_format_pipeline_status(doc.status, doc.stage),
        report_tier=doc.access.report_tier,
        report_summary={
            "match_score": doc.report_summary.match_score,
            "embedding_similarity": doc.report_summary.embedding_similarity,
            "combined_fit_score": doc.report_summary.combined_fit_score,
            "fit_label": doc.report_summary.fit_label,
        },
        overview=overview,
        target_role=target_role,
        rewrite=rewrite,
        interview=interview,
        access=doc.access,
        unlock_hints=doc.unlock_hints,
        target_role_locked=target_role_locked,
        rewrite_locked=rewrite_locked,
        interview_locked=interview_locked,
    )
