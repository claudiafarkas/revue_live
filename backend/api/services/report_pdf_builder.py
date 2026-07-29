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

PDF_STYLES = """
@page {
  size: letter;
  margin: 0.55in;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  color: #1d2a26;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
  font-size: 9.5pt;
  line-height: 1.5;
  background: #f0ece3;
}
h1, h2, h3, h4 {
  font-family: Georgia, 'Times New Roman', serif;
  font-weight: 600;
  letter-spacing: -0.02em;
  color: #1d2a26;
}
h5, p, ul, ol, pre { margin: 0; }

/* ── Cover page ── */
.cover-page {
  min-height: 9in;
  page-break-after: always;
}
.doc-header {
  margin-bottom: 20px;
  padding: 22px 20px 18px;
  border: 1px solid rgba(29, 42, 38, 0.18);
  background: #fffdf9;
  text-align: center;
}
.cover-page h1 {
  margin: 0 0 14px;
  font-size: 26pt;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.cover-header {
  display: table;
  width: 100%;
  margin-bottom: 24px;
}
.cover-header-spacer { display: table-cell; width: 50%; }
.cover-header-logo {
  display: table-cell;
  width: 50%;
  text-align: right;
  vertical-align: top;
}
.cover-logo { width: 140px; height: auto; }
.cover-body { padding-top: 4px; }
.meta-grid {
  display: table;
  width: 100%;
  border: 1px solid rgba(29, 42, 38, 0.18);
  border-collapse: collapse;
  margin-top: 4px;
}
.meta-grid__row { display: table-row; }
.meta-grid__cell {
  display: table-cell;
  width: 50%;
  padding: 8px 12px;
  border: 1px solid rgba(29, 42, 38, 0.14);
  vertical-align: top;
  background: #fffdf9;
  text-align: left;
}
.meta-grid__cell--full { width: 100%; }
.meta-label {
  margin: 0 0 3px;
  font-size: 7pt;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #5e6a66;
  font-weight: 600;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
.meta-value {
  margin: 0;
  font-size: 9.5pt;
  color: #1d2a26;
}
.cover-meta {
  font-size: 9.5pt;
  line-height: 1.75;
  color: #5e6a66;
}
.cover-meta p { margin-bottom: 5px; }
.cover-meta strong { font-weight: 500; color: #5e6a66; }

/* ── Table of contents ── */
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
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}

/* ── Tab / section pages ── */
.running-meta {
  margin: 0 0 14px;
  padding-bottom: 8px;
  border-bottom: 1px solid rgba(29, 42, 38, 0.12);
  font-size: 7.5pt;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #9aada8;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
.section-page {
  page-break-before: always;
  break-before: page;
  padding-top: 4px;
}
.major-section-head { margin-bottom: 14px; }
.section-kicker {
  font-size: 7pt;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: #5d7767;
  font-weight: 600;
  margin-bottom: 4px;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
.section-title {
  font-size: 18pt;
  font-weight: 600;
  margin-bottom: 6px;
  color: #1d2a26;
}
.section-lede {
  font-size: 9pt;
  color: #5e6a66;
  margin-bottom: 0;
  line-height: 1.6;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
.section-spacer { height: 14px; }
.section-spacer--sm { height: 10px; }
hr.divider-hairline {
  border: 0;
  border-top: 1px solid rgba(29, 42, 38, 0.12);
  margin: 16px 0;
}

/* ── Template content blocks ── */
.content-block {
  margin-top: 14px;
  page-break-inside: avoid;
  break-inside: avoid;
}
.content-block--break {
  page-break-before: always;
  break-before: page;
}
.section-head {
  margin: 0;
  padding: 7px 12px;
  background: #5d7767;
  color: #fffdf9;
  font-size: 8pt;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
.section-body {
  padding: 12px 14px;
  border: 1px solid rgba(29, 42, 38, 0.18);
  border-top: none;
  background: #fffdf9;
}
.block-title {
  margin: 0 0 6px;
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 13pt;
  font-weight: 600;
  color: #1d2a26;
}
.block-lede {
  margin: 0;
  color: #5e6a66;
  font-size: 9pt;
  line-height: 1.55;
}

/* ── Scores: big numbers, no boxes ── */
.score-row {
  display: table;
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
}
.score-item {
  display: table-cell;
  width: 33.33%;
  padding: 6px 14px 4px 0;
  vertical-align: top;
  text-align: left;
  border-right: 1px solid rgba(29, 42, 38, 0.1);
}
.score-item:last-child {
  border-right: none;
  padding-right: 0;
  padding-left: 14px;
}
.score-item--accent {
  padding-left: 14px;
  padding-right: 14px;
}
.score-number {
  margin: 0;
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 28pt;
  font-weight: 700;
  line-height: 1;
  color: #1d2a26;
  letter-spacing: -0.02em;
}
.score-number--secondary {
  margin-top: 2px;
  font-size: 18pt;
  color: #5d7767;
}
.score-number--inline {
  font-size: 32pt;
  margin-right: 10px;
}
.score-label {
  margin: 4px 0 0;
  font-size: 7.5pt;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: #5e6a66;
  font-weight: 600;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
.score-caption {
  margin: 3px 0 0;
  font-size: 8pt;
  color: #7d9587;
  line-height: 1.35;
}
.score-inline { margin-bottom: 8px; }
.score-inline-label {
  font-size: 10pt;
  font-weight: 600;
  color: #5d7767;
  vertical-align: super;
}

/* Legacy metric aliases (hidden) */
.fit-formula { display: none; }
.fit-formula-item { display: none; }
.fit-formula-op { display: none; }
.metric-card { display: none; }
.fit-formula-table { display: none; }
.metric-cell { display: none; }
.fit-emphasis { display: none; }
.fit-operator { display: none; }
.metric-value { display: none; }

.verdict {
  font-size: 10pt;
  font-weight: 600;
  line-height: 1.6;
  margin: 10px 0 0;
  color: #1d2a26;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
.subsection-title {
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 12pt;
  font-weight: 600;
  margin: 0 0 8px;
  color: #1d2a26;
}
.subsection-title:first-child { margin-top: 0; }
.subsection-label {
  font-size: 7pt;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #5d7767;
  font-weight: 600;
  margin-bottom: 6px;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
.body-text {
  font-size: 9.5pt;
  line-height: 1.55;
  color: #1d2a26;
  margin-bottom: 8px;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
.body-text:last-child { margin-bottom: 0; }
.bullet-list {
  margin: 6px 0 12px;
  padding-left: 18px;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
.bullet-list li { margin-bottom: 6px; line-height: 1.55; }
.bullet-list--compact li { margin-bottom: 4px; }
.bullet-list--posting { margin: 4px 0 8px; }
.bullet-list--posting li { margin-bottom: 2px; line-height: 1.42; }
.chip-list {
  list-style: none;
  padding: 0;
  margin: 0 0 12px;
}
.chip-list li {
  display: inline-block;
  margin: 0 6px 6px 0;
  padding: 4px 10px;
  border: 1px solid rgba(29, 42, 38, 0.14);
  font-size: 8.5pt;
  color: #1d2a26;
  line-height: 1.3;
  background: #f5f2eb;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
.takeaway-block { margin-bottom: 12px; }
.takeaway-block:last-child { margin-bottom: 0; }
.inset-panel {
  padding: 10px 12px;
  border: 1px solid rgba(29, 42, 38, 0.12);
  background: #f5f2eb;
  margin-top: 8px;
}
.two-col {
  display: table;
  width: 100%;
  border-collapse: separate;
  border-spacing: 8px 0;
  margin-top: 8px;
}
.two-col > .inset-panel {
  display: table-cell;
  width: 50%;
  vertical-align: top;
}
.track-value {
  margin: 0;
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 16pt;
  font-weight: 700;
  color: #1d2a26;
}
.fit-band-table {
  width: 100%;
  border-collapse: collapse;
  margin: 10px 0 12px;
  font-size: 8.5pt;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
.fit-band-table th,
.fit-band-table td {
  border: 1px solid rgba(29, 42, 38, 0.14);
  padding: 7px 8px;
  text-align: left;
  vertical-align: top;
}
.fit-band-table th {
  background: #f5f2eb;
  font-weight: 600;
  color: #5d7767;
  font-size: 7pt;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.fit-band-table tr.active td {
  background: rgba(178, 201, 186, 0.22);
}
.fit-tracks { margin: 8px 0 10px; }
.fit-track-row {
  margin-bottom: 4px;
  font-size: 9pt;
  color: #5e6a66;
}
.recruiter-score { margin-bottom: 6px; }
.recruiter-score strong {
  font-size: 32pt;
  margin-right: 8px;
  font-family: Georgia, 'Times New Roman', serif;
  font-weight: 700;
  line-height: 1;
}
.signal-grid { margin-top: 10px; }
.signal-item {
  margin-bottom: 10px;
  padding-bottom: 8px;
  border-bottom: 1px solid rgba(29, 42, 38, 0.08);
}
.signal-item:last-child { margin-bottom: 0; border-bottom: none; }
.signal-top {
  display: table;
  width: 100%;
  margin-bottom: 3px;
}
.signal-top span {
  display: table-cell;
  font-weight: 600;
  font-size: 9pt;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
.signal-top strong {
  display: table-cell;
  text-align: right;
  font-size: 18pt;
  font-family: Georgia, 'Times New Roman', serif;
  font-weight: 700;
  color: #1d2a26;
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
  margin-top: 14px;
  padding-top: 0;
  border-top: none;
}
.source-block:first-of-type { margin-top: 0; }
.source-block h4 {
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 12pt;
  font-weight: 600;
  margin-bottom: 10px;
  color: #1d2a26;
}
.source-block--target h4::after {
  content: " (target posting)";
  font-weight: 400;
  font-size: 8.5pt;
  color: #5d7767;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
.source-prose {
  font-size: 9pt;
  line-height: 1.6;
  color: #1d2a26;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
.numbered-item {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid rgba(29, 42, 38, 0.1);
}
.numbered-item:first-child {
  margin-top: 0;
  padding-top: 0;
  border-top: none;
}
.numbered-item__title {
  margin: 0 0 4px;
  font-weight: 700;
  font-size: 9.5pt;
  color: #1d2a26;
}
.doc-section { margin-bottom: 16px; }
.doc-section:last-child { margin-bottom: 0; }
.doc-block { margin-bottom: 12px; }
.doc-block:last-child { margin-bottom: 0; }
.doc-section-title {
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 10.5pt;
  font-weight: 600;
  margin-bottom: 8px;
  color: #1d2a26;
}
.doc-subheading {
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 10pt;
  font-weight: 600;
  margin: 10px 0 6px;
  color: #1d2a26;
}
.doc-paragraph {
  font-size: 9pt;
  line-height: 1.6;
  margin-bottom: 10px;
  color: #1d2a26;
}
.doc-paragraph:last-child { margin-bottom: 0; }
.ats-resume-doc {
  margin-top: 8px;
  padding: 10px 12px;
  border: 1px solid rgba(29, 42, 38, 0.14);
  background: #f5f2eb;
}
.ats-section { margin-bottom: 16px; }
.ats-section:last-child { margin-bottom: 0; }
.ats-section h4 {
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 10.5pt;
  font-weight: 600;
  margin-bottom: 8px;
  color: #1d2a26;
}
.locked-block {
  margin-top: 0;
  padding: 14px;
  border: 1px dashed rgba(29, 42, 38, 0.18);
  background: #f5f2eb;
}
.unlock-note {
  margin-top: 6px;
  font-weight: 500;
  font-size: 9pt;
  color: #5e6a66;
}
.doc-footer {
  margin-top: 24px;
  padding-top: 10px;
  border-top: 1px solid rgba(29, 42, 38, 0.12);
  font-size: 8pt;
  color: #9aada8;
  text-align: center;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
}
"""


def _esc(value: str) -> str:
    return html.escape(value, quote=True)


def _content_block(heading: str, content: str, *, break_before: bool = False) -> str:
    break_class = " content-block--break" if break_before else ""
    return f"""
    <section class="content-block{break_class}">
      <div class="section-head">{_esc(heading)}</div>
      <div class="section-body">{content}</div>
    </section>
    """


def _section_header(kicker: str, title: str, lede: str) -> str:
    return _content_block(
        kicker,
        f"""
      <h3 class="block-title">{_esc(title)}</h3>
      <p class="block-lede">{_esc(lede)}</p>
    """,
    )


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
    <div class="score-row">
      <div class="score-item">
        <p class="score-number">{_esc(summary['match_score'])}</p>
        <p class="score-label">Match Score</p>
        <p class="score-caption">{_esc(_FIT_METRIC_SUBTITLES['match_score'])}</p>
      </div>
      <div class="score-item score-item--accent">
        <p class="score-number">{_esc(summary['fit_label'])}</p>
        <p class="score-number score-number--secondary">{_esc(summary['combined_fit_score'])}</p>
        <p class="score-label">Fit Level</p>
        <p class="score-caption">{_esc(_FIT_METRIC_SUBTITLES['fit_level'])}</p>
      </div>
      <div class="score-item">
        <p class="score-number">{_esc(summary['embedding_similarity'])}</p>
        <p class="score-label">Alignment Similarity</p>
        <p class="score-caption">{_esc(_FIT_METRIC_SUBTITLES['alignment'])}</p>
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

    legend_tracks = f"""
    <div class="two-col">
      <div class="inset-panel">
        <p class="subsection-label">Keyword Track</p>
        <p class="track-value">{_esc(fit.match_band_label)}</p>
        <p class="body-text">{_esc(fit.match_band_score)}</p>
      </div>
      <div class="inset-panel">
        <p class="subsection-label">Alignment Track</p>
        <p class="track-value">{_esc(fit.embedding_band_label)}</p>
        <p class="body-text">{_esc(fit.embedding_band_score)}</p>
      </div>
    </div>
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
    role_row = ""
    if view.target_role and view.target_role.primary_role:
        role_row = f"""
        <div class="meta-grid__row">
          <div class="meta-grid__cell meta-grid__cell--full">
            <p class="meta-label">Role Family</p>
            <p class="meta-value">{_esc(view.target_role.primary_role)}</p>
          </div>
        </div>
        """
    elif view.overview.headline_verdict:
        role_row = f"""
        <div class="meta-grid__row">
          <div class="meta-grid__cell meta-grid__cell--full">
            <p class="meta-label">Summary</p>
            <p class="meta-value">{_esc(view.overview.headline_verdict)}</p>
          </div>
        </div>
        """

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
      <div class="doc-header">
        <h1>Revue Report</h1>
        <div class="meta-grid">
          <div class="meta-grid__row">
            <div class="meta-grid__cell meta-grid__cell--full">
              <p class="meta-label">Report ID</p>
              <p class="meta-value">{_esc(view.job_id)}</p>
            </div>
          </div>
          <div class="meta-grid__row">
            <div class="meta-grid__cell">
              <p class="meta-label">Status</p>
              <p class="meta-value">{_esc(view.status_label)}</p>
            </div>
            <div class="meta-grid__cell">
              <p class="meta-label">Report Tier</p>
              <p class="meta-value">{_esc(view.report_tier)}</p>
            </div>
          </div>
          {role_row}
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
    <section class="section-page">
      {_running_meta(view)}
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
      {_running_meta(view)}
      {_section_header(kicker, title, lede)}
      {_content_block(
          "Premium Feature",
          f"""
        <p class="subsection-label">Locked content</p>
        <h3 class="subsection-title">{_esc(locked_title)}</h3>
        <p class="body-text">{_esc(locked_description)}</p>
        {unlock_markup}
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
                  <p class="numbered-item__title">{index}. {_esc(milestone.phase)} · {_esc(milestone.timeframe)}</p>
                  <p class="body-text">{_esc(milestone.focus)}</p>
                  {f'<ul class="bullet-list bullet-list--compact">{action_markup}</ul>' if action_markup else ''}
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
                  <p class="numbered-item__title">{index}. {_esc(tip.get('area', ''))}</p>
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
      {_running_meta(view)}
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

    content = f"""
    <p class="recruiter-score"><strong>{_esc(glance.overall)}</strong> <span class="score-inline-label">{_esc(glance.label)}</span></p>
    <p class="body-text">{_esc(glance.headline)}</p>
    {signals_markup}
    """
    return _content_block("Recruiter Glance Review", content)


def _recruiter_deep_dive_markup(deep_dive: PdfRecruiterDeepDive) -> str:
    sections_markup = ""
    for index, section in enumerate(deep_dive.sections, start=1):
        sections_markup += f"""
        <div class="numbered-item">
          <p class="numbered-item__title">{index}. {_esc(section.title)}</p>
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
              <p class="numbered-item__title">{index}. Rewrite suggestion</p>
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
        notes_block = f'<ul class="bullet-list bullet-list--compact">{notes}</ul>' if notes else ""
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
        )

    return f"""
    <section class="section-page">
      {_running_meta(view)}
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
      {_running_meta(view)}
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

    source_content = resume_markup + postings_markup
    return f"""
    <section class="section-page">
      {_running_meta(view)}
      {_section_header('Source Documents Tab', 'Your uploaded materials', 'Original resume and job postings analyzed for this report.')}
      {_content_block('Uploaded Materials', source_content)}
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
