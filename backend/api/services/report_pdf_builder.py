"""Build tier-aware PDF HTML from validated structured report payloads."""

from __future__ import annotations

import base64
import html
import re
from pathlib import Path

from api.schemas.report_pdf import ReportPdfDocument, ReportPdfRewriteEntry, ReportPdfUnlockHint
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


# Site palette (--ink, --sage-strong from global.css). PDF uses white page + dotted metric cards.
PDF_STYLES = """
@page {
  size: letter;
  margin: 0.65in;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  color: #1d2a26;
  font-family: Helvetica, Arial, sans-serif;
  font-size: 10pt;
  line-height: 1.68;
  background: #ffffff;
}
h1, h2, h3, h4 {
  font-family: Georgia, 'Times New Roman', serif;
  font-weight: 600;
  letter-spacing: -0.02em;
  color: #1d2a26;
}
h5, p, ul, ol, pre { margin: 0; }
.cover-page {
  min-height: 9in;
  page-break-after: always;
  background: #ffffff;
}
.cover-header {
  display: table;
  width: 100%;
  margin-bottom: 56px;
}
.cover-header-spacer {
  display: table-cell;
  width: 50%;
}
.cover-header-logo {
  display: table-cell;
  width: 50%;
  text-align: right;
  vertical-align: top;
}
.cover-logo {
  width: 168px;
  height: auto;
}
.cover-body {
  padding-top: 12px;
}
.cover-page h1 {
  font-size: 34pt;
  font-weight: 600;
  margin-bottom: 28px;
}
.cover-meta {
  font-size: 9.5pt;
  line-height: 1.75;
  color: #5e6a66;
  font-weight: 400;
}
.cover-meta p { margin-bottom: 5px; }
.cover-meta strong {
  font-weight: 500;
  color: #5e6a66;
}
.toc-page {
  page-break-after: always;
  padding-top: 8px;
}
.toc-title {
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 20pt;
  font-weight: 600;
  margin-bottom: 28px;
  color: #1d2a26;
}
.toc-list {
  list-style: none;
  padding: 0;
  margin: 0;
  counter-reset: toc;
}
.toc-list li {
  position: relative;
  padding-left: 32px;
  margin-bottom: 18px;
  font-size: 10.5pt;
  line-height: 1.65;
  color: #1d2a26;
}
.toc-list li::before {
  counter-increment: toc;
  content: counter(toc, decimal-leading-zero);
  position: absolute;
  left: 0;
  top: 0;
  font-size: 8.5pt;
  letter-spacing: 0.06em;
  color: #9aada8;
  font-family: Helvetica, Arial, sans-serif;
}
.running-meta {
  margin: 0 0 18px;
  padding-bottom: 10px;
  border-bottom: 1px solid #e0dace;
  font-size: 8pt;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: #9aada8;
  font-family: Helvetica, Arial, sans-serif;
  font-weight: 400;
}
.section-page {
  page-break-before: always;
  break-before: page;
  padding-top: 8px;
}
.major-section-head {
  page-break-after: avoid;
  break-after: avoid;
  margin-bottom: 20px;
}
.section-kicker {
  font-size: 7.5pt;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: #5d7767;
  font-weight: 600;
  margin-bottom: 6px;
  font-family: Helvetica, Arial, sans-serif;
}
.section-title {
  font-size: 22pt;
  font-weight: 600;
  margin-bottom: 8px;
  color: #1d2a26;
}
.section-lede {
  font-size: 9.5pt;
  color: #5e6a66;
  margin-bottom: 0;
  line-height: 1.7;
  font-family: Helvetica, Arial, sans-serif;
  font-weight: 400;
}
.section-spacer { height: 28px; }
.section-spacer--sm { height: 18px; }
hr.divider-hairline {
  border: 0;
  border-top: 1px solid #e0dace;
  margin: 28px 0;
}
.verdict {
  font-size: 10.5pt;
  font-weight: 600;
  line-height: 1.65;
  margin-bottom: 18px;
  color: #1d2a26;
  font-family: Helvetica, Arial, sans-serif;
}
.subsection-title {
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 12pt;
  font-weight: 600;
  margin: 22px 0 10px;
  color: #1d2a26;
}
.subsection-title:first-child { margin-top: 0; }
.subsection-label {
  font-size: 7.5pt;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: #5d7767;
  font-weight: 600;
  margin-bottom: 8px;
  font-family: Helvetica, Arial, sans-serif;
}
.body-text {
  font-size: 10pt;
  line-height: 1.7;
  color: #1d2a26;
  margin-bottom: 10px;
  font-family: Helvetica, Arial, sans-serif;
}
.body-text:last-child { margin-bottom: 0; }
.bullet-list {
  margin: 8px 0 16px;
  padding-left: 18px;
  font-family: Helvetica, Arial, sans-serif;
}
.bullet-list li { margin-bottom: 7px; line-height: 1.65; }
.bullet-list--compact li { margin-bottom: 5px; }
.bullet-list--posting {
  margin: 4px 0 10px;
}
.bullet-list--posting li {
  margin-bottom: 2px;
  line-height: 1.42;
}
.chip-list {
  list-style: none;
  padding: 0;
  margin: 0 0 16px;
}
.chip-list li {
  display: inline-block;
  margin: 0 8px 8px 0;
  padding: 5px 12px;
  border: 1px solid #e0dace;
  border-radius: 999px;
  font-size: 9pt;
  color: #1d2a26;
  line-height: 1.3;
  background: rgba(255, 252, 246, 0.9);
  font-family: Helvetica, Arial, sans-serif;
}
.takeaway-block { margin-bottom: 18px; }
.takeaway-block:last-child { margin-bottom: 0; }
.fit-formula {
  display: table;
  width: 100%;
  margin: 0 0 24px;
  table-layout: fixed;
}
.fit-formula-item {
  display: table-cell;
  vertical-align: middle;
  padding: 0 8px;
}
.fit-formula-item--emphasis {
  width: 34%;
}
.fit-formula-item--metric {
  width: 26%;
}
.fit-formula-op {
  display: table-cell;
  width: 4%;
  text-align: center;
  vertical-align: middle;
  font-size: 13pt;
  font-weight: 500;
  color: #b2c9ba;
  font-family: Helvetica, Arial, sans-serif;
}
.metric-card {
  padding: 16px 12px;
  border: 2px dotted #7d9587;
  border-radius: 18px;
  background: rgba(255, 252, 246, 0.95);
  text-align: center;
}
.metric-card--emphasis {
  border-color: #5d7767;
  background: rgba(178, 201, 186, 0.32);
}
.fit-formula-table {
  display: none;
}
.metric-cell {
  display: none;
}
.fit-emphasis {
  display: none;
}
.fit-operator {
  display: none;
}
.metric-value {
  margin-top: 6px;
  font-size: 20pt;
  font-weight: 600;
  line-height: 1.1;
  font-family: Georgia, 'Times New Roman', serif;
  color: #1d2a26;
}
.metric-value--emphasis {
  font-size: 22pt;
  letter-spacing: 0.02em;
}
.metric-value--combined {
  margin-top: 8px;
  font-size: 17pt;
  color: #5d7767;
}
.fit-band-table {
  width: 100%;
  border-collapse: collapse;
  margin: 14px 0 18px;
  font-size: 9pt;
  font-family: Helvetica, Arial, sans-serif;
}
.fit-band-table th,
.fit-band-table td {
  border: 1px solid #e0dace;
  padding: 9px 10px;
  text-align: left;
  vertical-align: top;
}
.fit-band-table th {
  background: rgba(255, 252, 246, 0.95);
  font-weight: 600;
  color: #5d7767;
  font-size: 8pt;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.fit-band-table tr.active td {
  background: rgba(178, 201, 186, 0.18);
}
.fit-tracks { margin: 12px 0 16px; }
.fit-track-row {
  margin-bottom: 6px;
  font-size: 9.5pt;
  color: #5e6a66;
}
.recruiter-score strong {
  font-size: 22pt;
  margin-right: 8px;
  font-family: Georgia, 'Times New Roman', serif;
  font-weight: 600;
}
.signal-grid { margin-top: 12px; }
.signal-item { margin-bottom: 14px; }
.signal-item:last-child { margin-bottom: 0; }
.signal-top {
  display: flex;
  justify-content: space-between;
  font-weight: 600;
  margin-bottom: 4px;
  font-family: Helvetica, Arial, sans-serif;
}
.deep-dive-item { margin-top: 16px; }
.deep-dive-item:first-of-type { margin-top: 12px; }
.deep-dive-item h4 {
  font-size: 10.5pt;
  font-weight: 600;
  margin-bottom: 6px;
}
.rewrite-item { margin-bottom: 18px; }
.rewrite-item:last-child { margin-bottom: 0; }
.rewrite-tag {
  display: inline-block;
  margin-right: 6px;
  font-size: 7.5pt;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  font-weight: 600;
  color: #5d7767;
  font-family: Helvetica, Arial, sans-serif;
}
.rewrite-why {
  margin-top: 6px;
  font-size: 9.5pt;
  color: #5e6a66;
  line-height: 1.65;
}
.pivot-item { margin-bottom: 20px; }
.pivot-item:last-child { margin-bottom: 0; }
.tip-item { margin-bottom: 18px; }
.tip-item:last-child { margin-bottom: 0; }
.role-family {
  font-size: 13pt;
  font-weight: 600;
  margin: 4px 0 10px;
  font-family: Georgia, 'Times New Roman', serif;
}
.interview-path { margin-top: 16px; }
.interview-path:first-child { margin-top: 0; }
.interview-path h4 {
  font-size: 10.5pt;
  font-weight: 600;
  margin-bottom: 8px;
}
.jd-role {
  font-size: 14pt;
  font-weight: 600;
  margin-bottom: 10px;
  font-family: Georgia, 'Times New Roman', serif;
}
.source-block {
  margin-top: 28px;
  padding-top: 24px;
  border-top: 1px solid #e0dace;
}
.source-block:first-of-type {
  margin-top: 0;
  padding-top: 0;
  border-top: none;
}
.source-block h4 {
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 13pt;
  font-weight: 600;
  margin-bottom: 14px;
  color: #1d2a26;
}
.source-block--target h4::after {
  content: " (target posting)";
  font-weight: 400;
  font-size: 9pt;
  color: #5d7767;
  font-family: Helvetica, Arial, sans-serif;
}
.source-prose {
  font-size: 9.5pt;
  line-height: 1.7;
  color: #1d2a26;
  font-family: Helvetica, Arial, sans-serif;
}
.doc-section { margin-bottom: 22px; }
.doc-section:last-child { margin-bottom: 0; }
.doc-block { margin-bottom: 16px; }
.doc-block:last-child { margin-bottom: 0; }
.doc-section-title {
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 11pt;
  font-weight: 600;
  margin-bottom: 10px;
  color: #1d2a26;
}
.doc-subheading {
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 10.5pt;
  font-weight: 600;
  margin: 14px 0 8px;
  color: #1d2a26;
}
.doc-paragraph {
  font-size: 9.5pt;
  line-height: 1.7;
  margin-bottom: 12px;
  color: #1d2a26;
}
.doc-paragraph:last-child { margin-bottom: 0; }
.ats-resume-doc { margin-top: 12px; }
.ats-section { margin-bottom: 22px; }
.ats-section:last-child { margin-bottom: 0; }
.ats-section h4 {
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 11pt;
  font-weight: 600;
  margin-bottom: 10px;
  color: #1d2a26;
}
.locked-block {
  margin-top: 12px;
  padding: 16px;
  border: 1px dashed #e0dace;
  border-radius: 12px;
  background: rgba(255, 252, 246, 0.7);
}
.unlock-note {
  margin-top: 8px;
  font-weight: 500;
  font-size: 9.5pt;
  color: #5e6a66;
}
.doc-footer {
  margin-top: 32px;
  padding-top: 12px;
  border-top: 1px solid #e0dace;
  font-size: 8pt;
  color: #9aada8;
  text-align: center;
  font-family: Helvetica, Arial, sans-serif;
}
"""


def _esc(value: str) -> str:
    return html.escape(value, quote=True)


def _section_header(kicker: str, title: str, lede: str) -> str:
    return f"""
    <div class="major-section-head">
      <p class="section-kicker">{_esc(kicker)}</p>
      <h2 class="section-title">{_esc(title)}</h2>
      <p class="section-lede">{_esc(lede)}</p>
    </div>
    """


def _divider(light: bool = False) -> str:
    if light:
        return '<hr class="divider-hairline" />'
    return '<div class="section-spacer"></div>'


def _running_meta(view: PdfReportView) -> str:
    return (
        f'<p class="running-meta">Revue Report · {_esc(view.job_id)} · '
        f'{_esc(view.status_label)} · {_esc(view.report_tier)} tier</p>'
    )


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
    inner = "".join(f"<li>{_esc(item)}</li>" for item in cleaned)
    return f'<ul class="chip-list">{inner}</ul>'


def _render_takeaway_subsection(title: str, items: list[str]) -> str:
    if not items:
        return ""
    return f"""
    <div class="takeaway-block">
      <h4 class="subsection-title">{_esc(title)}</h4>
      {_render_chip_list(items)}
    </div>
    """


def _fit_formula_markup(summary: dict[str, str]) -> str:
    return f"""
    <div class="fit-formula">
      <div class="fit-formula-item fit-formula-item--metric">
        <div class="metric-card">
          <p class="subsection-label">1. Match Score</p>
          <p class="metric-value">{_esc(summary['match_score'])}</p>
        </div>
      </div>
      <div class="fit-formula-op">+</div>
      <div class="fit-formula-item fit-formula-item--metric">
        <div class="metric-card">
          <p class="subsection-label">2. Alignment Similarity</p>
          <p class="metric-value">{_esc(summary['embedding_similarity'])}</p>
        </div>
      </div>
      <div class="fit-formula-op">=</div>
      <div class="fit-formula-item fit-formula-item--emphasis">
        <div class="metric-card metric-card--emphasis">
          <p class="subsection-label">3. Fit Level</p>
          <p class="metric-value metric-value--emphasis">{_esc(summary['fit_label'])}</p>
          <p class="metric-value metric-value--combined">{_esc(summary['combined_fit_score'])}</p>
        </div>
      </div>
    </div>
    """


def _fit_scoring_markup(fit: PdfFitScoringView, combined_fit_score: str) -> str:
    band_rows = ""
    for band in fit.fit_bands:
        active = ' class="active"' if band.is_active else ""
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

    return f"""
    {_divider()}
    <h3 class="subsection-title">{_esc(fit.guide_title)}</h3>
    <p class="body-text">{_esc(fit.guide_body)}</p>
    {_divider(True)}
    <h3 class="subsection-title">Fit Legend</h3>
    <p class="body-text">{_esc(fit.legend_summary)}</p>
    <div class="fit-tracks">
      <p class="fit-track-row"><strong>Keyword Track:</strong> {_esc(fit.match_band_label)} · {_esc(fit.match_band_score)}</p>
      <p class="fit-track-row"><strong>Alignment Track:</strong> {_esc(fit.embedding_band_label)} · {_esc(fit.embedding_band_score)}</p>
    </div>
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
    """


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


def _format_resume_body(body: str, *, posting: bool = False) -> str:
    header_check = _is_posting_subheader if posting else _is_resume_section_header
    lines = body.split("\n")
    chunks: list[str] = []
    bullet_items: list[str] = []
    paragraph_lines: list[str] = []

    def flush_bullets() -> None:
        nonlocal bullet_items
        if bullet_items:
            items = "".join(f"<li>{_esc(item)}</li>" for item in bullet_items)
            list_class = "bullet-list bullet-list--posting" if posting else "bullet-list bullet-list--compact"
            chunks.append(f'<ul class="{list_class}">{items}</ul>')
            bullet_items = []

    def flush_paragraph() -> None:
        nonlocal paragraph_lines
        if paragraph_lines:
            chunks.append(f'<p class="doc-paragraph">{_esc(" ".join(paragraph_lines))}</p>')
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
            chunks.append(f'<p class="doc-subheading">{_esc(title)}</p>')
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
            header_html = f'<h4 class="doc-section-title">{_esc(title)}</h4>'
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
        return f'<div class="source-prose">{"".join(sections)}</div>'
    return f'<div class="source-prose">{_format_plain_document(cleaned, posting=posting)}</div>'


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
            header_html = f"<h4>{_esc(title)}</h4>"
        body_html = _format_resume_body("\n".join(current_lines))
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
        return f'<div class="ats-resume-doc">{"".join(sections)}</div>'
    return f'<div class="ats-resume-doc">{_format_plain_document(cleaned)}</div>'


def _build_cover_page(view: PdfReportView) -> str:
    role_line = ""
    if view.target_role and view.target_role.primary_role:
        role_line = f"<p><strong>Role family:</strong> {_esc(view.target_role.primary_role)}</p>"
    elif view.overview.headline_verdict:
        role_line = f"<p><strong>Summary:</strong> {_esc(view.overview.headline_verdict)}</p>"

    logo_uri = _logo_data_uri()
    logo_markup = (
        f'<img class="cover-logo" src="{logo_uri}" alt="Revue" />' if logo_uri else ""
    )

    return f"""
    <section class="cover-page">
      <div class="cover-header">
        <div class="cover-header-spacer"></div>
        <div class="cover-header-logo">{logo_markup}</div>
      </div>
      <div class="cover-body">
        <h1>Revue Report</h1>
        <div class="cover-meta">
          <p><strong>Report ID:</strong> {_esc(view.job_id)}</p>
          <p><strong>Status:</strong> {_esc(view.status_label)}</p>
          <p><strong>Report tier:</strong> {_esc(view.report_tier)}</p>
          {role_line}
        </div>
      </div>
    </section>
    """


def _resolve_source_documents(view: PdfReportView, doc: ReportPdfDocument) -> PdfSourceDocuments | None:
    if view.source_documents and (view.source_documents.resume_text or view.source_documents.postings):
        return view.source_documents
    return _build_source_documents(doc)


def _build_table_of_contents(view: PdfReportView, doc: ReportPdfDocument) -> str:
    entries: list[str] = ["Fit overview"]
    if view.target_role or view.target_role_locked:
        entries.append("Target role deep-dive")
    if view.rewrite or view.rewrite_locked:
        entries.append("Resume rewrite workspace")
    if view.interview or view.interview_locked:
        entries.append("Interview preparation")
    if _resolve_source_documents(view, doc):
        entries.append("Your uploaded materials")

    items = "".join(f"<li>{_esc(title)}</li>" for title in entries)
    return f"""
    <section class="toc-page">
      <h2 class="toc-title">Table of Contents</h2>
      <ol class="toc-list">{items}</ol>
    </section>
    """


def _build_overview_tab(view: PdfReportView) -> str:
    overview = view.overview
    bullets_markup = "".join(f"<li>{_esc(item)}</li>" for item in overview.highlight_bullets)

    takeaway_sections = (
        _render_takeaway_subsection("Most Common Tools and Requirements", overview.tool_chips)
        + _render_takeaway_subsection("Where Your Resume Is Strongest", overview.strength_chips)
        + _render_takeaway_subsection("What's Missing or Under-Emphasized", overview.gap_chips)
    )

    rec_markup = ""
    if overview.recommendation_items:
        rec_items = "".join(f"<li>{_esc(item)}</li>" for item in overview.recommendation_items)
        rec_markup = f"""
        <h3 class="subsection-title">Recommended next steps</h3>
        <ul class="bullet-list">{rec_items}</ul>
        """

    bio_markup = ""
    if overview.bio:
        bio_markup = f"""
        {_divider()}
        <h3 class="subsection-title">Overall Assessment</h3>
        {_format_body_paragraphs(overview.bio)}
        """

    fit_markup = _fit_scoring_markup(view.fit_scoring, view.report_summary["combined_fit_score"]) if view.fit_scoring else ""

    return f"""
    <section class="section-page">
      {_running_meta(view)}
      {_section_header('Overview', 'Fit overview', 'Your scores, assessment, and priority actions. Later sections add role-specific detail without repeating this context.')}
      <p class="verdict">{_esc(overview.headline_verdict)}</p>
      {_fit_formula_markup(view.report_summary)}
      {fit_markup}
      <h3 class="subsection-title">Why this score</h3>
      <p class="body-text">{_esc(overview.why_explanation)}</p>
      {bio_markup}
      {_divider()}
      <h3 class="subsection-title">Priority takeaways</h3>
      <ul class="bullet-list">{bullets_markup}</ul>
      {takeaway_sections}
      {rec_markup}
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
      {_running_meta(view)}
      {_section_header(kicker, title, lede)}
      <div class="locked-block">
        <p class="subsection-label">Premium feature</p>
        <h3 class="subsection-title">{_esc(locked_title)}</h3>
        <p class="body-text">{_esc(locked_description)}</p>
        {unlock_markup}
      </div>
    </section>
    """


def _role_snapshot_markup(role_view: PdfTargetRoleView) -> str:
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
    <h3 class="subsection-title">Role snapshot</h3>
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
        for milestone in role_view.pivot_plan:
            action_markup = "".join(f"<li>{_esc(action)}</li>" for action in milestone.actions)
            cards.append(
                f"""
                <div class="pivot-item">
                  <p class="body-text"><strong>{_esc(milestone.phase)}</strong> · {_esc(milestone.timeframe)}</p>
                  <p class="body-text">{_esc(milestone.focus)}</p>
                  {f'<ul class="bullet-list bullet-list--compact">{action_markup}</ul>' if action_markup else ''}
                </div>
                """
            )
        pivot_markup = f'{_divider()}<h3 class="subsection-title">4-week pivot plan</h3>{"".join(cards)}'

    tips_markup = ""
    if role_view.tailored_tips:
        tip_cards = []
        for tip in role_view.tailored_tips:
            tip_cards.append(
                f"""
                <div class="tip-item">
                  <p class="subsection-label">{_esc(tip.get('area', ''))}</p>
                  <p class="body-text">{_esc(tip.get('tip', ''))}</p>
                  {f'<p class="body-text"><strong>Proof prompt:</strong> {_esc(tip.get("evidence_prompt", ""))}</p>' if tip.get('evidence_prompt') else ''}
                </div>
                """
            )
        tips_markup = f'{_divider()}<h3 class="subsection-title">Tailored tips</h3>{"".join(tip_cards)}'

    positioning_markup = ""
    if role_view.positioning_statement:
        positioning_markup = f"""
        {_divider()}
        <h3 class="subsection-title">Positioning narrative</h3>
        {_format_body_paragraphs(role_view.positioning_statement)}
        """

    return f"""
    <section class="section-page">
      {_running_meta(view)}
      {_section_header('Target Role', 'Target role deep-dive', 'Positioning, posting fit, and pivot actions — bio and score context are in Overview.')}
      <p class="verdict">{_esc(role_view.verdict)}</p>
      {_divider()}
      {_role_snapshot_markup(role_view)}
      {positioning_markup}
      {pivot_markup}
      {tips_markup}
    </section>
    """


def _recruiter_glance_markup(glance: PdfRecruiterGlanceView) -> str:
    signals_markup = ""
    if glance.signals:
        signal_items = []
        for signal in glance.signals:
            signal_items.append(
                f"""
                <div class="signal-item">
                  <div class="signal-top">
                    <span>{_esc(signal.label)}</span>
                    <strong>{_esc(signal.score)}</strong>
                  </div>
                  <p class="body-text">{_esc(signal.note)}</p>
                </div>
                """
            )
        signals_markup = f'<div class="signal-grid">{"".join(signal_items)}</div>'

    return f"""
    {_divider()}
    <h3 class="subsection-title">Recruiter glance review</h3>
    <p class="recruiter-score"><strong>{_esc(glance.overall)}</strong> <span>{_esc(glance.label)}</span></p>
    <p class="body-text">{_esc(glance.headline)}</p>
    {signals_markup}
    """


def _recruiter_deep_dive_markup(deep_dive: PdfRecruiterDeepDive) -> str:
    sections_markup = ""
    for section in deep_dive.sections:
        sections_markup += f"""
        <div class="deep-dive-item">
          <h4>{_esc(section.title)}</h4>
          <p class="body-text"><strong>Assessment:</strong> {_esc(section.assessment)}</p>
          <p class="body-text"><strong>Fix:</strong> {_esc(section.fix)}</p>
        </div>
        """
    summary = f'<p class="body-text">{_esc(deep_dive.summary)}</p>' if deep_dive.summary else ""
    return f"""
    {_divider(True)}
    <h3 class="subsection-title">Deeper recruiter read</h3>
    {summary}
    {sections_markup}
    """


def _rewrite_entries_markup(rewrites: list) -> str:
    chunks = []
    for rewrite in rewrites:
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
            <div class="rewrite-item">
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
        rewrites_markup = f"""
      {_divider()}
      <h3 class="subsection-title">Rewrite suggestions</h3>
      {_rewrite_entries_markup(rewrite.rewrites)}
      """

    ats_markup = ""
    if rewrite.ats_resume_text:
        notes = "".join(f"<li>{_esc(note)}</li>" for note in rewrite.formatting_notes)
        notes_block = f'<ul class="bullet-list bullet-list--compact">{notes}</ul>' if notes else ""
        keywords_block = ""
        if rewrite.keywords_added:
            keywords_block = f'<p class="body-text"><strong>Keywords to surface explicitly:</strong> {_esc(", ".join(rewrite.keywords_added))}</p>'
        ats_markup = f"""
        {_divider()}
        <h3 class="subsection-title">ATS-friendly resume draft</h3>
        <p class="body-text">Generated from your uploaded resume, premium rewrites, and posting keyword gaps.</p>
        {notes_block}
        {keywords_block}
        {_format_ats_resume(rewrite.ats_resume_text)}
        """

    return f"""
    <section class="section-page">
      {_running_meta(view)}
      {_section_header('Rewrite', 'Resume rewrite workspace', 'Recruiter diagnostics, bullet rewrites, and ATS-ready draft.')}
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
      <ul class="bullet-list bullet-list--compact">{list_markup}</ul>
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

    jd_markup = _format_structured_document(interview.jd_preview) if interview.jd_preview else ""

    return f"""
    <section class="section-page">
      {_running_meta(view)}
      {_section_header('Interview Prep', 'Interview preparation', 'Technical and behavioral paths personalized to your chosen posting and resume.')}
      <p class="verdict">{_esc(interview.verdict)}</p>
      {_divider()}
      <p class="subsection-label">{_esc(interview.source_label)}</p>
      <p class="jd-role">{_esc(interview.role_title)}</p>
      {jd_markup}
      {_divider()}
      <h3 class="subsection-title">Interview paths</h3>
      <p class="body-text">Rehearse both domain-depth and behavioral questions tailored to this role and your resume.</p>
      {paths_markup}
      {_divider()}
      <h3 class="subsection-title">Personalized for this role + your resume</h3>
      {personalized_markup}
    </section>
    """


def _build_source_documents_tab(view: PdfReportView, source: PdfSourceDocuments) -> str:
    resume_markup = ""
    if source.resume_text:
        resume_markup = f"""
        <div class="source-block">
          <h4>Uploaded resume</h4>
          {_format_structured_document(source.resume_text)}
        </div>
        """

    postings_markup = ""
    for index, posting in enumerate(source.postings):
        is_target = source.target_posting_index == index
        css_class = "source-block source-block--target" if is_target else "source-block"
        postings_markup += f"""
        <div class="{css_class}">
          <h4>Job posting {index + 1}</h4>
          {_format_structured_document(posting, posting=True)}
        </div>
        """

    if not resume_markup and not postings_markup:
        return ""

    return f"""
    <section class="section-page">
      {_running_meta(view)}
      {_section_header('Source Documents', 'Your uploaded materials', 'Original resume and job postings analyzed for this report.')}
      {resume_markup}
      {postings_markup}
    </section>
    """


def build_merged_report_pdf_html(doc: ReportPdfDocument) -> str:
    """Render the full multi-tab PDF HTML document from a de-duplicated PDF view."""
    view = transform_report_for_pdf(doc)
    source_documents = _resolve_source_documents(view, doc)
    body_sections = [
        _build_cover_page(view),
        _build_table_of_contents(view, doc),
        _build_overview_tab(view),
        _build_target_role_tab(view),
        _build_rewrite_tab(view),
        _build_interview_tab(view),
    ]
    if source_documents:
        body_sections.append(_build_source_documents_tab(view, source_documents))

    return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>Revue Report — {_esc(view.job_id)}</title>
  <style>{PDF_STYLES}</style>
</head>
<body>
  {''.join(section for section in body_sections if section)}
  <p class="doc-footer">Generated by Revue.ai</p>
</body>
</html>"""
