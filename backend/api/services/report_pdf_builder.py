"""Build tier-aware PDF HTML from validated structured report payloads."""

from __future__ import annotations

import base64
import html
import re
from dataclasses import dataclass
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
    "font-size: 11pt; line-height: 1.45; font-family: PTSans, Helvetica, Arial, sans-serif; "
    "color: #1d2a26; margin-bottom: 4pt;"
)
_MONO_P_STYLE = (
    "font-size: 10pt; line-height: 1.4; font-family: Courier, Courier New, monospace; "
    "color: #1d2a26; margin-bottom: 4pt;"
)
_MONO_H_STYLE = (
    "font-size: 11pt; line-height: 1.35; font-family: Courier, Courier New, monospace; "
    "font-weight: bold; color: #1d2a26; margin-bottom: 4pt;"
)
_READABLE_H_STYLE = (
    "font-size: 12pt; line-height: 1.4; font-family: PTSerif-Bold, PTSerif, Georgia, serif; "
    "color: #1d2a26; margin-bottom: 6pt;"
)


def _to_roman_lower(num: int) -> str:
    if num <= 0:
        return ""
    vals = [(40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    result: list[str] = []
    remaining = num
    for value, numeral in vals:
        while remaining >= value:
            result.append(numeral)
            remaining -= value
    return "".join(result)


@dataclass(frozen=True)
class PdfOutlineEntry:
    level: int
    main_index: int
    child_index: int
    title: str

    @property
    def main_label(self) -> str:
        return f"{self.main_index:02d}"

    @property
    def child_label(self) -> str:
        if self.level != 1 or self.child_index < 1:
            return ""
        return f"{_to_roman_lower(self.child_index)}."


def _subsection_labels(outline: list[PdfOutlineEntry]) -> dict[str, str]:
    labels: dict[str, str] = {}
    for entry in outline:
        if entry.level == 1:
            labels[entry.title] = entry.child_label
    return labels


def _main_section_numbers(outline: list[PdfOutlineEntry]) -> dict[str, str]:
    numbers: dict[str, str] = {}
    for entry in outline:
        if entry.level == 0:
            numbers[entry.title] = entry.main_label
    return numbers


def _esc(value: str) -> str:
    return html.escape(value, quote=True)


def _content_block(
    heading: str,
    content: str,
    *,
    label: str = "",
    break_before: bool = False,
    allow_flow: bool = False,
) -> str:
    break_style = " page-break-before: always;" if break_before else ""
    block_class = "content-block-flow" if allow_flow else "content-block"
    heading_text = f"{label} {_esc(heading)}" if label else _esc(heading)
    return f"""
    <div class="{block_class}" style="{break_style}">
      <p class="subsection-heading">{heading_text}</p>
      <div class="section-body-plain">{content}</div>
    </div>
    """


def _main_section_header(title: str, lede: str, *, main_num: str = "") -> str:
    num_prefix = f"{main_num} · " if main_num else ""
    return f"""
    <div class="major-section">
      <p class="tab-heading">{num_prefix}{_esc(title)}</p>
      <div class="section-rule"></div>
      <p class="block-lede">{_esc(lede)}</p>
    </div>
    """


def _section_header(_kicker: str, title: str, lede: str, *, main_num: str = "") -> str:
    return _main_section_header(title, lede, main_num=main_num)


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


def _inline_label(label: str, value: str, *, last: bool = False) -> str:
    last_class = " body-text-last" if last else ""
    return (
        f'<p class="body-text body-text-tight{last_class}">'
        f'<span class="inline-label">{_esc(label)}:</span> {_esc(value)}</p>'
    )


def _render_inline_identifier_line(text: str, *, last: bool = False) -> str:
    if ": " in text:
        label, value = text.split(": ", 1)
        return _inline_label(label, value, last=last)
    last_class = " body-text-last" if last else ""
    return f'<p class="body-text body-text-tight{last_class}">{_esc(text)}</p>'


def _render_keyword_line(items: list[str]) -> str:
    cleaned = [item.strip() for item in items if isinstance(item, str) and item.strip()]
    if not cleaned:
        return ""
    return f'<p class="keyword-line">{", ".join(_esc(item) for item in cleaned)}</p>'


def _render_takeaway_subsection(title: str, items: list[str], *, last: bool = False) -> str:
    if not items:
        return ""
    cleaned = [item.strip() for item in items if isinstance(item, str) and item.strip()]
    if not cleaned:
        return ""
    avg_len = sum(len(item) for item in cleaned) / len(cleaned)
    if avg_len < 40:
        value = ", ".join(cleaned)
    else:
        value = " ".join(cleaned)
    return _inline_label(title, value, last=last)


def _fit_formula_markup(summary: dict[str, str]) -> str:
    return f"""
    <table class="fit-scoring-table" cellpadding="0" cellspacing="0">
      <tr>
        <td class="fit-scoring-overall">
          <p class="score-number">{_esc(summary['combined_fit_score'])}</p>
          <p class="score-label">{_esc(summary['fit_label'])}</p>
        </td>
        <td class="fit-scoring-metrics">
          <table class="fit-scoring-metrics-table" cellpadding="0" cellspacing="0" width="100%">
            <tr>
              <td class="fit-scoring-metric">
                <p class="fit-metric-top"><span>Match Score</span><strong>{_esc(summary['match_score'])}</strong></p>
                <p class="score-caption">{_esc(_FIT_METRIC_SUBTITLES['match_score'])}</p>
              </td>
            </tr>
            <tr>
              <td class="fit-scoring-metric fit-scoring-metric-last">
                <p class="fit-metric-top"><span>Alignment Similarity</span><strong>{_esc(summary['embedding_similarity'])}</strong></p>
                <p class="score-caption">{_esc(_FIT_METRIC_SUBTITLES['alignment'])}</p>
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
    """


def _format_recommendation_item(item: str) -> str:
    match = re.match(r"^([\s\S]+?)\s*\|\s*Why:\s*([\s\S]+)$", item, re.IGNORECASE)
    if not match:
        return f"<li>{_esc(item)}</li>"
    main, why = match.group(1).strip(), match.group(2).strip()
    return (
        f"<li>{_esc(main)}"
        f'<br/><span class="rec-why-line"><em>| Why: {_esc(why)}</em></span></li>'
    )


def _fit_scoring_markup(
    fit: PdfFitScoringView,
    combined_fit_score: str,
    labels: dict[str, str],
) -> str:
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
        f'<p class="body-text body-text-tight">{_esc(fit.guide_body)}</p>',
        label=labels.get(fit.guide_title, ""),
    )

    legend_block = _content_block(
        "Fit Legend",
        f"""
      <p class="body-text body-text-tight">{_esc(fit.legend_summary)}</p>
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
      <p class="body-text body-text-tight body-text-last">{_esc(' '.join(guidance_parts))}</p>
    """,
        label=labels.get("Fit Legend", ""),
    )

    return guide_block + legend_block


def _format_body_paragraphs(body: str) -> str:
    parts = [part.strip() for part in body.split("\n\n") if part.strip()]
    if not parts:
        parts = [body.strip()] if body.strip() else []
    chunks = []
    for index, part in enumerate(parts):
        last_class = " body-text-last" if index == len(parts) - 1 else ""
        chunks.append(f'<p class="body-text body-text-tight{last_class}">{_esc(part)}</p>')
    return "".join(chunks)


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


def _format_plain_document(text: str, *, posting: bool = False, mono: bool = False) -> str:
    cleaned = text.replace("\r\n", "\n").strip()
    if not cleaned:
        return ""
    blocks = [block.strip() for block in re.split(r"\n\s*\n", cleaned) if block.strip()]
    if not blocks:
        blocks = [cleaned]
    return "".join(
        f'<div class="doc-block">{_format_resume_body(block, posting=posting, mono=mono)}</div>'
        for block in blocks
    )


def _format_resume_body(
    body: str,
    *,
    posting: bool = False,
    mono: bool = False,
    paragraph_class: str = "doc-paragraph",
    subheading_class: str = "doc-subheading",
) -> str:
    p_style = _MONO_P_STYLE if mono else _READABLE_P_STYLE
    h_style = _MONO_H_STYLE if mono else _READABLE_H_STYLE
    header_check = _is_posting_subheader if posting else _is_resume_section_header
    lines = body.split("\n")
    chunks: list[str] = []
    bullet_items: list[str] = []
    paragraph_lines: list[str] = []

    def flush_bullets() -> None:
        nonlocal bullet_items
        if bullet_items:
            items = "".join(f'<li style="{p_style}">{_esc(item)}</li>' for item in bullet_items)
            list_class = "bullet-list bullet-list-posting" if posting else "bullet-list bullet-list-compact"
            chunks.append(f'<ul class="{list_class}">{items}</ul>')
            bullet_items = []

    def flush_paragraph() -> None:
        nonlocal paragraph_lines
        if paragraph_lines:
            chunks.append(f'<p style="{p_style}">{_esc(" ".join(paragraph_lines))}</p>')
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
            chunks.append(f'<p style="{h_style}">{_esc(title)}</p>')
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


def _format_structured_document(text: str, *, posting: bool = False, mono: bool = True) -> str:
    cleaned = text.replace("\r\n", "\n").strip()
    if not cleaned:
        return ""

    p_style = _MONO_P_STYLE if mono else _READABLE_P_STYLE
    h_style = _MONO_H_STYLE if mono else _READABLE_H_STYLE
    wrapper_class = "source-prose mono-doc" if mono else "source-prose"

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
            header_html = f'<p style="{h_style}">{_esc(title)}</p>'
        body_html = _format_resume_body("\n".join(current_lines), posting=posting, mono=mono)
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
        return f'<div class="{wrapper_class}" style="{p_style}">{"".join(sections)}</div>'
    return f'<div class="{wrapper_class}" style="{p_style}">{_format_plain_document(cleaned, posting=posting, mono=mono)}</div>'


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
            header_html = f'<p style="{_MONO_H_STYLE}">{_esc(title)}</p>'
        body_html = _format_resume_body(
            "\n".join(current_lines),
            mono=True,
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
        return f'<div class="ats-resume-doc mono-doc" style="{_MONO_P_STYLE}">{"".join(sections)}</div>'
    return f'<div class="ats-resume-doc mono-doc" style="{_MONO_P_STYLE}">{_format_plain_document(cleaned, mono=True)}</div>'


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
    <div class="glance-section">
      <p class="glance-heading">At a Glance</p>
      <p class="glance-subtitle">Your fit snapshot — the headline numbers from this report.</p>
      <table class="glance-table" cellpadding="0" cellspacing="0">{rows}</table>
    </div>
    """


def _build_report_outline(view: PdfReportView, doc: ReportPdfDocument) -> list[PdfOutlineEntry]:
    items: list[PdfOutlineEntry] = []
    main_index = 0
    child_index = 0

    def add_main(title: str) -> None:
        nonlocal main_index, child_index
        main_index += 1
        child_index = 0
        items.append(PdfOutlineEntry(0, main_index, 0, title))

    def add_child(title: str) -> None:
        nonlocal child_index
        child_index += 1
        items.append(PdfOutlineEntry(1, main_index, child_index, title))

    add_main("Fit overview")
    add_child("Fit Overview")
    if view.fit_scoring:
        add_child(view.fit_scoring.guide_title)
        add_child("Fit Legend")
    add_child("Why This Score")
    if view.overview.bio:
        add_child("Overall Assessment")
    add_child("Priority Takeaways")
    if view.overview.recommendation_items:
        add_child("Recommended Next Steps")

    if view.target_role or view.target_role_locked:
        add_main("Target role deep-dive")
        if view.target_role:
            add_child("Role Snapshot")
            if view.target_role.positioning_statement:
                add_child("Positioning Narrative")
            if view.target_role.tailored_tips:
                add_child("Tailored Tips")
            if view.target_role.pivot_plan:
                add_child("4-Week Pivot Plan")
        else:
            add_child("Premium Feature")

    if view.rewrite or view.rewrite_locked:
        add_main("Resume rewrite workspace")
        if view.rewrite:
            if view.rewrite.glance:
                add_child("Resume Scan Review")
            if view.rewrite.deep_dive:
                add_child("Deeper Read")
            if view.rewrite.rewrites:
                add_child("Rewrite Suggestions")
            if view.rewrite.ats_resume_text:
                add_child("ATS-Friendly Resume Draft")
        else:
            add_child("Premium Feature")

    if view.interview or view.interview_locked:
        add_main("Interview preparation")
        if view.interview:
            jd_title = (
                "Chosen Job Description"
                if "chosen" in view.interview.source_label.lower()
                else "Primary Posting"
            )
            add_child(jd_title)
            add_child("Interview Paths")
            if view.interview.tool_prep:
                add_child("Tools to Practice")
            add_child("Personalized For This Role + Your Resume")
            if view.interview.questions_to_ask.jd_specific or view.interview.questions_to_ask.general:
                add_child("Questions to Ask Them")
        else:
            add_child("Premium Feature")

    source = _resolve_source_documents(view, doc)
    if source:
        add_main("Your uploaded materials")
        if source.resume_text:
            add_child("Uploaded resume")
        for index in range(len(source.postings)):
            add_child(f"Job posting {index + 1}")

    return items


def _build_toc_table(outline: list[PdfOutlineEntry]) -> str:
    rows = ""
    first_main = True
    for index, entry in enumerate(outline):
        next_entry = outline[index + 1] if index + 1 < len(outline) else None
        if entry.level == 0:
            name_markup = f'<td class="toc-name-main">{_esc(entry.title)}</td>'
            row_class = "toc-row-main toc-row-main-first" if first_main else "toc-row-main toc-row-main-gap"
            first_main = False
            num_cell = entry.main_label
        else:
            name_markup = (
                f'<td class="toc-name-child">'
                f'<span class="toc-roman">{entry.child_label}</span> '
                f'{_esc(entry.title)}</td>'
            )
            row_class = "toc-row-child"
            if next_entry is None or next_entry.level == 0:
                row_class += " toc-row-child-last"
            num_cell = ""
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


def _build_cover_page(view: PdfReportView) -> str:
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
    """


def _resolve_source_documents(view: PdfReportView, doc: ReportPdfDocument) -> PdfSourceDocuments | None:
    if view.source_documents and (view.source_documents.resume_text or view.source_documents.postings):
        return view.source_documents
    return _build_source_documents(doc)


def _build_overview_tab(view: PdfReportView, labels: dict[str, str], *, main_num: str) -> str:
    overview = view.overview
    bullets_markup = "".join(
        _render_inline_identifier_line(item, last=(index == len(overview.highlight_bullets) - 1))
        for index, item in enumerate(overview.highlight_bullets)
    )

    takeaway_sections = (
        _render_takeaway_subsection("Most Common Tools and Requirements", overview.tool_chips)
        + _render_takeaway_subsection("Where Your Resume Is Strongest", overview.strength_chips)
        + _render_takeaway_subsection(
            "What's Missing or Under-Emphasized",
            overview.gap_chips,
            last=True,
        )
    )

    bio_markup = ""
    if overview.bio:
        bio_markup = _content_block(
            "Overall Assessment",
            _format_body_paragraphs(overview.bio),
            label=labels.get("Overall Assessment", ""),
        )

    fit_markup = (
        _fit_scoring_markup(view.fit_scoring, view.report_summary["combined_fit_score"], labels)
        if view.fit_scoring
        else ""
    )

    takeaways_content = f"""
      {bullets_markup}
      {takeaway_sections}
    """
    takeaways_block = _content_block(
        "Priority Takeaways",
        takeaways_content,
        label=labels.get("Priority Takeaways", ""),
    )

    rec_block = ""
    if overview.recommendation_items:
        rec_items = "".join(_format_recommendation_item(item) for item in overview.recommendation_items)
        rec_block = _content_block(
            "Recommended Next Steps",
            f'<ul class="bullet-list bullet-list-tight">{rec_items}</ul>',
            label=labels.get("Recommended Next Steps", ""),
        )

    fit_overview_block = _content_block(
        "Fit Overview",
        f"""
      {_fit_formula_markup(view.report_summary)}
      <p class="verdict">{_esc(overview.headline_verdict)}</p>
    """,
        label=labels.get("Fit Overview", ""),
    )

    why_block = _content_block(
        "Why This Score",
        f'<p class="body-text body-text-tight body-text-last">{_esc(overview.why_explanation)}</p>',
        label=labels.get("Why This Score", ""),
    )

    return f"""
    <section class="section-page section-page-first">
      {_section_header('Overview Tab', 'Fit overview', 'Your scores, assessment, and priority actions. Later sections add role-specific detail without repeating this context.', main_num=main_num)}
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
    labels: dict[str, str],
    main_num: str,
) -> str:
    unlock_markup = ""
    if hint:
        unlock_markup = (
            f'<p class="unlock-note">Unlock with {_esc(hint.unlock_tier.title())} · '
            f'{hint.credit_cost} credit{"s" if hint.credit_cost != 1 else ""} · {_esc(hint.price_label)}</p>'
        )
    return f"""
    <section class="section-page">
      {_section_header(kicker, title, lede, main_num=main_num)}
      {_content_block(
          "Premium Feature",
          f"""
        <div class="nested-item">
          <p class="body-text-muted">Locked content</p>
          <p class="nested-item-title">{_esc(locked_title)}</p>
          <p class="body-text body-text-tight body-text-last">{_esc(locked_description)}</p>
          {unlock_markup}
        </div>
      """,
          label=labels.get("Premium Feature", ""),
      )}
    </section>
    """


def _role_snapshot_inner(role_view: PdfTargetRoleView) -> str:
    parts: list[str] = []

    if role_view.primary_role:
        parts.append(_inline_label("Identified role family", role_view.primary_role))

    if role_view.target_posting_label:
        score_part = f" · {role_view.target_posting_fit_score} similarity" if role_view.target_posting_fit_score else ""
        parts.append(_inline_label("Target posting", f"{role_view.target_posting_label}{score_part}"))

    if role_view.snapshot_summary:
        parts.append(f'<p class="body-text body-text-tight">{_esc(role_view.snapshot_summary)}</p>')

    if role_view.posting_similarities:
        sim_items = ", ".join(f"{sim.label}: {sim.score}" for sim in role_view.posting_similarities)
        parts.append(_inline_label("Posting similarity scores", sim_items))

    if role_view.strength_chips:
        parts.append(_inline_label("Top strengths", ", ".join(role_view.strength_chips)))

    if role_view.gap_chips:
        parts.append(_inline_label("Top gaps", ", ".join(role_view.gap_chips)))

    if role_view.adjacent_roles:
        parts.append(_inline_label("Top adjacent roles right now", ", ".join(role_view.adjacent_roles), last=True))

    return "".join(parts)


def _build_target_role_tab(view: PdfReportView, labels: dict[str, str], *, main_num: str) -> str:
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
            labels=labels,
            main_num=main_num,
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
            labels=labels,
            main_num=main_num,
        )

    pivot_markup = ""
    if role_view.pivot_plan:
        cards = []
        for index, milestone in enumerate(role_view.pivot_plan, start=1):
            action_items: list[str] = []
            for action in milestone.actions:
                text = action.text if hasattr(action, "text") else str(action)
                sub_points = action.sub_points if hasattr(action, "sub_points") else []
                sub_markup = ""
                if sub_points:
                    sub_items = "".join(f"<li>{_esc(sub_point)}</li>" for sub_point in sub_points)
                    sub_markup = f'<ul class="bullet-list bullet-list-nested">{sub_items}</ul>'
                action_items.append(f"<li>{_esc(text)}{sub_markup}</li>")
            action_markup = "".join(action_items)
            cards.append(
                f"""
                <div class="nested-item">
                  <p class="nested-item-title">{index}. {_esc(milestone.phase)} · {_esc(milestone.timeframe)}</p>
                  <p class="body-text body-text-tight">{_esc(milestone.focus)}</p>
                  {f'<ul class="bullet-list bullet-list-tight">{action_markup}</ul>' if action_markup else ''}
                </div>
                """
            )
        pivot_markup = _content_block(
            "4-Week Pivot Plan",
            "".join(cards),
            label=labels.get("4-Week Pivot Plan", ""),
        )

    tips_markup = ""
    if role_view.tailored_tips:
        tip_cards = []
        for index, tip in enumerate(role_view.tailored_tips, start=1):
            tip_cards.append(
                f"""
                <div class="nested-item">
                  <p class="nested-item-title">{index}. {_esc(tip.get('area', ''))}</p>
                  <p class="body-text body-text-tight">{_esc(tip.get('tip', ''))}</p>
                  {f'<p class="body-text body-text-tight body-text-last"><strong>Proof prompt:</strong> {_esc(tip.get("evidence_prompt", ""))}</p>' if tip.get('evidence_prompt') else ''}
                </div>
                """
            )
        tips_markup = _content_block(
            "Tailored Tips",
            "".join(tip_cards),
            label=labels.get("Tailored Tips", ""),
        )

    positioning_markup = ""
    if role_view.positioning_statement:
        positioning_markup = _content_block(
            "Positioning Narrative",
            _format_body_paragraphs(role_view.positioning_statement),
            label=labels.get("Positioning Narrative", ""),
        )

    snapshot_block = _content_block(
        "Role Snapshot",
        _role_snapshot_inner(role_view),
        label=labels.get("Role Snapshot", ""),
    )

    return f"""
    <section class="section-page">
      {_section_header('Target Role Tab', 'Target role deep-dive', 'Positioning, posting fit, and pivot actions — bio and score context are in Overview.', main_num=main_num)}
      <p class="verdict">{_esc(role_view.verdict)}</p>
      {snapshot_block}
      {positioning_markup}
      {tips_markup}
      {pivot_markup}
    </section>
    """


def _recruiter_glance_markup(glance: PdfRecruiterGlanceView, labels: dict[str, str]) -> str:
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
    <p class="body-text body-text-tight">{_esc(glance.headline)}</p>
    {signals_markup}
    """
    return _content_block(
        "Resume Scan Review",
        content,
        label=labels.get("Resume Scan Review", ""),
    )


def _deep_dive_section_markup(
    section,
    *,
    index: int,
    assessment_label: str,
    fix_label: str,
) -> str:
    return f"""
        <div class="nested-item">
          <p class="nested-item-title">{index}. {_esc(section.title)}</p>
          <p class="body-text body-text-tight"><strong>{_esc(assessment_label)}:</strong> {_esc(section.assessment)}</p>
          <p class="body-text body-text-tight body-text-last"><strong>{_esc(fix_label)}:</strong> {_esc(section.fix)}</p>
        </div>
        """


def _recruiter_deep_dive_markup(deep_dive: PdfRecruiterDeepDive, labels: dict[str, str]) -> str:
    intro = (
        f'<p class="body-text body-text-tight">{_esc(deep_dive.intro)}</p>' if deep_dive.intro else ""
    )

    score_markup = ""
    if deep_dive.score_sections:
        sections = "".join(
            _deep_dive_section_markup(
                section,
                index=index,
                assessment_label="What drives it",
                fix_label="Focus next",
            )
            for index, section in enumerate(deep_dive.score_sections, start=1)
        )
        score_markup = f'<p class="subsection-label">Score breakdown</p>{sections}'

    resume_markup = ""
    if deep_dive.resume_sections:
        sections = "".join(
            _deep_dive_section_markup(
                section,
                index=index,
                assessment_label="Read",
                fix_label="Suggestion",
            )
            for index, section in enumerate(deep_dive.resume_sections, start=1)
        )
        resume_markup = f'<p class="subsection-label">Resume section read</p>{sections}'

    legacy_markup = ""
    if deep_dive.sections:
        legacy_markup = "".join(
            _deep_dive_section_markup(
                section,
                index=index,
                assessment_label="Assessment",
                fix_label="Fix",
            )
            for index, section in enumerate(deep_dive.sections, start=1)
        )

    return _content_block(
        "Deeper Read",
        f"{intro}{score_markup}{resume_markup}{legacy_markup}",
        label=labels.get("Deeper Read", ""),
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
            <div class="nested-item">
              <p class="nested-item-title">{index}. Rewrite suggestion</p>
              <p class="body-text body-text-tight"><span class="rewrite-tag">Current</span> <em>{_esc(before)}</em></p>
              <p class="body-text body-text-tight"><span class="rewrite-tag">Updated</span> {_esc(after)}</p>
              <p class="rewrite-why body-text-last">Why this helps: {_esc(why)}</p>
            </div>
            """
        )
    return "".join(chunks)


def _build_rewrite_tab(view: PdfReportView, labels: dict[str, str], *, main_num: str) -> str:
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
            labels=labels,
            main_num=main_num,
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
            labels=labels,
            main_num=main_num,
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
            labels=labels,
            main_num=main_num,
        )

    glance_markup = _recruiter_glance_markup(rewrite.glance, labels) if rewrite.glance else ""
    deep_dive_markup = _recruiter_deep_dive_markup(rewrite.deep_dive, labels) if rewrite.deep_dive else ""

    rewrites_markup = ""
    if rewrite.rewrites:
        rewrites_markup = _content_block(
            "Rewrite Suggestions",
            _rewrite_entries_markup(rewrite.rewrites),
            label=labels.get("Rewrite Suggestions", ""),
        )

    ats_markup = ""
    if rewrite.ats_resume_text:
        notes = "".join(f"<li>{_esc(note)}</li>" for note in rewrite.formatting_notes)
        notes_block = f'<ul class="bullet-list bullet-list-tight">{notes}</ul>' if notes else ""
        keywords_block = ""
        if rewrite.keywords_added:
            keywords_block = f'<p class="body-text body-text-tight"><strong>Keywords to surface explicitly:</strong> {_esc(", ".join(rewrite.keywords_added))}</p>'
        ats_markup = _content_block(
            "ATS-Friendly Resume Draft",
            f"""
          <p class="body-text body-text-tight">Generated from your uploaded resume, premium rewrites, and posting keyword gaps.</p>
          {notes_block}
          {keywords_block}
          {_format_ats_resume(rewrite.ats_resume_text)}
        """,
            label=labels.get("ATS-Friendly Resume Draft", ""),
            allow_flow=True,
        )

    return f"""
    <section class="section-page">
      {_section_header('Rewrite Tab', 'Resume rewrite workspace', 'Recruiter diagnostics, bullet rewrites, and ATS-ready draft.', main_num=main_num)}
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
      <p class="path-title">{_esc(title)}</p>
      <ul class="bullet-list bullet-list-tight">{list_markup}</ul>
    </div>
    """


def _tool_prep_markup(interview: PdfInterviewView) -> str:
    if not interview.tool_prep:
        return ""
    cards = []
    for item in interview.tool_prep:
        ideas = "".join(f"<li>{_esc(idea)}</li>" for idea in item.practice_ideas)
        status = (
            f'<span class="tool-status"> · {_esc(item.status_label)}</span>'
            if item.status_label
            else ""
        )
        cards.append(
            f"""
            <div class="nested-item">
              <p class="nested-item-title">{_esc(item.tool)}{status}</p>
              {f'<ul class="bullet-list bullet-list-tight">{ideas}</ul>' if ideas else ''}
            </div>
            """
        )
    return "".join(cards)


def _questions_to_ask_markup(interview: PdfInterviewView) -> str:
    qta = interview.questions_to_ask
    return (
        _interview_question_block("Questions for this role", qta.jd_specific)
        + _interview_question_block("General questions", qta.general)
    )


def _build_interview_tab(view: PdfReportView, labels: dict[str, str], *, main_num: str) -> str:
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
            labels=labels,
            main_num=main_num,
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
            labels=labels,
            main_num=main_num,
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
      <p class="body-text-muted">Based on your primary posting for this report.</p>
      <p class="path-title">{_esc(interview.role_title)}</p>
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
            label=labels.get(jd_title, ""),
        )

    paths_content = f"""
      <p class="body-text body-text-tight">Rehearse both domain-depth and behavioral questions tailored to this role and your resume.</p>
      {paths_markup}
    """
    paths_block = _content_block(
        "Interview Paths",
        paths_content,
        label=labels.get("Interview Paths", ""),
    )

    tool_prep_block = ""
    tool_prep_content = _tool_prep_markup(interview)
    if tool_prep_content:
        tool_prep_block = _content_block(
            "Tools to Practice",
            f'<p class="body-text body-text-tight">Practice ideas for tools mentioned in the job description.</p>{tool_prep_content}',
            label=labels.get("Tools to Practice", ""),
        )

    personalized_block = _content_block(
        "Personalized For This Role + Your Resume",
        personalized_markup,
        label=labels.get("Personalized For This Role + Your Resume", ""),
    )

    questions_block = ""
    questions_content = _questions_to_ask_markup(interview)
    if questions_content:
        questions_block = _content_block(
            "Questions to Ask Them",
            questions_content,
            label=labels.get("Questions to Ask Them", ""),
        )

    return f"""
    <section class="section-page">
      {_section_header('Interview Prep Tab', 'Interview preparation', 'Technical and behavioral paths personalized to your chosen posting and resume.', main_num=main_num)}
      <p class="verdict">{_esc(interview.verdict)}</p>
      {jd_markup}
      {paths_block}
      {tool_prep_block}
      {personalized_block}
      {questions_block}
    </section>
    """


def _build_source_documents_tab(
    view: PdfReportView,
    source: PdfSourceDocuments,
    labels: dict[str, str],
    *,
    main_num: str,
) -> str:
    resume_markup = ""
    if source.resume_text:
        resume_label = labels.get("Uploaded resume", "")
        resume_markup = f"""
        <div class="source-block source-block-first">
          <p class="subsection-heading">{f"{resume_label} " if resume_label else ""}Uploaded resume</p>
          {_format_structured_document(source.resume_text)}
        </div>
        """

    postings_markup = ""
    for index, posting in enumerate(source.postings):
        target_note = " (target posting)" if source.target_posting_index == index else ""
        posting_title = f"Job posting {index + 1}"
        label = labels.get(posting_title, "")
        postings_markup += f"""
        <div class="source-block">
          <p class="subsection-heading">{f"{label} " if label else ""}{posting_title}{target_note}</p>
          {_format_structured_document(posting, posting=True)}
        </div>
        """

    if not resume_markup and not postings_markup:
        return ""

    source_content = resume_markup + postings_markup
    return f"""
    <section class="section-page">
      {_section_header('Source Documents Tab', 'Your uploaded materials', 'Original resume and job postings analyzed for this report.', main_num=main_num)}
      {source_content}
    </section>
    """


def build_merged_report_pdf_html(doc: ReportPdfDocument) -> str:
    """Render the full multi-tab PDF HTML document from a de-duplicated PDF view."""
    view = transform_report_for_pdf(doc)
    source_documents = _resolve_source_documents(view, doc)
    outline = _build_report_outline(view, doc)
    labels = _subsection_labels(outline)
    main_nums = _main_section_numbers(outline)

    content_sections = [
        _build_overview_tab(view, labels, main_num=main_nums.get("Fit overview", "01")),
        _build_target_role_tab(view, labels, main_num=main_nums.get("Target role deep-dive", "02")),
        _build_rewrite_tab(view, labels, main_num=main_nums.get("Resume rewrite workspace", "03")),
        _build_interview_tab(view, labels, main_num=main_nums.get("Interview preparation", "04")),
    ]
    if source_documents:
        content_sections.append(
            _build_source_documents_tab(
                view,
                source_documents,
                labels,
                main_num=main_nums.get("Your uploaded materials", "05"),
            )
        )

    cover_html = _build_cover_page(view)
    toc_html = _build_toc_table(outline)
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
  <div class="toc-sheet">{toc_html}</div>
  <div class="content-sheet">{content_html}</div>
</body>
</html>"""
