"""Transform full report payloads into a de-duplicated PDF-only view model."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from api.schemas.report_pdf import ReportPdfDocument, ReportPdfRewriteEntry, ReportPdfSection


@dataclass
class PdfFitBand:
    label: str
    min_match_score: str
    min_embedding_similarity: str
    guidance: str
    is_active: bool = False


@dataclass
class PdfFitScoringView:
    guide_title: str
    guide_body: str
    legend_summary: str
    match_band_label: str
    match_band_score: str
    embedding_band_label: str
    embedding_band_score: str
    active_band_label: str
    active_band_guidance: str
    legend_guidance: str
    fit_bands: list[PdfFitBand] = field(default_factory=list)


@dataclass
class PdfOverviewView:
    headline_verdict: str
    why_explanation: str
    bio: str
    highlight_bullets: list[str] = field(default_factory=list)
    tool_chips: list[str] = field(default_factory=list)
    strength_chips: list[str] = field(default_factory=list)
    gap_chips: list[str] = field(default_factory=list)
    recommendation_items: list[str] = field(default_factory=list)


@dataclass
class PdfPostingSimilarity:
    label: str
    score: str


@dataclass
class PdfPivotAction:
    text: str
    sub_points: list[str] = field(default_factory=list)


@dataclass
class PdfPivotMilestone:
    phase: str
    timeframe: str
    focus: str
    actions: list[PdfPivotAction] = field(default_factory=list)


@dataclass
class PdfTargetRoleView:
    verdict: str
    primary_role: str | None = None
    snapshot_summary: str | None = None
    target_posting_label: str | None = None
    target_posting_fit_score: str | None = None
    posting_similarities: list[PdfPostingSimilarity] = field(default_factory=list)
    strength_chips: list[str] = field(default_factory=list)
    gap_chips: list[str] = field(default_factory=list)
    adjacent_roles: list[str] = field(default_factory=list)
    pivot_plan: list[PdfPivotMilestone] = field(default_factory=list)
    tailored_tips: list[dict[str, str]] = field(default_factory=list)
    positioning_statement: str | None = None


@dataclass
class PdfGlanceSignal:
    label: str
    score: str
    note: str


@dataclass
class PdfRecruiterGlanceView:
    overall: str
    label: str
    headline: str
    signals: list[PdfGlanceSignal] = field(default_factory=list)


@dataclass
class PdfDeepDiveSection:
    title: str
    assessment: str
    fix: str


@dataclass
class PdfRecruiterDeepDive:
    intro: str
    score_sections: list[PdfDeepDiveSection] = field(default_factory=list)
    resume_sections: list[PdfDeepDiveSection] = field(default_factory=list)
    sections: list[PdfDeepDiveSection] = field(default_factory=list)


@dataclass
class PdfRewriteView:
    verdict: str
    glance: PdfRecruiterGlanceView | None = None
    deep_dive: PdfRecruiterDeepDive | None = None
    rewrites: list[ReportPdfRewriteEntry] = field(default_factory=list)
    ats_resume_text: str = ""
    formatting_notes: list[str] = field(default_factory=list)
    keywords_added: list[str] = field(default_factory=list)


@dataclass
class PdfInterviewPath:
    label: str
    questions: list[str]


@dataclass
class PdfToolPrepItem:
    tool: str
    status_label: str
    practice_ideas: list[str] = field(default_factory=list)


@dataclass
class PdfInterviewQuestionsToAsk:
    jd_specific: list[str] = field(default_factory=list)
    general: list[str] = field(default_factory=list)


@dataclass
class PdfInterviewView:
    verdict: str
    source_label: str
    role_title: str
    jd_preview: str
    paths: list[PdfInterviewPath] = field(default_factory=list)
    tool_prep: list[PdfToolPrepItem] = field(default_factory=list)
    questions_to_ask: PdfInterviewQuestionsToAsk = field(default_factory=PdfInterviewQuestionsToAsk)
    strengths: list[str] = field(default_factory=list)
    gap_questions: list[str] = field(default_factory=list)
    jd_specific_questions: list[str] = field(default_factory=list)
    talking_points: list[str] = field(default_factory=list)


@dataclass
class PdfSourceDocuments:
    resume_text: str
    postings: list[str]
    target_posting_index: int | None = None


@dataclass
class PdfReportView:
    """De-duplicated PDF view: unique content preserved, repeated bio/score prose omitted."""

    job_id: str
    status_label: str
    report_tier: str
    report_summary: dict[str, str]
    overview: PdfOverviewView
    fit_scoring: PdfFitScoringView | None = None
    target_role: PdfTargetRoleView | None = None
    rewrite: PdfRewriteView | None = None
    interview: PdfInterviewView | None = None
    source_documents: PdfSourceDocuments | None = None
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
    """Full bio appears once in Overview only."""
    assessment = _section_by_title(doc.core_sections, "Overall Assessment")
    if assessment and assessment.body:
        return assessment.body.strip()

    role = doc.role_guidance
    if role and role.current_resume_read:
        return role.current_resume_read.strip()

    if assessment and assessment.items:
        return _first_item(assessment.items)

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


def _collect_recommendations(doc: ReportPdfDocument) -> list[str]:
    items: list[str] = []
    if doc.recommendation_section and doc.recommendation_section.items:
        items.extend(str(item) for item in doc.recommendation_section.items if isinstance(item, str))
    others = doc.grouped_recommendations.get("others") if isinstance(doc.grouped_recommendations, dict) else []
    if isinstance(others, list):
        items.extend(str(item) for item in others if isinstance(item, str))
    return _dedupe_strings(items)


def _build_fit_scoring(doc: ReportPdfDocument) -> PdfFitScoringView:
    summary = doc.report_summary
    fit_scores = doc.fit_scores if isinstance(doc.fit_scores, dict) else {}
    match_raw = fit_scores.get("match_score")
    embed_raw = fit_scores.get("embedding_similarity")
    match_pct = f"{round(float(match_raw) * 100)}%" if isinstance(match_raw, (int, float)) else summary.match_score
    embed_pct = f"{round(float(embed_raw) * 100)}%" if isinstance(embed_raw, (int, float)) else summary.embedding_similarity

    match_band = doc.match_band if isinstance(doc.match_band, dict) else {}
    embed_band = doc.embedding_band if isinstance(doc.embedding_band, dict) else {}
    active_band = doc.active_fit_band if isinstance(doc.active_fit_band, dict) else {}

    bands: list[PdfFitBand] = []
    active_label = (summary.fit_label or "").upper()
    for band in doc.fit_bands:
        if not isinstance(band, dict):
            continue
        label = str(band.get("label", ""))
        min_match = band.get("min_match_score")
        min_embed = band.get("min_embedding_similarity")
        bands.append(
            PdfFitBand(
                label=label,
                min_match_score=f"{round(float(min_match) * 100)}%+" if isinstance(min_match, (int, float)) else str(min_match or ""),
                min_embedding_similarity=f"{round(float(min_embed) * 100)}%+" if isinstance(min_embed, (int, float)) else str(min_embed or ""),
                guidance=str(band.get("guidance", "")),
                is_active=label.upper() == active_label,
            )
        )

    return PdfFitScoringView(
        guide_title=doc.fit_guide_title or "How to read these scores",
        guide_body=doc.fit_guide_body.strip(),
        legend_summary=(
            f"Fit Level is the band below when both metrics meet the thresholds. "
            f"Your combined average is {summary.combined_fit_score or 'n/a'}."
        ),
        match_band_label=str(match_band.get("label", "")),
        match_band_score=match_pct,
        embedding_band_label=str(embed_band.get("label", "")),
        embedding_band_score=embed_pct,
        active_band_label=str(active_band.get("label", summary.fit_label.title() if summary.fit_label else "")),
        active_band_guidance=str(active_band.get("guidance", "")),
        legend_guidance=doc.legend_guidance.strip(),
        fit_bands=bands,
    )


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
    if band_guidance and band_guidance not in " ".join(why_parts):
        why_parts.append(_cap_sentences(band_guidance, 2))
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
        tool_chips=_dedupe_strings(tools_section.items if tools_section else doc.matched_keywords),
        strength_chips=_dedupe_strings(strengths_section.items if strengths_section else [top_strength]),
        gap_chips=_dedupe_strings(gaps_section.items if gaps_section else [top_gap]),
        recommendation_items=_collect_recommendations(doc),
    )


def _posting_similarities(snapshot: dict[str, Any]) -> list[PdfPostingSimilarity]:
    raw = snapshot.get("posting_similarities")
    if not isinstance(raw, list):
        return []
    results: list[PdfPostingSimilarity] = []
    for index, score in enumerate(raw):
        if isinstance(score, (int, float)):
            results.append(PdfPostingSimilarity(label=f"Posting {index + 1}", score=f"{round(score * 100)}%"))
        elif isinstance(score, str) and score.strip():
            results.append(PdfPostingSimilarity(label=f"Posting {index + 1}", score=score.strip()))
    return results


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

    target_score = snapshot.get("target_posting_fit_score")
    target_score_label = None
    if isinstance(target_score, (int, float)):
        target_score_label = f"{round(target_score * 100)}%"

    view = PdfTargetRoleView(
        verdict=verdict,
        primary_role=role.primary_role,
        snapshot_summary=str(snapshot.get("snapshot_summary") or "").strip() or None,
        target_posting_label=str(snapshot.get("target_posting_label") or "") or None,
        target_posting_fit_score=target_score_label,
        posting_similarities=_posting_similarities(snapshot),
        strength_chips=_dedupe_strings([str(item) for item in snapshot_strengths if isinstance(item, str)] or overview.strength_chips),
        gap_chips=_dedupe_strings([str(item) for item in snapshot_gaps if isinstance(item, str)] or overview.gap_chips),
        adjacent_roles=_dedupe_strings(role.better_fit_roles),
    )

    if access != "full":
        if role.pivot_tips:
            view.pivot_plan = [
                PdfPivotMilestone(
                    phase="Quick pivot tips",
                    timeframe="Now",
                    focus="Focus on the top gap identified in your Overview.",
                    actions=[PdfPivotAction(text=tip) for tip in role.pivot_tips if isinstance(tip, str) and tip.strip()],
                )
            ]
        return view

    premium = doc.premium_target_role if isinstance(doc.premium_target_role, dict) else {}
    positioning = premium.get("positioning_statement")
    if isinstance(positioning, str) and positioning.strip():
        overlap = max(_overlap_ratio(positioning, overview.bio), _overlap_ratio(positioning, overview.headline_verdict))
        if overlap < 0.45:
            view.positioning_statement = positioning.strip()

    pivot_plan = premium.get("pivot_plan")
    if isinstance(pivot_plan, list):
        milestones: list[PdfPivotMilestone] = []
        for milestone in pivot_plan:
            if not isinstance(milestone, dict):
                continue
            actions = milestone.get("actions") if isinstance(milestone.get("actions"), list) else []
            milestones.append(
                PdfPivotMilestone(
                    phase=str(milestone.get("phase", "")),
                    timeframe=str(milestone.get("timeframe", "")),
                    focus=str(milestone.get("focus", "")).strip(),
                    actions=_normalize_pivot_actions(actions),
                )
            )
        view.pivot_plan = milestones

    tips = premium.get("tailored_tips")
    if isinstance(tips, list):
        view.tailored_tips = [
            {
                "area": str(tip.get("area", "")),
                "tip": str(tip.get("tip", "")).strip(),
                "evidence_prompt": str(tip.get("evidence_prompt", "")).strip(),
            }
            for tip in tips
            if isinstance(tip, dict)
        ]

    return view


def _normalize_pivot_actions(actions: list[Any]) -> list[PdfPivotAction]:
    normalized: list[PdfPivotAction] = []
    for action in actions:
        if isinstance(action, str) and action.strip():
            normalized.append(PdfPivotAction(text=action.strip()))
            continue
        if not isinstance(action, dict):
            continue
        text = action.get("text")
        if not isinstance(text, str) or not text.strip():
            continue
        sub_points = [
            str(point).strip()
            for point in (action.get("sub_points") if isinstance(action.get("sub_points"), list) else [])
            if isinstance(point, str) and point.strip()
        ]
        normalized.append(PdfPivotAction(text=text.strip(), sub_points=sub_points))
    return normalized


def _format_score_for_pdf(score: Any) -> str:
    if isinstance(score, (int, float)):
        rounded = round(float(score))
        if 0 <= rounded <= 100:
            return f"{rounded}%"
        return str(rounded)
    text = str(score or "").strip()
    if not text:
        return ""
    if text.isdigit():
        value = int(text)
        if 0 <= value <= 100:
            return f"{value}%"
    if text.endswith("%") or "/" in text:
        return text
    return text


def _parse_glance(raw: dict[str, Any]) -> PdfRecruiterGlanceView:
    signals: list[PdfGlanceSignal] = []
    raw_signals = raw.get("signals")
    if isinstance(raw_signals, list):
        for signal in raw_signals:
            if not isinstance(signal, dict):
                continue
            signals.append(
                PdfGlanceSignal(
                    label=str(signal.get("label", "")),
                    score=_format_score_for_pdf(signal.get("score")),
                    note=str(signal.get("note", "")),
                )
            )
    return PdfRecruiterGlanceView(
        overall=_format_score_for_pdf(raw.get("overall")),
        label=str(raw.get("label", "")),
        headline=str(raw.get("headline", "")),
        signals=signals,
    )


def _parse_deep_dive(raw: dict[str, Any] | None) -> PdfRecruiterDeepDive | None:
    if not isinstance(raw, dict):
        return None

    score_sections: list[PdfDeepDiveSection] = []
    resume_sections: list[PdfDeepDiveSection] = []
    legacy_sections: list[PdfDeepDiveSection] = []

    score_raw = raw.get("scoreSections") or raw.get("score_sections")
    if isinstance(score_raw, list):
        for section in score_raw:
            if not isinstance(section, dict):
                continue
            label = str(section.get("label", "")).strip()
            score_label = _format_score_for_pdf(section.get("score"))
            what_drives_it = str(section.get("whatDrivesIt") or section.get("what_drives_it") or "").strip()
            focus_next = str(section.get("focusNext") or section.get("focus_next") or "").strip()
            score_sections.append(
                PdfDeepDiveSection(
                    title=f"{label} · {score_label}".strip(" ·"),
                    assessment=what_drives_it,
                    fix=focus_next,
                )
            )

    resume_raw = raw.get("resumeSections") or raw.get("resume_sections")
    if isinstance(resume_raw, list):
        for section in resume_raw:
            if not isinstance(section, dict):
                continue
            title = str(section.get("title", "")).strip()
            present = section.get("present")
            if present is False:
                title = f"{title} · Not detected"
            read = str(section.get("read") or section.get("assessment") or "").strip()
            suggestion = str(section.get("suggestion") or section.get("fix") or "").strip()
            resume_sections.append(
                PdfDeepDiveSection(
                    title=title,
                    assessment=read,
                    fix=suggestion,
                )
            )

    raw_sections = raw.get("sections")
    if isinstance(raw_sections, list):
        for section in raw_sections:
            if not isinstance(section, dict):
                continue
            legacy_sections.append(
                PdfDeepDiveSection(
                    title=str(section.get("title", "")),
                    assessment=str(section.get("assessment", "")),
                    fix=str(section.get("fix", "")),
                )
            )

    intro = str(raw.get("intro") or raw.get("summary", "")).strip()
    if not intro and not score_sections and not resume_sections and not legacy_sections:
        return None

    return PdfRecruiterDeepDive(
        intro=intro,
        score_sections=score_sections,
        resume_sections=resume_sections,
        sections=legacy_sections if not score_sections and not resume_sections else [],
    )


def _parse_rewrite_recommendation(text: str) -> ReportPdfRewriteEntry | None:
    match = re.match(
        r'^Rewrite\s+"([\s\S]+?)"\s*->\s*"([\s\S]+?)"\s*\|\s*Why:\s*([\s\S]+)$',
        text.strip(),
        flags=re.IGNORECASE,
    )
    if not match:
        return None
    before, after, why = match.groups()
    return ReportPdfRewriteEntry(before=before.strip(), after=after.strip(), why=why.strip())


def _normalize_rewrite_entry(raw: Any) -> ReportPdfRewriteEntry | None:
    if isinstance(raw, ReportPdfRewriteEntry):
        return raw
    if isinstance(raw, dict):
        before = str(raw.get("before", "")).strip()
        after = str(raw.get("after", "")).strip()
        why = str(raw.get("why", "")).strip()
        if before and after:
            return ReportPdfRewriteEntry(before=before, after=after, why=why)
        return None
    if isinstance(raw, str):
        return _parse_rewrite_recommendation(raw)
    return None


def _fallback_rewrite_entries(
    resume_text: str,
    missing_keywords: list[str],
) -> list[ReportPdfRewriteEntry]:
    cleaned = resume_text.strip()
    if not cleaned:
        return []

    candidates = [
        line.strip()
        for line in cleaned.split("\n")
        if 32 <= len(line.strip()) <= 220
        and not re.search(r"@|http|www\.|linkedin|github\.com", line, flags=re.IGNORECASE)
    ][:10]

    if not candidates:
        return []

    gaps = [keyword.strip() for keyword in missing_keywords if isinstance(keyword, str) and keyword.strip()][:3]
    entries: list[ReportPdfRewriteEntry] = []

    for before in candidates:
        if len(entries) >= 3:
            break
        gap = gaps[len(entries)] if len(entries) < len(gaps) else "the target role requirements"
        normalized_before = re.sub(r"[.;,:\s]+$", "", before)
        after = (
            f"{normalized_before}; used {gap} to deliver measurable business impact "
            "and clear ownership outcomes."
        )
        entries.append(
            ReportPdfRewriteEntry(
                before=before,
                after=after,
                why=f"Adds role-relevant evidence around {gap} with clearer impact language.",
            )
        )

    return entries


def _collect_rewrite_entries(doc: ReportPdfDocument, access: str) -> list[ReportPdfRewriteEntry]:
    entries: list[ReportPdfRewriteEntry] = []
    seen: set[tuple[str, str]] = set()

    def add(raw: Any) -> None:
        entry = _normalize_rewrite_entry(raw)
        if not entry:
            return
        key = (entry.before.lower(), entry.after.lower())
        if key in seen:
            return
        seen.add(key)
        entries.append(entry)

    for raw in doc.rewrite_recommendations:
        add(raw)

    grouped = doc.grouped_recommendations.get("rewrites") if isinstance(doc.grouped_recommendations, dict) else []
    if isinstance(grouped, list):
        for raw in grouped:
            add(raw)

    if doc.recommendation_section and doc.recommendation_section.items:
        for item in doc.recommendation_section.items:
            add(str(item))

    premium = doc.premium_rewrite if isinstance(doc.premium_rewrite, dict) else {}
    workspace_rewrites = premium.get("rewrites")
    if isinstance(workspace_rewrites, list):
        for raw in workspace_rewrites:
            add(raw)

    if not entries:
        entries = _fallback_rewrite_entries(doc.resume_text, doc.missing_keywords)

    if access == "one_tip":
        return entries[:1]
    return entries


def _build_rewrite(doc: ReportPdfDocument, overview: PdfOverviewView) -> PdfRewriteView | None:
    access = doc.access.rewrite_tab
    if access in {"teaser", "none"}:
        return None

    rewrites = _collect_rewrite_entries(doc, access)

    premium = doc.premium_rewrite if isinstance(doc.premium_rewrite, dict) else {}
    has_premium_content = bool(
        premium.get("glance") or premium.get("ats_resume_text") or premium.get("deep_dive")
    )

    if not rewrites and not has_premium_content:
        return None

    summary = doc.report_summary
    top_gap = _first_item(overview.gap_chips) or _extract_top_gap(doc)
    if rewrites:
        verdict = (
            f"These rewrites target your biggest gap ({top_gap or 'see Overview'}) "
            f"while preserving your {summary.combined_fit_score} {summary.fit_label.title()} fit signal."
        )
    else:
        verdict = (
            f"Recruiter diagnostics and ATS draft for your {summary.combined_fit_score} "
            f"{summary.fit_label.title()} fit signal."
        )

    view = PdfRewriteView(verdict=verdict, rewrites=rewrites)
    if access != "full":
        return view

    glance_raw = premium.get("glance")
    if isinstance(glance_raw, dict):
        view.glance = _parse_glance(glance_raw)

    view.deep_dive = _parse_deep_dive(premium.get("deep_dive") if isinstance(premium.get("deep_dive"), dict) else None)

    ats_text = premium.get("ats_resume_text")
    if isinstance(ats_text, str):
        view.ats_resume_text = ats_text.strip()

    notes = premium.get("formatting_notes")
    if isinstance(notes, list):
        view.formatting_notes = [str(note) for note in notes if isinstance(note, str) and note.strip()]

    keywords = premium.get("keywords_added")
    if isinstance(keywords, list):
        view.keywords_added = [str(keyword) for keyword in keywords if isinstance(keyword, str) and keyword.strip()]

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
    jd_preview = str(chosen.get("preview") or "").strip()

    verdict = (
        f"{summary.fit_label.title()} fit ({summary.combined_fit_score}) — "
        f"rehearse these interview paths for {role_title}."
    )

    interview_paths: list[PdfInterviewPath] = []
    primary_label = str(paths.get("primary_label") or "Technical path")
    secondary_label = str(paths.get("secondary_label") or "Behavioral path")
    primary_questions = paths.get("primary_questions") if isinstance(paths.get("primary_questions"), list) else []
    secondary_questions = paths.get("secondary_questions") if isinstance(paths.get("secondary_questions"), list) else []

    if primary_questions:
        limit = 2 if access != "full" else None
        questions = [str(q) for q in primary_questions if isinstance(q, str) and q.strip()]
        interview_paths.append(PdfInterviewPath(label=primary_label, questions=questions[:limit] if limit else questions))
    if secondary_questions:
        limit = 2 if access != "full" else None
        questions = [str(q) for q in secondary_questions if isinstance(q, str) and q.strip()]
        interview_paths.append(PdfInterviewPath(label=secondary_label, questions=questions[:limit] if limit else questions))

    strengths = personalized.get("strengths") if isinstance(personalized.get("strengths"), list) else []
    gap_questions = personalized.get("gap_questions") if isinstance(personalized.get("gap_questions"), list) else []
    jd_questions = personalized.get("jd_specific_questions") if isinstance(personalized.get("jd_specific_questions"), list) else []
    talking_points = personalized.get("talking_points") if isinstance(personalized.get("talking_points"), list) else []

    def _clean(items: list[Any], limit: int | None = None) -> list[str]:
        cleaned = _dedupe_strings([str(item) for item in items if isinstance(item, str)])
        return cleaned[:limit] if limit else cleaned

    teaser_limit = 2 if access != "full" else None

    tool_prep: list[PdfToolPrepItem] = []
    tool_prep_raw = prep.tool_prep if isinstance(prep.tool_prep, list) else []
    if tool_prep_raw:
        for item in tool_prep_raw:
            if not isinstance(item, dict):
                continue
            tool = str(item.get("tool", "")).strip()
            if not tool:
                continue
            status_label = str(item.get("status_label") or item.get("statusLabel") or item.get("status") or "").strip()
            practice_raw = item.get("practice_ideas") if isinstance(item.get("practice_ideas"), list) else item.get("practiceIdeas")
            practice_ideas = [
                str(idea).strip()
                for idea in (practice_raw if isinstance(practice_raw, list) else [])
                if isinstance(idea, str) and idea.strip()
            ]
            tool_prep.append(PdfToolPrepItem(tool=tool, status_label=status_label, practice_ideas=practice_ideas))

    questions_to_ask = PdfInterviewQuestionsToAsk()
    qta_raw = prep.questions_to_ask if isinstance(prep.questions_to_ask, dict) else {}
    if qta_raw:
        jd_specific = qta_raw.get("jd_specific") if isinstance(qta_raw.get("jd_specific"), list) else []
        general = qta_raw.get("general") if isinstance(qta_raw.get("general"), list) else []
        questions_to_ask = PdfInterviewQuestionsToAsk(
            jd_specific=_clean(jd_specific, teaser_limit),
            general=_clean(general, teaser_limit),
        )

    return PdfInterviewView(
        verdict=verdict,
        source_label=source_label,
        role_title=role_title,
        jd_preview=jd_preview,
        paths=interview_paths,
        tool_prep=tool_prep if access == "full" else tool_prep[:2],
        questions_to_ask=questions_to_ask,
        strengths=_clean(strengths, teaser_limit),
        gap_questions=_clean(gap_questions, teaser_limit),
        jd_specific_questions=_clean(jd_questions, teaser_limit),
        talking_points=_clean(talking_points) if access == "full" else _clean(talking_points, 2),
    )


def _build_source_documents(doc: ReportPdfDocument) -> PdfSourceDocuments | None:
    source = doc.source_documents if isinstance(doc.source_documents, dict) else {}
    resume = str(source.get("resume_text") or doc.resume_text or "").strip()
    postings_raw = source.get("postings") if isinstance(source.get("postings"), list) else []
    postings = [str(posting).strip() for posting in postings_raw if isinstance(posting, str) and str(posting).strip()]

    if not resume and not postings:
        return None

    target_index = source.get("target_posting_index")
    return PdfSourceDocuments(
        resume_text=resume,
        postings=postings,
        target_posting_index=target_index if isinstance(target_index, int) else None,
    )


def _format_pipeline_status(status: str, stage: str) -> str:
    return f"{(status or 'unknown').replace('_', ' ').title()} · {(stage or 'unknown').replace('_', ' ').title()}"


def transform_report_for_pdf(doc: ReportPdfDocument) -> PdfReportView:
    """Build a de-duplicated PDF-only view from the validated report payload."""
    overview = _build_overview(doc)
    fit_scoring = _build_fit_scoring(doc)
    target_role = _build_target_role(doc, overview)
    rewrite = _build_rewrite(doc, overview)
    interview = _build_interview(doc, overview)
    source_documents = _build_source_documents(doc)

    target_role_locked = None
    if doc.access.target_role_tab in {"teaser", "none"}:
        target_role_locked = {
            "title": "Target role deep-dive",
            "description": "Unlock a 4-week pivot plan, tailored tips, and premium positioning guidance.",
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
        fit_scoring=fit_scoring,
        target_role=target_role,
        rewrite=rewrite,
        interview=interview,
        source_documents=source_documents,
        access=doc.access,
        unlock_hints=doc.unlock_hints,
        target_role_locked=target_role_locked,
        rewrite_locked=rewrite_locked,
        interview_locked=interview_locked,
    )
