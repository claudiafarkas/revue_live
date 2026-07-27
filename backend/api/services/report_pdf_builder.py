"""Build tier-aware PDF HTML from validated structured report payloads."""

from __future__ import annotations

import html

from api.schemas.report_pdf import ReportPdfDocument, ReportPdfUnlockHint
from api.services.report_pdf_transform import (
    PdfRecruiterGlanceView,
    PdfReportView,
    transform_report_for_pdf,
)

PDF_STYLES = """
@page { size: letter; margin: 0.6in; }
* { box-sizing: border-box; }
body {
  margin: 0;
  color: #1d2a26;
  font-family: Helvetica, Arial, sans-serif;
  font-size: 10pt;
  line-height: 1.55;
  background: #fff;
}
.doc-header {
  border-bottom: 2px solid #1d2a26;
  padding-bottom: 14px;
  margin-bottom: 22px;
}
.doc-header h1 {
  margin: 0 0 10px;
  font-family: Helvetica, Arial, sans-serif;
  font-size: 20pt;
  letter-spacing: -0.01em;
}
.report-metadata {
  margin: 0 0 18px;
  padding: 14px 16px;
  border: 1px solid #d8cdb8;
  border-radius: 12px;
  background: #fbf8f2;
}
.report-metadata__title {
  margin: 0 0 10px;
  font-size: 8pt;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #6d7a74;
  font-weight: 600;
}
.report-metadata__line {
  margin: 0 0 4px;
  color: #2d3834;
  font-size: 9.5pt;
}
.report-metadata__line:last-child { margin-bottom: 0; }
.workflow-page {
  page-break-before: always;
  padding-top: 10px;
}
.workflow-page--overview { page-break-before: auto; }
.workflow-step {
  margin: 0 0 8px;
  font-size: 8pt;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: #6d7a74;
  font-weight: 700;
}
.workflow-title {
  margin: 0 0 6px;
  font-family: Helvetica, Arial, sans-serif;
  font-size: 14pt;
  font-weight: 700;
  color: #1f2a27;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
.workflow-description {
  margin: 0 0 18px;
  color: #4f5d58;
  font-size: 9.5pt;
  line-height: 1.55;
}
.eyebrow {
  margin: 0 0 6px;
  font-size: 8pt;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: #6d7a74;
  font-weight: 600;
}
.label {
  margin: 14px 0 6px;
  font-size: 8pt;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #6d7a74;
  font-weight: 600;
}
.body, p.body {
  margin: 8px 0 0;
  line-height: 1.65;
  color: #2d3834;
}
.verdict-line {
  margin: 0 0 14px;
  padding: 12px 14px;
  border-radius: 10px;
  background: #eef4ef;
  border: 1px solid #b8c9bb;
  font-size: 10.5pt;
  font-weight: 600;
  line-height: 1.5;
  color: #1f2a27;
}
.bullet-list {
  margin: 10px 0 0;
  padding-left: 18px;
}
.bullet-list li { margin-bottom: 6px; }
.reference-line {
  margin: 8px 0 0;
  font-size: 9pt;
  color: #6d7a74;
  font-style: italic;
}
.export-note {
  margin: 10px 0 0;
  padding: 10px 12px;
  border-radius: 8px;
  background: #f2ede3;
  border: 1px solid #e1d6c3;
  font-size: 9pt;
  color: #3f5d52;
}
.fit-formula-table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 8px 0;
  margin: 0 0 18px;
}
.fit-formula-table td { vertical-align: middle; text-align: center; }
.metric-cell, .fit-emphasis {
  padding: 12px 10px;
  border: 1px solid #e1d6c3;
  border-radius: 10px;
  background: #fbf8f2;
}
.fit-emphasis { width: 34%; padding: 14px 12px; }
.metric-cell { width: 26%; }
.fit-operator {
  width: 4%;
  font-size: 18pt;
  font-weight: 700;
  color: #5e6a66;
}
.metric-value {
  margin: 4px 0 0;
  font-size: 18pt;
  font-weight: 700;
  line-height: 1.1;
}
.metric-value--emphasis {
  font-size: 24pt;
  color: #1a2522;
  letter-spacing: 0.03em;
}
.metric-value--combined {
  margin-top: 6px;
  font-size: 20pt;
  color: #2f4a3a;
}
.metric-note {
  margin: 6px 0 0;
  font-size: 7.5pt;
  color: #6d7a74;
  line-height: 1.4;
}
.section-block,
.tab-tile,
.fit-guide,
.fit-legend,
.report-card,
.report-conclusion,
.locked-card {
  margin-top: 18px;
  padding: 16px 18px;
  border: 1px solid #e1d6c3;
  border-radius: 12px;
  background: #fbf8f2;
  page-break-inside: avoid;
}
.tab-tile--highlight {
  border-color: #b8c9bb;
  background: linear-gradient(180deg, #eef4ef 0%, #fbf8f2 100%);
}
.report-conclusion {
  background: #fff8ef;
  border-color: #d9c39a;
}
.tile-title {
  margin: 0 0 12px;
  font-size: 8pt;
  letter-spacing: 0.11em;
  text-transform: uppercase;
  color: #5f6f69;
  font-weight: 700;
}
.card-title {
  margin: 0 0 10px;
  font-size: 11pt;
  font-weight: 700;
  color: #1d2a26;
  text-transform: uppercase;
  letter-spacing: 0.03em;
}
.tag-line {
  margin: 10px 0 0;
  padding: 10px 12px;
  border-radius: 8px;
  background: #f2ede3;
  border: 1px solid #e1d6c3;
  font-size: 9.5pt;
  line-height: 1.6;
  color: #2d3834;
}
.subsection-divider {
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid rgba(29, 42, 38, 0.1);
}
.recommendation-list, ul {
  margin: 10px 0 0;
  padding-left: 18px;
}
li { margin-bottom: 8px; }
.inner-card {
  margin-top: 12px;
  padding: 12px;
  border: 1px solid #e1d6c3;
  border-radius: 10px;
  background: #fff;
  page-break-inside: avoid;
}
.rewrite-label {
  display: inline-block;
  margin-right: 8px;
  padding: 2px 7px;
  border-radius: 999px;
  border: 1px solid #cdbda4;
  background: #f0ebe2;
  font-size: 8pt;
  text-transform: uppercase;
}
.rewrite-label--updated {
  border-color: #8eb79a;
  background: #e4f2e8;
  color: #2f5a43;
}
.rewrite-why {
  margin: 8px 0 0;
  font-size: 9.5pt;
  color: #3b4f49;
}
.recruiter-score strong { font-size: 20pt; margin-right: 8px; }
.fit-band-scale { margin: 12px 0; }
.fit-band-scale__cell {
  margin-top: 8px;
  padding: 10px 12px;
  border: 1px solid #e1d6c3;
  background: #fff;
  font-size: 9pt;
}
.fit-band-scale__cell--active {
  border-color: #8eb79a;
  background: #eef4ef;
}
.jd-role {
  margin: 0 0 8px;
  font-size: 13pt;
  font-weight: 700;
  color: #1f2a27;
}
.jd-source {
  margin: 0 0 8px;
  font-size: 8pt;
  letter-spacing: 0.11em;
  text-transform: uppercase;
  color: #5f6f69;
  font-weight: 700;
}
.jd-preview, .ats-resume, .source-text, pre {
  margin: 10px 0 0;
  padding: 12px;
  border-radius: 10px;
  border: 1px solid #e1d6c3;
  background: #fff;
  white-space: pre-wrap;
  word-break: break-word;
  font-family: 'Courier New', monospace;
  font-size: 8.5pt;
  line-height: 1.5;
}
.locked-card {
  background: linear-gradient(180deg, #f4efe4 0%, #ebe3d4 100%);
  border-color: #cdbda4;
}
.unlock-note {
  margin: 12px 0 0;
  font-weight: 600;
  color: #3f5d52;
}
.doc-footer {
  margin-top: 24px;
  font-size: 8pt;
  color: #9aada8;
  text-align: center;
}
"""


def _esc(value: str) -> str:
    return html.escape(value, quote=True)


def _workflow_header(step: str, title: str, description: str) -> str:
    return f"""
    <p class="workflow-step">{_esc(step)}</p>
    <h2 class="workflow-title">{_esc(title)}</h2>
    <p class="workflow-description">{_esc(description)}</p>
    """


def _format_body_paragraphs(body: str) -> str:
    parts = [part.strip() for part in body.split("\n\n") if part.strip()]
    return "".join(f'<p class="body">{_esc(part)}</p>' for part in parts)


def _render_tag_line(items: list[str]) -> str:
    cleaned = [item.strip() for item in items if isinstance(item, str) and item.strip()]
    if not cleaned:
        return ""
    inner = ", ".join(f"<strong>{_esc(item)}</strong>" for item in cleaned)
    return f'<p class="tag-line">{inner}</p>'


def _fit_formula_markup(summary: dict[str, str]) -> str:
    return f"""
    <table class="fit-formula-table">
      <tr>
        <td class="metric-cell">
          <p class="eyebrow">1. Match Score</p>
          <p class="metric-value">{_esc(summary['match_score'])}</p>
        </td>
        <td class="fit-operator">+</td>
        <td class="metric-cell">
          <p class="eyebrow">2. Alignment Similarity</p>
          <p class="metric-value">{_esc(summary['embedding_similarity'])}</p>
        </td>
        <td class="fit-operator">=</td>
        <td class="fit-emphasis">
          <p class="eyebrow">3. Fit Level</p>
          <p class="metric-value metric-value--emphasis">{_esc(summary['fit_label'])}</p>
          <p class="metric-value metric-value--combined">{_esc(summary['combined_fit_score'])}</p>
        </td>
      </tr>
    </table>
    """


def _build_overview_tab(view: PdfReportView) -> str:
    overview = view.overview
    chip_sections = ""
    if overview.tool_chips:
        chip_sections += f'<section class="tab-tile section-block"><p class="tile-title">Common tools & requirements</p>{_render_tag_line(overview.tool_chips)}</section>'
    if overview.strength_chips:
        chip_sections += f'<section class="tab-tile section-block"><p class="tile-title">Where you are strongest</p>{_render_tag_line(overview.strength_chips)}</section>'
    if overview.gap_chips:
        chip_sections += f'<section class="tab-tile section-block"><p class="tile-title">Top gaps to address</p>{_render_tag_line(overview.gap_chips)}</section>'

    bullets_markup = "".join(f"<li>{_esc(item)}</li>" for item in overview.highlight_bullets)

    return f"""
    <section class="workflow-page workflow-page--overview">
      {_workflow_header('Overview', 'Fit overview', 'Your single source of truth for scores, bio, and priority actions. Later sections build on this page.')}
      <p class="verdict-line">{_esc(overview.headline_verdict)}</p>
      {_fit_formula_markup(view.report_summary)}
      <section class="tab-tile section-block">
        <p class="tile-title">Why this score</p>
        <p class="body">{_esc(overview.why_explanation)}</p>
      </section>
      {f'<section class="tab-tile section-block"><p class="tile-title">Who you are on paper</p><p class="body">{_esc(overview.bio)}</p></section>' if overview.bio else ''}
      <section class="tab-tile section-block">
        <p class="tile-title">Priority takeaways</p>
        <ul class="bullet-list">{bullets_markup}</ul>
      </section>
      {chip_sections}
    </section>
    """


def _locked_tab(
    *,
    step: str,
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
    <section class="workflow-page">
      {_workflow_header(step, title, lede)}
      <article class="locked-card section-block">
        <p class="eyebrow">Premium feature</p>
        <h3 class="card-title">{_esc(locked_title)}</h3>
        <p class="body">{_esc(locked_description)}</p>
        {unlock_markup}
      </article>
    </section>
    """


def _build_target_role_tab(view: PdfReportView) -> str:
    if view.target_role_locked:
        locked = view.target_role_locked
        return _locked_tab(
            step="Target Role",
            title="Target role deep-dive",
            lede="Role positioning and pivot guidance for this report.",
            locked_title=locked["title"],
            locked_description=locked["description"],
            hint=view.unlock_hints.get("target_role"),
        )

    role_view = view.target_role
    if not role_view:
        return _locked_tab(
            step="Target Role",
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
                <article class="inner-card">
                  <p class="body"><strong>{_esc(milestone.phase)}</strong> · {_esc(milestone.timeframe)}</p>
                  <p class="body">{_esc(milestone.focus)}</p>
                  {f'<ul>{action_markup}</ul>' if action_markup else ''}
                </article>
                """
            )
        pivot_markup = f'<section class="tab-tile section-block"><p class="tile-title">4-week pivot plan</p>{"".join(cards)}</section>'

    tips_markup = ""
    if role_view.tailored_tips:
        tip_cards = []
        for tip in role_view.tailored_tips:
            tip_cards.append(
                f"""
                <article class="inner-card">
                  <p class="label">{_esc(tip.get('area', ''))}</p>
                  <p class="body">{_esc(tip.get('tip', ''))}</p>
                  {f'<p class="body"><strong>Proof prompt:</strong> {_esc(tip.get("evidence_prompt", ""))}</p>' if tip.get('evidence_prompt') else ''}
                </article>
                """
            )
        tips_markup = f'<section class="tab-tile section-block"><p class="tile-title">Tailored tips</p>{"".join(tip_cards)}</section>'

    positioning_markup = ""
    if role_view.positioning_statement:
        positioning_markup = f"""
        <section class="tab-tile section-block">
          <p class="tile-title">Positioning narrative</p>
          <p class="body">{_esc(role_view.positioning_statement)}</p>
        </section>
        """

    chips_markup = f"""
    <section class="tab-tile section-block">
      <p class="reference-line">As shown in your Overview — strengths and gaps are not repeated here.</p>
      {f'<div class="subsection-divider"><p class="label">Top strengths</p>{_render_tag_line(role_view.strength_chips)}</div>' if role_view.strength_chips else ''}
      {f'<div class="subsection-divider"><p class="label">Top gaps</p>{_render_tag_line(role_view.gap_chips)}</div>' if role_view.gap_chips else ''}
      {f'<div class="subsection-divider"><p class="label">Top adjacent roles right now</p>{_render_tag_line(role_view.adjacent_roles)}</div>' if role_view.adjacent_roles else ''}
    </section>
    """

    return f"""
    <section class="workflow-page">
      {_workflow_header('Target Role', 'Target role deep-dive', 'Section-specific positioning and pivot actions — bio and score context live in Overview.')}
      <p class="verdict-line">{_esc(role_view.verdict)}</p>
      {chips_markup}
      {positioning_markup}
      {pivot_markup}
      {tips_markup}
    </section>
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
            <article class="inner-card">
              <p><span class="rewrite-label">Current</span> <em>{_esc(before)}</em></p>
              <p><span class="rewrite-label rewrite-label--updated">Updated</span> {_esc(after)}</p>
              <p class="rewrite-why">Why this helps: {_esc(why)}</p>
            </article>
            """
        )
    return "".join(chunks)


def _recruiter_glance_markup(glance: PdfRecruiterGlanceView) -> str:
    return f"""
    <section class="tab-tile section-block">
      <p class="tile-title">Recruiter glance review</p>
      <p class="recruiter-score"><strong>{_esc(glance.overall)}</strong> <span>{_esc(glance.label)}</span></p>
      <p class="body">{_esc(glance.headline)}</p>
      <p class="reference-line">{_esc(glance.score_takeaway)}</p>
    </section>
    """


def _build_rewrite_tab(view: PdfReportView) -> str:
    if view.rewrite_locked:
        locked = view.rewrite_locked
        return _locked_tab(
            step="Rewrite",
            title="Resume rewrite workspace",
            lede="Before/after bullet rewrites grounded in your upload.",
            locked_title=locked["title"],
            locked_description=locked["description"],
            hint=view.unlock_hints.get("rewrite"),
        )

    rewrite = view.rewrite
    if not rewrite or not rewrite.rewrites:
        return _locked_tab(
            step="Rewrite",
            title="No rewrite suggestions yet",
            lede="Rewrite guidance for this report.",
            locked_title="Rewrite unavailable",
            locked_description="We could not generate rewrite pairs for this report.",
            hint=None,
        )

    glance_markup = _recruiter_glance_markup(rewrite.glance) if rewrite.glance else ""
    export_note = f'<p class="export-note">{_esc(rewrite.ats_export_note)}</p>' if view.access.rewrite_tab == "full" else ""

    return f"""
    <section class="workflow-page">
      {_workflow_header('Rewrite', 'Resume rewrite workspace', 'Changed bullets only — full resume export stays in your Revue Rewrite tab.')}
      <p class="verdict-line">{_esc(rewrite.verdict)}</p>
      {glance_markup}
      <section class="tab-tile section-block">
        <p class="tile-title">Rewrite suggestions</p>
        {_rewrite_entries_markup(rewrite.rewrites)}
      </section>
      {export_note}
    </section>
    """


def _build_interview_tab(view: PdfReportView) -> str:
    if view.interview_locked:
        locked = view.interview_locked
        return _locked_tab(
            step="Interview Prep",
            title="Interview preparation",
            lede="JD-personalized interview paths for this report.",
            locked_title=locked["title"],
            locked_description=locked["description"],
            hint=view.unlock_hints.get("interview"),
        )

    interview = view.interview
    if not interview:
        return _locked_tab(
            step="Interview Prep",
            title="Interview preparation",
            lede="Interview paths for this report.",
            locked_title="Interview prep unavailable",
            locked_description="We could not generate interview prep for this report yet.",
            hint=None,
        )

    questions_markup = "".join(f"<li>{_esc(question)}</li>" for question in interview.questions)
    extra_markup = (
        f'<p class="reference-line">{interview.extra_question_count} additional questions available in your Revue Interview Prep tab.</p>'
        if interview.extra_question_count
        else ""
    )
    talking_markup = "".join(f"<li>{_esc(point)}</li>" for point in interview.talking_points)

    return f"""
    <section class="workflow-page">
      {_workflow_header('Interview Prep', 'Interview preparation', 'Priority questions only — see your Revue tab for the full pack.')}
      <p class="verdict-line">{_esc(interview.verdict)}</p>
      <section class="tab-tile tab-tile--highlight section-block">
        <p class="jd-source">{_esc(interview.source_label)}</p>
        <p class="jd-role">{_esc(interview.role_title)}</p>
        {f'<pre class="jd-preview">{_esc(interview.jd_excerpt)}</pre>' if interview.jd_excerpt else ''}
      </section>
      <section class="tab-tile section-block">
        <p class="tile-title">Priority questions</p>
        <ul class="bullet-list">{questions_markup}</ul>
        {extra_markup}
      </section>
      {f'<section class="tab-tile section-block"><p class="tile-title">Talking points</p><ul class="bullet-list">{talking_markup}</ul></section>' if talking_markup else ''}
    </section>
    """


def build_merged_report_pdf_html(doc: ReportPdfDocument) -> str:
    """Render the full multi-tab PDF HTML document from a de-duplicated PDF view."""
    view = transform_report_for_pdf(doc)
    tabs = [
        _build_overview_tab(view),
        _build_target_role_tab(view),
        _build_rewrite_tab(view),
        _build_interview_tab(view),
    ]

    return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>Revue Report — {_esc(view.job_id)}</title>
  <style>{PDF_STYLES}</style>
</head>
<body>
  <header class="doc-header">
    <h1>Revue Report</h1>
    <section class="report-metadata">
      <p class="report-metadata__title">Report Metadata</p>
      <p class="report-metadata__line"><strong>Report ID:</strong> {_esc(view.job_id)}</p>
      <p class="report-metadata__line"><strong>Status:</strong> {_esc(view.status_label)}</p>
      <p class="report-metadata__line"><strong>Report tier:</strong> {_esc(view.report_tier)}</p>
    </section>
  </header>
  {''.join(tab for tab in tabs if tab)}
  <p class="doc-footer">Generated by Revue.ai</p>
</body>
</html>"""
