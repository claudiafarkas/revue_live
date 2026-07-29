"""Build tier-aware PDF HTML from validated structured report payloads."""

from __future__ import annotations

import base64
import html
import re
from datetime import datetime, timezone
from pathlib import Path

from api.schemas.report_pdf import ReportPdfDocument, ReportPdfRewriteEntry, ReportPdfUnlockHint
from api.services.report_pdf_styles import PDF_STYLES
from api.services.report_pdf_transform import (
    PdfFitScoringView,
    PdfInterviewView,
    PdfRecruiterDeepDive,
    PdfRecruiterGlanceView,
    PdfReportView,
    PdfRewriteView,
    PdfSourceDocuments,
    PdfTargetRoleView,
    _build_source_documents,
    transform_report_for_pdf,
)

_LOGO_PATH = Path(__file__).resolve().parent.parent / "static" / "revue_logo.png"


def _logo_data_uri() -> str:
    if not _LOGO_PATH.is_file():
        return ""
    encoded = base64.b64encode(_LOGO_PATH.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


# Site palette (--ink, --sage-strong, --cream from global.css). Template-style section bars + bordered bodies.
_FIT_METRIC_SUBTITLES = {
    "match_score": (
        "Share of recurring keywords from your job postings that appear in your resume—"
        "explicit requirement language, not a full job match."
    ),
    "alignment": (
        "How closely your overall experience wording matches the roles (tools, scope, domain)—"
        "beyond keyword stuffing."
    ),
    "fit_level": (
        "Band label when both metrics meet the thresholds below—not a separate third score."
    ),
}

# xhtml2pdf often ignores class-based font sizes on nested doc content — inline styles are reliable.
_READABLE_P_STYLE = (
    "font-size: 11pt; line-height: 1.65; font-family: PTSans, Helvetica, Arial, sans-serif; "
    "color: #1d2a26; margin-bottom: 9pt;"
)
_READABLE_H_STYLE = (
    "font-size: 12pt; line-height: 1.5; font-family: PTSerif-Bold, PTSerif, Georgia, serif; "
    "color: #1d2a26; margin-bottom: 8pt;"
)


def _esc(value: str) -> str:
    return html.escape(value, quote=True)


def _content_block(
    heading: str,
    content: str,
    *,
    break_before: bool = False,
    allow_flow: bool = False,
) -> str:
    break_style = " page-break-before: always;" if break_before else ""
    block_class = "content-block-flow" if allow_flow else "content-block"
    return f"""
    <div class="{block_class}" style="{break_style}">
      <p class="section-heading">{_esc(heading)}</p>
      <div class="section-body-plain">{content}</div>
    </div>
    """


def _main_section_header(title: str, lede: str) -> str:
    return f"""
    <div class="content-block">
      <p class="tab-heading">{_esc(title)}</p>
      <p class="block-lede">{_esc(lede)}</p>
    </div>
    """


def _section_header(_kicker: str, title: str, lede: str) -> str:
    return _main_section_header(title, lede)


def _divider(_light: bool = False) -> str:
    return '<div class="divider"></div>'


def _frame_header_markup() -> str:
    logo_uri = _logo_data_uri()
    logo_cell = (
        f'<img class="frame-header-logo" src="{logo_uri}" alt="" />' if logo_uri else ""
    )
    return f"""
    <div id="header_content">
      <table class="frame-header-table" cellpadding="0" cellspacing="0"><tr>
        <td>{logo_cell}<span class="frame-header-wordmark">Revue.ai</span></td>
      </tr></table>
    </div>
    """


def _frame_footer_markup(job_id: str) -> str:
    return f"""
    <div id="footer_content">
      <table class="frame-footer-table" cellpadding="0" cellspacing="0" width="100%"><tr>
        <td class="frame-footer-left">Revue Report · {_esc(job_id)}</td>
        <td class="frame-footer-right">Page <pdf:pagenumber /> of <pdf:pagecount /></td>
      </tr></table>
    </div>
    """


_KNOWN_RESUME_HEADERS = {
    "summary",
    "profile",
    "objective",
    "experience",
    "education",
    "skills",
    "projects",
    "certifications",
    "awards",
    "volunteer",
    "interests",
    "professional experience",
    "work experience",
    "technical skills",
    "contact",
    "employment",
    "qualifications",
    "leadership",
    "publications",
    "languages",
}


def _is_resume_section_header(line: str) -> bool:
    stripped = line.strip()
    if not stripped or len(stripped) > 60:
        return False
    normalized = stripped.rstrip(":").strip().lower()
    if normalized in _KNOWN_RESUME_HEADERS:
        return True
    if stripped.endswith(":") and len(stripped.split()) <= 5:
        body = stripped.rstrip(":").strip()
        if body and body[0].isupper() and body.lower() != body.upper():
            return True
    if stripped.upper() != stripped:
        return False
    words = stripped.split()
    if len(words) >= 2 and any(len(word) >= 5 for word in words):
        return True
    return len(stripped) >= 14 and len(words) >= 2


def _is_posting_subheader(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    if _is_resume_section_header(stripped):
        return True
    return stripped.endswith(":") and len(stripped.split()) <= 12


def _render_chip_list(items: list[str]) -> str:
    cleaned = [item.strip() for item in items if isinstance(item, str) and item.strip()]
    if not cleaned:
        return ""
    rows = "".join(
        f'<p class="keyword-item" style="{_READABLE_P_STYLE}">&#8226; {_esc(item)}</p>'
        for item in cleaned
    )
    return f'<div class="keyword-list">{rows}</div>'


def _render_takeaway_subsection(title: str, items: list[str]) -> str:
    if not items:
        return ""
    return f"""
    <div class="takeaway-block">
      <p class="subsection-label">{_esc(title)}</p>
      <div class="takeaway-panel">{_render_chip_list(items)}</div>
    </div>
    """


def _fit_formula_markup(summary: dict[str, str]) -> str:
    return f"""
    <table class="score-table" cellpadding="0" cellspacing="0">
      <tr>
        <td class="score-cell-input">
          <p class="score-number">{_esc(summary['match_score'])}</p>
          <p class="score-label">Match Score</p>
          <p class="score-caption">{_esc(_FIT_METRIC_SUBTITLES['match_score'])}</p>
        </td>
        <td class="score-cell-input">
          <p class="score-number">{_esc(summary['embedding_similarity'])}</p>
          <p class="score-label">Alignment Similarity</p>
          <p class="score-caption">{_esc(_FIT_METRIC_SUBTITLES['alignment'])}</p>
        </td>
        <td class="score-cell-result">
          <p class="score-number">{_esc(summary['fit_label'])}</p>
          <p class="score-number-secondary">{_esc(summary['combined_fit_score'])}</p>
          <p class="score-label">Fit Level</p>
          <p class="score-caption">{_esc(_FIT_METRIC_SUBTITLES['fit_level'])}</p>
        </td>
      </tr>
    </table>
    """


def _fit_scoring_markup(fit: PdfFitScoringView, combined_fit_score: str) -> str:
    band_rows = ""
    for band in fit.fit_bands:
        active = ' class="fit-band-active"' if band.is_active else ""
        combined_cell = f"<td>{_esc(combined_fit_score)}</td>" if band.is_active else "<td>—</td>"
        band_rows += f"""
        <tr{active}>
          <td>{_esc(band.label)}</td>
          <td>{_esc(band.min_match_score)}</td>
          <td>{_esc(band.min_embedding_similarity)}</td>
          {combined_cell}
          <td>{_esc(band.guidance)}</td>
        </tr>
        """

    guidance_parts = [f"Current: {fit.active_band_label}."]
    if fit.active_band_guidance:
        guidance_parts.append(fit.active_band_guidance)
    if fit.legend_guidance:
        guidance_parts.append(fit.legend_guidance)

    legend_tracks = f"""
    <table class="panel-table" cellpadding="0" cellspacing="0" width="100%">
      <tr>
        <td width="50%">
          <p class="subsection-label">Keyword Track</p>
          <p class="track-value">{_esc(fit.match_band_label)}</p>
          <p class="body-text body-text-last">{_esc(fit.match_band_score)}</p>
        </td>
        <td width="50%">
          <p class="subsection-label">Alignment Track</p>
          <p class="track-value">{_esc(fit.embedding_band_label)}</p>
          <p class="body-text body-text-last">{_esc(fit.embedding_band_score)}</p>
        </td>
      </tr>
    </table>
    """

    guide_block = _content_block(
        fit.guide_title,
        f'<p class="body-text">{_esc(fit.guide_body)}</p>',
    )

    legend_block = _content_block(
        "Fit Legend",
        f"""
      <p class="body-text">{_esc(fit.legend_summary)}</p>
      {legend_tracks}
      <table class="fit-band-table">
        <thead>
          <tr>
            <th>Fit Level</th>
            <th>Match Score</th>
            <th>Alignment Similarity</th>
            <th>Your combined fit</th>
            <th>Guidance</th>
          </tr>
        </thead>
        <tbody>{band_rows}</tbody>
      </table>
      <p class="body-text">{_esc(' '.join(guidance_parts))}</p>
    """,
    )

    return guide_block + legend_block


def _format_body_paragraphs(body: str) -> str:
    parts = [part.strip() for part in body.split("\n\n") if part.strip()]
    if not parts:
        parts = [body.strip()] if body.strip() else []
    return "".join(f'<p class="body-text">{_esc(part)}</p>' for part in parts)


def _is_bullet_line(line: str) -> bool:
    stripped = line.strip()
    if stripped.startswith("- ") or stripped.startswith("• ") or stripped.startswith("* "):
        return True
    if stripped.startswith("-") and len(stripped) > 1 and stripped[1] != "-":
        return True
    return bool(re.match(r"^\d+[.)]\s+\S", stripped))


def _bullet_text(line: str) -> str:
    stripped = line.strip()
    numbered = re.match(r"^\d+[.)]\s+(?P<body>.+)$", stripped)
    if numbered:
        return numbered.group("body").strip()
    if stripped.startswith("- ") or stripped.startswith("• ") or stripped.startswith("* "):
        return stripped[2:].strip()
    if stripped.startswith("-"):
        return stripped[1:].strip()
    return stripped


def _format_plain_document(text: str, *, posting: bool = False) -> str:
    cleaned = text.replace("\r\n", "\n").strip()
    if not cleaned:
        return ""
    blocks = [block.strip() for block in re.split(r"\n\s*\n", cleaned) if block.strip()]
    if not blocks:
        blocks = [cleaned]
    return "".join(
        f'<div class="doc-block">{_format_resume_body(block, posting=posting)}</div>' for block in blocks
    )


def _format_resume_body(
    body: str,
    *,
    posting: bool = False,
    paragraph_class: str = "doc-paragraph",
    subheading_class: str = "doc-subheading",
) -> str:
    header_check = _is_posting_subheader if posting else _is_resume_section_header
    lines = body.split("\n")
    chunks: list[str] = []
    bullet_items: list[str] = []
    paragraph_lines: list[str] = []

    def flush_bullets() -> None:
        nonlocal bullet_items
        if bullet_items:
            items = "".join(f'<li style="{_READABLE_P_STYLE}">{_esc(item)}</li>' for item in bullet_items)
            list_class = "bullet-list bullet-list-posting" if posting else "bullet-list bullet-list-compact"
            chunks.append(f'<ul class="{list_class}">{items}</ul>')
            bullet_items = []

    def flush_paragraph() -> None:
        nonlocal paragraph_lines
        if paragraph_lines:
            chunks.append(f'<p style="{_READABLE_P_STYLE}">{_esc(" ".join(paragraph_lines))}</p>')
            paragraph_lines = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            flush_bullets()
            flush_paragraph()
            continue
        if header_check(stripped) and not bullet_items and not paragraph_lines:
            flush_bullets()
            flush_paragraph()
            title = stripped.rstrip(":").title() if stripped.isupper() else stripped.rstrip(":")
            chunks.append(f'<p style="{_READABLE_H_STYLE}">{_esc(title)}</p>')
            continue
        if _is_bullet_line(stripped):
            flush_paragraph()
            bullet_items.append(_bullet_text(stripped))
            continue
        if bullet_items and not header_check(stripped):
            bullet_items[-1] = f"{bullet_items[-1]} {stripped}"
            continue
        flush_bullets()
        paragraph_lines.append(stripped)

    flush_bullets()
    flush_paragraph()
    return "".join(chunks)


def _format_structured_document(text: str, *, posting: bool = False) -> str:
    cleaned = text.replace("\r\n", "\n").strip()
    if not cleaned:
        return ""

    header_check = _is_posting_subheader if posting else _is_resume_section_header
    lines = cleaned.split("\n")
    sections: list[str] = []
    current_header: str | None = None
    current_lines: list[str] = []

    def flush_section() -> None:
        nonlocal current_header, current_lines
        if not current_header and not current_lines:
            return
        header_html = ""
        if current_header:
            title = current_header.rstrip(":").title() if current_header.isupper() else current_header.rstrip(":")
            header_html = f'<p style="{_READABLE_H_STYLE}">{_esc(title)}</p>'
        body_html = _format_resume_body("\n".join(current_lines), posting=posting)
        sections.append(f'<div class="doc-section">{header_html}{body_html}</div>')
        current_header = None
        current_lines = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current_lines:
                current_lines.append("")
            continue
        if header_check(stripped):
            flush_section()
            current_header = stripped
            continue
        current_lines.append(line)

    flush_section()
    if sections:
        return f'<div class="source-prose" style="{_READABLE_P_STYLE}">{"".join(sections)}</div>'
    return f'<div class="source-prose" style="{_READABLE_P_STYLE}">{_format_plain_document(cleaned, posting=posting)}</div>'


def _format_ats_resume(text: str) -> str:
    cleaned = text.replace("\r\n", "\n").strip()
    if not cleaned:
        return ""

    lines = cleaned.split("\n")
    sections: list[str] = []
    current_header: str | None = None
    current_lines: list[str] = []

    def flush_section() -> None:
        nonlocal current_header, current_lines
        if not current_header and not current_lines:
            return
        header_html = ""
        if current_header:
            title = current_header.rstrip(":").title() if current_header.isupper() else current_header.rstrip(":")
            header_html = f'<p style="{_READABLE_H_STYLE}">{_esc(title)}</p>'
        body_html = _format_resume_body(
            "\n".join(current_lines),
            paragraph_class="ats-paragraph",
            subheading_class="ats-section-title",
        )
        sections.append(f'<div class="ats-section">{header_html}{body_html}</div>')
        current_header = None
        current_lines = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current_lines:
                current_lines.append("")
            continue
        if _is_resume_section_header(stripped):
            flush_section()
            current_header = stripped
            continue
        current_lines.append(line)

    flush_section()
    if sections:
        return f'<div class="ats-resume-doc" style="{_READABLE_P_STYLE}">{"".join(sections)}</div>'
    return f'<div class="ats-resume-doc" style="{_READABLE_P_STYLE}">{_format_plain_document(cleaned)}</div>'


def _first_nonempty(items: list[str] | None) -> str:
    if not items:
        return ""
    for item in items:
        if isinstance(item, str) and item.strip():
            return item.strip()
    return ""


def _at_a_glance_rows(view: PdfReportView) -> list[tuple[str, str, bool]]:
    summary = view.report_summary
    fit_value = f"{summary['fit_label']} · {summary['combined_fit_score']}"

    target_role = ""
    if view.target_role and view.target_role.primary_role:
        target_role = view.target_role.primary_role
    elif view.target_role and view.target_role.target_posting_label:
        target_role = view.target_role.target_posting_label

    top_strength = _first_nonempty(view.overview.strength_chips) or _first_nonempty(view.overview.highlight_bullets)
    top_gap = _first_nonempty(view.overview.gap_chips)

    return [
        ("Fit Level", fit_value, True),
        ("Target Role", target_role or "—", False),
        ("Top Strength", top_strength or "—", False),
        ("Top Gap", top_gap or "—", False),
    ]


def _build_at_a_glance_table(view: PdfReportView) -> str:
    rows = ""
    for label, value, highlight in _at_a_glance_rows(view):
        row_class = ' class="glance-row-highlight"' if highlight else ""
        rows += f"""
        <tr{row_class}>
          <td class="glance-key">{_esc(label)}</td>
          <td class="glance-val">{_esc(value)}</td>
        </tr>
        """
    return f"""
    <p class="glance-heading">At a Glance</p>
    <table class="glance-table" cellpadding="0" cellspacing="0">{rows}</table>
    """


def _toc_outline(view: PdfReportView, doc: ReportPdfDocument) -> list[tuple[int, str]]:
    """Return (level, title) pairs: level 0 = main section, level 1 = subsection."""
    items: list[tuple[int, str]] = []

    items.append((0, "Fit overview"))
    items.append((1, "Fit Overview"))
    if view.fit_scoring:
        items.append((1, view.fit_scoring.guide_title))
        items.append((1, "Fit Legend"))
    items.append((1, "Why This Score"))
    if view.overview.bio:
        items.append((1, "Overall Assessment"))
    items.append((1, "Priority Takeaways"))
    if view.overview.recommendation_items:
        items.append((1, "Recommended Next Steps"))

    if view.target_role or view.target_role_locked:
        items.append((0, "Target role deep-dive"))
        if view.target_role:
            items.append((1, "Role Snapshot"))
            if view.target_role.positioning_statement:
                items.append((1, "Positioning Narrative"))
            if view.target_role.pivot_plan:
                items.append((1, "4-Week Pivot Plan"))
            if view.target_role.tailored_tips:
                items.append((1, "Tailored Tips"))
        else:
            items.append((1, "Premium Feature"))

    if view.rewrite or view.rewrite_locked:
        items.append((0, "Resume rewrite workspace"))
        if view.rewrite:
            if view.rewrite.glance:
                items.append((1, "Recruiter Glance Review"))
            if view.rewrite.deep_dive:
                items.append((1, "Deeper Recruiter Read"))
            if view.rewrite.rewrites:
                items.append((1, "Rewrite Suggestions"))
            if view.rewrite.ats_resume_text:
                items.append((1, "ATS-Friendly Resume Draft"))

    if view.interview or view.interview_locked:
        items.append((0, "Interview preparation"))
        if view.interview:
            jd_title = (
                "Chosen Job Description"
                if "chosen" in view.interview.source_label.lower()
                else "Primary Posting"
            )
            items.append((1, jd_title))
            items.append((1, "Interview Paths"))
            items.append((1, "Personalized For This Role + Your Resume"))

    source = _resolve_source_documents(view, doc)
    if source:
        items.append((0, "Your uploaded materials"))
        if source.resume_text:
            items.append((1, "Uploaded resume"))
        for index in range(len(source.postings)):
            items.append((1, f"Job posting {index + 1}"))

    return items


def _build_toc_table(view: PdfReportView, doc: ReportPdfDocument) -> str:
    rows = ""
    main_index = 0
    for level, title in _toc_outline(view, doc):
        if level == 0:
            main_index += 1
            num_cell = f"{main_index:02d}"
            name_markup = f'<td class="toc-name-main">{_esc(title)}</td>'
            row_class = "toc-row-main"
        else:
            num_cell = ""
            name_markup = f'<td class="toc-name-child">&#8226; {_esc(title)}</td>'
            row_class = "toc-row-child"
        rows += f"""
        <tr class="{row_class}">
          <td class="toc-num">{num_cell}</td>
          {name_markup}
          <td class="toc-page"></td>
        </tr>
        """
    return f"""
    <p class="toc-heading">Table of Contents</p>
    <table class="toc-table" cellpadding="0" cellspacing="0">{rows}</table>
    """


def _build_cover_page(view: PdfReportView, doc: ReportPdfDocument) -> str:
    logo_uri = _logo_data_uri()
    logo_cell = f'<img class="cover-logo" src="{logo_uri}" alt="" />' if logo_uri else ""

    role_line = ""
    if view.target_role and view.target_role.primary_role:
        role_line = f'<p class="cover-meta-line"><strong>Role family:</strong> {_esc(view.target_role.primary_role)}</p>'
    elif view.overview.headline_verdict:
        role_line = f'<p class="cover-meta-line"><strong>Summary:</strong> {_esc(view.overview.headline_verdict[:120])}</p>'

    generated_on = datetime.now(timezone.utc).strftime("%B %d, %Y")

    meta_markup = f"""
    <p class="cover-meta-line"><strong>Report ID:</strong> {_esc(view.job_id)}</p>
    <p class="cover-meta-line"><strong>Status:</strong> {_esc(view.status_label)}</p>
    <p class="cover-meta-line"><strong>Report tier:</strong> {_esc(view.report_tier)}</p>
    <p class="cover-meta-line"><strong>Generated:</strong> {_esc(generated_on)}</p>
    {role_line}
    """

    return f"""
    <table class="cover-lockup-table" cellpadding="0" cellspacing="0"><tr>
      <td>{logo_cell}<span class="cover-wordmark">Revue.ai</span></td>
    </tr></table>
    <h1 class="cover-title">Your Revue.ai Report</h1>
    <div class="cover-meta">{meta_markup}</div>
    {_build_at_a_glance_table(view)}
    {_build_toc_table(view, doc)}
    """


def _resolve_source_documents(view: PdfReportView, doc: ReportPdfDocument) -> PdfSourceDocuments | None:
    if view.source_documents and (view.source_documents.resume_text or view.source_documents.postings):
        return view.source_documents
    return _build_source_documents(doc)


def _build_overview_tab(view: PdfReportView) -> str:
    overview = view.overview
    bullets_markup = "".join(f"<li>{_esc(item)}</li>" for item in overview.highlight_bullets)

    takeaway_sections = (
        _render_takeaway_subsection("Most Common Tools and Requirements", overview.tool_chips)
        + _render_takeaway_subsection("Where Your Resume Is Strongest", overview.strength_chips)
        + _render_takeaway_subsection("What's Missing or Under-Emphasized", overview.gap_chips)
    )

    bio_markup = ""
    if overview.bio:
        bio_markup = _content_block(
            "Overall Assessment",
            _format_body_paragraphs(overview.bio),
        )

    fit_markup = _fit_scoring_markup(view.fit_scoring, view.report_summary["combined_fit_score"]) if view.fit_scoring else ""

    takeaways_content = f"""
      <ul class="bullet-list">{bullets_markup}</ul>
      {takeaway_sections}
    """
    takeaways_block = _content_block("Priority Takeaways", takeaways_content)

    rec_block = ""
    if overview.recommendation_items:
        rec_items = "".join(f"<li>{_esc(item)}</li>" for item in overview.recommendation_items)
        rec_block = _content_block(
            "Recommended Next Steps",
            f'<ul class="bullet-list">{rec_items}</ul>',
        )

    fit_overview_block = _content_block(
        "Fit Overview",
        f"""
      {_fit_formula_markup(view.report_summary)}
      <p class="verdict">{_esc(overview.headline_verdict)}</p>
    """,
    )

    why_block = _content_block(
        "Why This Score",
        f'<p class="body-text">{_esc(overview.why_explanation)}</p>',
    )

    return f"""
    <section class="section-page section-page-first">
      {_section_header('Overview Tab', 'Fit overview', 'Your scores, assessment, and priority actions. Later sections add role-specific detail without repeating this context.')}
      {fit_overview_block}
      {fit_markup}
      {why_block}
      {bio_markup}
      {takeaways_block}
      {rec_block}
    </section>
    """


def _locked_tab(
    view: PdfReportView,
    *,
    kicker: str,
    title: str,
    lede: str,
    locked_title: str,
    locked_description: str,
    hint: ReportPdfUnlockHint | None,
) -> str:
    unlock_markup = ""
    if hint:
        unlock_markup = (
            f'<p class="unlock-note">Unlock with {_esc(hint.unlock_tier.title())} · '
            f'{hint.credit_cost} credit{"s" if hint.credit_cost != 1 else ""} · {_esc(hint.price_label)}</p>'
        )
    return f"""
    <section class="section-page">
      {_section_header(kicker, title, lede)}
      {_content_block(
          "Premium Feature",
          f"""
        <div class="accent-panel">
          <p class="subsection-label">Locked content</p>
          <p class="subsection-title">{_esc(locked_title)}</p>
          <p class="body-text">{_esc(locked_description)}</p>
          {unlock_markup}
        </div>
      """,
      )}
    </section>
    """


def _role_snapshot_inner(role_view: PdfTargetRoleView) -> str:
    target_posting = ""
    if role_view.target_posting_label:
        score_part = f" · {role_view.target_posting_fit_score} similarity" if role_view.target_posting_fit_score else ""
        target_posting = f'<p class="body-text"><strong>Target posting:</strong> {_esc(role_view.target_posting_label)}{_esc(score_part)}</p>'

    posting_sims = ""
    if role_view.posting_similarities:
        items = "".join(
            f"<li>{_esc(sim.label)}: <strong>{_esc(sim.score)}</strong></li>"
            for sim in role_view.posting_similarities
        )
        posting_sims = f"""
        <p class="subsection-label" style="margin-top:10px;">Posting similarity scores</p>
        <ul class="bullet-list">{items}</ul>
        """

    summary = ""
    if role_view.snapshot_summary:
        summary = f'<p class="body-text">{_esc(role_view.snapshot_summary)}</p>'

    role_family = ""
    if role_view.primary_role:
        role_family = f"""
        <p class="subsection-label">Identified role family</p>
        <p class="role-family">{_esc(role_view.primary_role)}</p>
        """

    strengths = _render_takeaway_subsection("Top strengths", role_view.strength_chips) if role_view.strength_chips else ""
    gaps = _render_takeaway_subsection("Top gaps", role_view.gap_chips) if role_view.gap_chips else ""
    adjacent = _render_takeaway_subsection("Top adjacent roles right now", role_view.adjacent_roles) if role_view.adjacent_roles else ""

    return f"""
    {role_family}
    {target_posting}
    {summary}
    {posting_sims}
    {strengths}
    {gaps}
    {adjacent}
    """


def _build_target_role_tab(view: PdfReportView) -> str:
    if view.target_role_locked:
        locked = view.target_role_locked
        return _locked_tab(
            view,
            kicker="Target Role",
            title="Target role deep-dive",
            lede="Role positioning and pivot guidance for this report.",
            locked_title=locked["title"],
            locked_description=locked["description"],
            hint=view.unlock_hints.get("target_role"),
        )

    role_view = view.target_role
    if not role_view:
        return _locked_tab(
            view,
            kicker="Target Role",
            title="Target role snapshot",
            lede="Role positioning for this report.",
            locked_title="Role guidance unavailable",
            locked_description="We could not infer role guidance for this report yet.",
            hint=None,
        )

    pivot_markup = ""
    if role_view.pivot_plan:
        cards = []
        for index, milestone in enumerate(role_view.pivot_plan, start=1):
            action_markup = "".join(f"<li>{_esc(action)}</li>" for action in milestone.actions)
            cards.append(
                f"""
                <div class="numbered-item">
                  <p class="numbered-item-title">{index}. {_esc(milestone.phase)} · {_esc(milestone.timeframe)}</p>
                  <p class="body-text">{_esc(milestone.focus)}</p>
                  {f'<ul class="bullet-list bullet-list-compact">{action_markup}</ul>' if action_markup else ''}
                </div>
                """
            )
        pivot_markup = _content_block("4-Week Pivot Plan", "".join(cards))

    tips_markup = ""
    if role_view.tailored_tips:
        tip_cards = []
        for index, tip in enumerate(role_view.tailored_tips, start=1):
            tip_cards.append(
                f"""
                <div class="numbered-item">
                  <p class="numbered-item-title">{index}. {_esc(tip.get('area', ''))}</p>
                  <p class="body-text">{_esc(tip.get('tip', ''))}</p>
                  {f'<p class="body-text"><strong>Proof prompt:</strong> {_esc(tip.get("evidence_prompt", ""))}</p>' if tip.get('evidence_prompt') else ''}
                </div>
                """
            )
        tips_markup = _content_block("Tailored Tips", "".join(tip_cards))

    positioning_markup = ""
    if role_view.positioning_statement:
        positioning_markup = _content_block(
            "Positioning Narrative",
            _format_body_paragraphs(role_view.positioning_statement),
        )

    snapshot_block = _content_block("Role Snapshot", _role_snapshot_inner(role_view))

    return f"""
    <section class="section-page">
      {_section_header('Target Role Tab', 'Target role deep-dive', 'Positioning, posting fit, and pivot actions — bio and score context are in Overview.')}
      <p class="verdict">{_esc(role_view.verdict)}</p>
      {snapshot_block}
      {positioning_markup}
      {pivot_markup}
      {tips_markup}
    </section>
    """


def _recruiter_glance_markup(glance: PdfRecruiterGlanceView) -> str:
    signals_markup = ""
    if glance.signals:
        signal_rows = ""
        for signal in glance.signals:
            signal_rows += f"""
            <tr>
              <td class="signal-label-cell">{_esc(signal.label)}<br/>
                <span class="body-text body-text-last">{_esc(signal.note)}</span>
              </td>
              <td class="signal-score-cell">{_esc(signal.score)}</td>
            </tr>
            """
        signals_markup = f'<table class="signal-table" cellpadding="0" cellspacing="0">{signal_rows}</table>'

    content = f"""
    <p><span class="recruiter-score-num">{_esc(glance.overall)}</span>
       <span class="recruiter-score-label">{_esc(glance.label)}</span></p>
    <p class="body-text">{_esc(glance.headline)}</p>
    {signals_markup}
    """
    return _content_block("Recruiter Glance Review", content)


def _recruiter_deep_dive_markup(deep_dive: PdfRecruiterDeepDive) -> str:
    sections_markup = ""
    for index, section in enumerate(deep_dive.sections, start=1):
        sections_markup += f"""
        <div class="numbered-item">
          <p class="numbered-item-title">{index}. {_esc(section.title)}</p>
          <p class="body-text"><strong>Assessment:</strong> {_esc(section.assessment)}</p>
          <p class="body-text"><strong>Fix:</strong> {_esc(section.fix)}</p>
        </div>
        """
    summary = f'<p class="body-text">{_esc(deep_dive.summary)}</p>' if deep_dive.summary else ""
    return _content_block(
        "Deeper Recruiter Read",
        f"{summary}{sections_markup}",
    )


def _rewrite_entries_markup(rewrites: list) -> str:
    chunks = []
    for index, rewrite in enumerate(rewrites, start=1):
        if hasattr(rewrite, "before"):
            before, after, why = rewrite.before, rewrite.after, rewrite.why
        elif isinstance(rewrite, dict):
            before = str(rewrite.get("before", ""))
            after = str(rewrite.get("after", ""))
            why = str(rewrite.get("why", ""))
        else:
            continue
        chunks.append(
            f"""
            <div class="numbered-item">
              <p class="numbered-item-title">{index}. Rewrite suggestion</p>
              <p class="body-text"><span class="rewrite-tag">Current</span> <em>{_esc(before)}</em></p>
              <p class="body-text"><span class="rewrite-tag">Updated</span> {_esc(after)}</p>
              <p class="rewrite-why">Why this helps: {_esc(why)}</p>
            </div>
            """
        )
    return "".join(chunks)


def _build_rewrite_tab(view: PdfReportView) -> str:
    if view.rewrite_locked:
        locked = view.rewrite_locked
        return _locked_tab(
            view,
            kicker="Rewrite",
            title="Resume rewrite workspace",
            lede="Before/after bullet rewrites grounded in your upload.",
            locked_title=locked["title"],
            locked_description=locked["description"],
            hint=view.unlock_hints.get("rewrite"),
        )

    rewrite = view.rewrite
    if not rewrite:
        return _locked_tab(
            view,
            kicker="Rewrite",
            title="No rewrite suggestions yet",
            lede="Rewrite guidance for this report.",
            locked_title="Rewrite unavailable",
            locked_description="We could not generate rewrite pairs for this report.",
            hint=None,
        )

    has_content = bool(
        rewrite.rewrites or rewrite.glance or rewrite.deep_dive or rewrite.ats_resume_text
    )
    if not has_content:
        return _locked_tab(
            view,
            kicker="Rewrite",
            title="No rewrite suggestions yet",
            lede="Rewrite guidance for this report.",
            locked_title="Rewrite unavailable",
            locked_description="We could not generate rewrite pairs for this report.",
            hint=None,
        )

    glance_markup = _recruiter_glance_markup(rewrite.glance) if rewrite.glance else ""
    deep_dive_markup = _recruiter_deep_dive_markup(rewrite.deep_dive) if rewrite.deep_dive else ""

    rewrites_markup = ""
    if rewrite.rewrites:
        rewrites_markup = _content_block(
            "Rewrite Suggestions",
            _rewrite_entries_markup(rewrite.rewrites),
        )

    ats_markup = ""
    if rewrite.ats_resume_text:
        notes = "".join(f"<li>{_esc(note)}</li>" for note in rewrite.formatting_notes)
        notes_block = f'<ul class="bullet-list bullet-list-compact">{notes}</ul>' if notes else ""
        keywords_block = ""
        if rewrite.keywords_added:
            keywords_block = f'<p class="body-text"><strong>Keywords to surface explicitly:</strong> {_esc(", ".join(rewrite.keywords_added))}</p>'
        ats_markup = _content_block(
            "ATS-Friendly Resume Draft",
            f"""
          <p class="body-text">Generated from your uploaded resume, premium rewrites, and posting keyword gaps.</p>
          {notes_block}
          {keywords_block}
          {_format_ats_resume(rewrite.ats_resume_text)}
        """,
            allow_flow=True,
        )

    return f"""
    <section class="section-page">
      {_section_header('Rewrite Tab', 'Resume rewrite workspace', 'Recruiter diagnostics, bullet rewrites, and ATS-ready draft.')}
      <p class="verdict">{_esc(rewrite.verdict)}</p>
      {glance_markup}
      {deep_dive_markup}
      {rewrites_markup}
      {ats_markup}
    </section>
    """


def _interview_question_block(title: str, items: list[str]) -> str:
    if not items:
        return ""
    list_markup = "".join(f"<li>{_esc(item)}</li>" for item in items)
    return f"""
    <div class="interview-path">
      <h4>{_esc(title)}</h4>
      <ul class="bullet-list bullet-list-compact">{list_markup}</ul>
    </div>
    """


def _build_interview_tab(view: PdfReportView) -> str:
    if view.interview_locked:
        locked = view.interview_locked
        return _locked_tab(
            view,
            kicker="Interview Prep",
            title="Interview preparation",
            lede="JD-personalized interview paths for this report.",
            locked_title=locked["title"],
            locked_description=locked["description"],
            hint=view.unlock_hints.get("interview"),
        )

    interview = view.interview
    if not interview:
        return _locked_tab(
            view,
            kicker="Interview Prep",
            title="Interview preparation",
            lede="Interview paths for this report.",
            locked_title="Interview prep unavailable",
            locked_description="We could not generate interview prep for this report yet.",
            hint=None,
        )

    paths_markup = "".join(
        _interview_question_block(path.label, path.questions) for path in interview.paths
    )
    personalized_markup = (
        _interview_question_block("Lead with these strengths", interview.strengths)
        + _interview_question_block("Gap-focused questions to rehearse", interview.gap_questions)
        + _interview_question_block("Questions mapped to this JD", interview.jd_specific_questions)
        + _interview_question_block("Talking points from your report", interview.talking_points)
    )

    jd_markup = ""
    if interview.jd_preview:
        jd_content = f"""
      <p class="subsection-label">{_esc(interview.source_label)}</p>
      <p class="jd-role">{_esc(interview.role_title)}</p>
      {_format_structured_document(interview.jd_preview)}
    """
        jd_title = (
            "Chosen Job Description"
            if "chosen" in interview.source_label.lower()
            else "Primary Posting"
        )
        jd_markup = _content_block(
            jd_title,
            jd_content,
        )

    paths_content = f"""
      <p class="body-text">Rehearse both domain-depth and behavioral questions tailored to this role and your resume.</p>
      {paths_markup}
    """
    paths_block = _content_block("Interview Paths", paths_content)

    personalized_block = _content_block(
        "Personalized For This Role + Your Resume",
        personalized_markup,
    )

    return f"""
    <section class="section-page">
      {_section_header('Interview Prep Tab', 'Interview preparation', 'Technical and behavioral paths personalized to your chosen posting and resume.')}
      <p class="verdict">{_esc(interview.verdict)}</p>
      {jd_markup}
      {paths_block}
      {personalized_block}
    </section>
    """


def _build_source_documents_tab(view: PdfReportView, source: PdfSourceDocuments) -> str:
    resume_markup = ""
    if source.resume_text:
        resume_markup = f"""
        <div class="source-block source-block-first">
          <p class="source-block-title">Uploaded resume</p>
          {_format_structured_document(source.resume_text)}
        </div>
        """

    postings_markup = ""
    for index, posting in enumerate(source.postings):
        target_note = " (target posting)" if source.target_posting_index == index else ""
        postings_markup += f"""
        <div class="source-block">
          <p class="source-block-title">Job posting {index + 1}{target_note}</p>
          {_format_structured_document(posting, posting=True)}
        </div>
        """

    if not resume_markup and not postings_markup:
        return ""

    source_content = resume_markup + postings_markup
    return f"""
    <section class="section-page">
      {_section_header('Source Documents Tab', 'Your uploaded materials', 'Original resume and job postings analyzed for this report.')}
      {_content_block('Uploaded Materials', source_content, allow_flow=True)}
    </section>
    """


def build_merged_report_pdf_html(doc: ReportPdfDocument) -> str:
    """Render the full multi-tab PDF HTML document from a de-duplicated PDF view."""
    view = transform_report_for_pdf(doc)
    source_documents = _resolve_source_documents(view, doc)
    content_sections = [
        _build_overview_tab(view),
        _build_target_role_tab(view),
        _build_rewrite_tab(view),
        _build_interview_tab(view),
    ]
    if source_documents:
        content_sections.append(_build_source_documents_tab(view, source_documents))

    cover_html = _build_cover_page(view, doc)
    content_html = "".join(section for section in content_sections if section)

    return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>Your Revue.ai Report — {_esc(view.job_id)}</title>
  <style>{PDF_STYLES}</style>
</head>
<body>
  {_frame_header_markup()}
  {_frame_footer_markup(view.job_id)}
  <div class="cover-sheet">{cover_html}</div>
  <div class="content-sheet">{content_html}</div>
</body>
</html>"""
