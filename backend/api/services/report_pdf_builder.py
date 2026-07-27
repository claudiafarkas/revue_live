"""Build tier-aware PDF HTML from validated structured report payloads."""

from __future__ import annotations

import html
from typing import Any

from api.schemas.report_pdf import ReportPdfDocument, ReportPdfSection, ReportPdfUnlockHint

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
  margin-bottom: 18px;
}
.doc-header h1 {
  margin: 0 0 6px;
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 22pt;
  letter-spacing: -0.01em;
}
.doc-meta {
  margin: 0;
  color: #5e6a66;
  font-size: 9pt;
}
.tab-page {
  page-break-before: always;
  padding-top: 8px;
}
.tab-page--overview {
  page-break-before: auto;
}
.tab-page-header {
  margin: 0 0 18px;
  padding: 14px 16px;
  border: 1px solid #d8cdb8;
  border-radius: 12px;
  background: #fbf8f2;
}
.tab-page-header__workflow {
  margin: 0 0 6px;
  font-size: 8pt;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: #6d7a74;
}
.tab-page-header__title {
  margin: 0 0 6px;
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 15pt;
  color: #1f2a27;
}
.tab-page-header__description {
  margin: 0;
  color: #4f5d58;
  font-size: 9.5pt;
}
.eyebrow {
  margin: 0 0 6px;
  font-size: 8pt;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: #6d7a74;
}
.label {
  margin: 12px 0 6px;
  font-size: 8pt;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #6d7a74;
}
.body, p.body {
  margin: 8px 0 0;
  line-height: 1.65;
  color: #2d3834;
}
.fit-formula-table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 8px 0;
  margin: 0 0 16px;
}
.fit-formula-table td {
  vertical-align: middle;
  text-align: center;
}
.metric-cell {
  width: 26%;
  padding: 12px 10px;
  border: 1px solid #e1d6c3;
  border-radius: 10px;
  background: #fbf8f2;
}
.fit-hero {
  width: 34%;
  padding: 14px 12px;
  border: 2px solid #7d9587;
  border-radius: 12px;
  background: #eef4ef;
}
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
.metric-value--hero {
  font-size: 26pt;
  color: #2f4a3a;
  letter-spacing: 0.04em;
}
.metric-value--combined {
  margin-top: 6px;
  font-size: 24pt;
  color: #3f5d52;
}
.metric-note {
  margin: 6px 0 0;
  font-size: 7.5pt;
  color: #6d7a74;
  line-height: 1.4;
}
.fit-guide, .fit-legend, .report-card, .report-conclusion, .sub-section, .role-snapshot, .at-a-glance, .locked-card {
  margin-top: 14px;
  padding: 14px 16px;
  border: 1px solid #e1d6c3;
  border-radius: 12px;
  background: #fbf8f2;
  page-break-inside: avoid;
}
.report-conclusion {
  background: #fff8ef;
  border-color: #d9c39a;
}
.card-title, .sub-title {
  margin: 0 0 8px;
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 12pt;
  color: #2d3834;
}
.sub-title { font-size: 11pt; }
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
.tag-line strong {
  font-weight: 600;
}
.recommendation-list, ul {
  margin: 10px 0 0;
  padding-left: 18px;
}
li { margin-bottom: 8px; }
.rewrite-entry, .pivot-card, .tip-card, .signal-card, .deep-dive-card, .path-card {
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
.jd-preview, .ats-resume, pre {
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


def _tab_header(tab_id: str, title: str, description: str) -> str:
    return f"""
    <header class="tab-page-header">
      <p class="tab-page-header__workflow">Revue Report · {_esc(tab_id)}</p>
      <h2 class="tab-page-header__title">{_esc(title)}</h2>
      <p class="tab-page-header__description">{_esc(description)}</p>
    </header>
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


def _fit_formula_markup(doc: ReportPdfDocument) -> str:
    summary = doc.report_summary
    return f"""
    <table class="fit-formula-table">
      <tr>
        <td class="metric-cell">
          <p class="eyebrow">1. Match Score</p>
          <p class="metric-value">{_esc(summary.match_score)}</p>
          <p class="metric-note">Keyword overlap with postings</p>
        </td>
        <td class="fit-operator">+</td>
        <td class="metric-cell">
          <p class="eyebrow">2. Alignment Similarity</p>
          <p class="metric-value">{_esc(summary.embedding_similarity)}</p>
          <p class="metric-note">Broader experience wording fit</p>
        </td>
        <td class="fit-operator">=</td>
        <td class="fit-hero">
          <p class="eyebrow">3. Fit Level</p>
          <p class="metric-value metric-value--hero">{_esc(summary.fit_label)}</p>
          <p class="metric-value metric-value--combined">{_esc(summary.combined_fit_score)}</p>
          <p class="metric-note">Combined average — your overall result</p>
        </td>
      </tr>
    </table>
    """


def _section_card(section: ReportPdfSection, index: int) -> str:
    return f"""
    <article class="report-card">
      <p class="eyebrow">Section {index:02d}</p>
      <h3 class="card-title">{_esc(section.title)}</h3>
      {_render_tag_line(section.items)}
      {_format_body_paragraphs(section.body) if section.body else ''}
    </article>
    """


def _build_overview_tab(doc: ReportPdfDocument) -> str:
    sections_markup = "".join(_section_card(section, index + 1) for index, section in enumerate(doc.core_sections))

    conclusion = ""
    if doc.recommendation_section:
        rec = doc.recommendation_section
        role = doc.role_guidance
        role_markup = ""
        if role and (role.primary_role or role.current_resume_read):
            role_markup = f"""
            <section class="at-a-glance">
              <p class="eyebrow">At a glance</p>
              {f'<p class="body"><strong>Current read:</strong> {_esc(role.primary_role)}</p>' if role.primary_role else ''}
              <p class="body">{_esc(role.current_resume_read)}</p>
            </section>
            """
        others = doc.grouped_recommendations.get("others") if isinstance(doc.grouped_recommendations, dict) else []
        others_list = [item for item in others if isinstance(item, str)] if isinstance(others, list) else []
        list_markup = "".join(f"<li>{_esc(item)}</li>" for item in others_list)
        body_markup = _format_body_paragraphs(rec.body) if rec.body and not others_list else ""
        conclusion = f"""
        <article class="report-conclusion">
          <p class="eyebrow">Conclusion</p>
          <h3 class="card-title">{_esc(rec.title)}</h3>
          {role_markup}
          {f'<ul class="recommendation-list">{list_markup}</ul>' if list_markup else body_markup}
        </article>
        """

    active_band = doc.active_fit_band.get("label", "") if isinstance(doc.active_fit_band, dict) else ""
    match_band = doc.match_band.get("label", "") if isinstance(doc.match_band, dict) else ""
    embedding_band = doc.embedding_band.get("label", "") if isinstance(doc.embedding_band, dict) else ""

    return f"""
    <section class="tab-page tab-page--overview">
      {_tab_header('Overview tab', 'Fit overview and report sections', 'The same content shown on the Overview tab in your Revue report.')}
      {_fit_formula_markup(doc)}
      <section class="fit-guide">
        <p class="eyebrow">{_esc(doc.fit_guide_title)}</p>
        <p class="body">{_esc(doc.fit_guide_body)}</p>
      </section>
      <section class="fit-legend">
        <p class="eyebrow">Fit legend</p>
        <p class="body">Fit Level is the band when both metrics meet the thresholds. Your combined average is {_esc(doc.report_summary.combined_fit_score)}.</p>
        <p class="body"><strong>Keyword track:</strong> {_esc(match_band)} · <strong>Alignment track:</strong> {_esc(embedding_band)}</p>
        <p class="body"><strong>Current:</strong> {_esc(active_band)}. {_esc(doc.legend_guidance)}</p>
      </section>
      {sections_markup}
      {conclusion}
    </section>
    """


def _locked_tab(
    *,
    tab_id: str,
    title: str,
    lede: str,
    locked_title: str,
    locked_description: str,
    hint: ReportPdfUnlockHint | None,
) -> str:
    unlock_markup = ""
    if hint:
        unlock_markup = (
            f'<p class="unlock-note">Unlock with { _esc(hint.unlock_tier.title()) } · '
            f'{hint.credit_cost} credit{"s" if hint.credit_cost != 1 else ""} · {_esc(hint.price_label)}</p>'
        )
    return f"""
    <section class="tab-page">
      {_tab_header(tab_id, title, lede)}
      <article class="locked-card">
        <p class="eyebrow">Premium feature</p>
        <h3 class="card-title">{_esc(locked_title)}</h3>
        <p class="body">{_esc(locked_description)}</p>
        {unlock_markup}
      </article>
    </section>
    """


def _build_target_role_tab(doc: ReportPdfDocument) -> str:
    access = doc.access.target_role_tab
    hint = doc.unlock_hints.get("target_role")

    if access in {"teaser", "none"}:
        return _locked_tab(
            tab_id="Target Role tab",
            title="Where this resume fits today",
            lede="See how recruiters read your profile, which adjacent roles match now, and how to pivot toward your target family.",
            locked_title="Target role deep-dive",
            locked_description="Unlock a 4-week pivot plan, tailored tips, and premium positioning guidance beyond the Overview conclusion.",
            hint=hint,
        )

    role = doc.role_guidance
    if not role:
        return _locked_tab(
            tab_id="Target Role tab",
            title="Target role snapshot",
            lede="Role positioning for this report.",
            locked_title="Role guidance unavailable",
            locked_description="We could not infer role guidance for this report yet.",
            hint=None,
        )

    title = "Target role snapshot" if access == "snapshot" else "Target role deep-dive"
    description = (
        "A quick read on your current role family and adjacent matches from the Target Role tab."
        if access == "snapshot"
        else "Premium positioning from the Target Role tab, including pivot plan and tailored tips."
    )

    roles_markup = _render_tag_line(role.better_fit_roles[:6])
    snapshot = f"""
    <section class="role-snapshot">
      <p class="eyebrow">Role snapshot</p>
      {f'<p class="label">Identified role family</p><p class="body"><strong>{_esc(role.primary_role)}</strong></p>' if role.primary_role else ''}
      <p class="body">{_esc(role.current_resume_read)}</p>
      {f'<p class="label">Top adjacent roles right now</p>{roles_markup}' if role.better_fit_roles else ''}
      {f'<p class="body">{_esc(role.pivot_summary)}</p>' if role.pivot_summary else ''}
    </section>
    """

    premium_markup = ""
    if access == "full" and isinstance(doc.premium_target_role, dict):
        premium = doc.premium_target_role
        positioning = premium.get("positioning_statement")
        if isinstance(positioning, str) and positioning.strip():
            premium_markup += f"""
            <section class="sub-section">
              <h3 class="sub-title">Positioning narrative</h3>
              <p class="body">{_esc(positioning.strip())}</p>
            </section>
            """
        pivot_plan = premium.get("pivot_plan")
        if isinstance(pivot_plan, list):
            cards = []
            for milestone in pivot_plan[:6]:
                if not isinstance(milestone, dict):
                    continue
                phase = milestone.get("phase", "")
                timeframe = milestone.get("timeframe", "")
                focus = milestone.get("focus", "")
                actions = milestone.get("actions") if isinstance(milestone.get("actions"), list) else []
                action_markup = "".join(f"<li>{_esc(str(a))}</li>" for a in actions if isinstance(a, str))
                cards.append(
                    f"""
                    <article class="pivot-card">
                      <p class="body"><strong>{_esc(str(phase))}</strong> · {_esc(str(timeframe))}</p>
                      <p class="body">{_esc(str(focus))}</p>
                      {f'<ul>{action_markup}</ul>' if action_markup else ''}
                    </article>
                    """
                )
            if cards:
                premium_markup += f'<section class="sub-section"><h3 class="sub-title">4-week pivot plan</h3>{"".join(cards)}</section>'

        tips = premium.get("tailored_tips")
        if isinstance(tips, list):
            tip_cards = []
            for tip in tips[:8]:
                if not isinstance(tip, dict):
                    continue
                area = tip.get("area", "")
                text = tip.get("tip", "")
                prompt = tip.get("evidence_prompt", "")
                tip_cards.append(
                    f"""
                    <article class="tip-card">
                      <p class="label">{_esc(str(area))}</p>
                      <p class="body">{_esc(str(text))}</p>
                      {f'<p class="body"><strong>Proof prompt:</strong> {_esc(str(prompt))}</p>' if prompt else ''}
                    </article>
                    """
                )
            if tip_cards:
                premium_markup += f'<section class="sub-section"><h3 class="sub-title">Tailored tips</h3>{"".join(tip_cards)}</section>'

    elif access == "snapshot" and role.pivot_tips:
        tips_markup = "".join(f"<li>{_esc(tip)}</li>" for tip in role.pivot_tips[:6])
        premium_markup = f"<section class=\"sub-section\"><h3 class=\"sub-title\">Pivot tips</h3><ul>{tips_markup}</ul></section>"

    return f"""
    <section class="tab-page tab-page--target-role">
      {_tab_header('Target Role tab', title, description)}
      {snapshot}
      {premium_markup}
    </section>
    """


def _rewrite_entries_markup(rewrites: list[Any]) -> str:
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
            <article class="rewrite-entry">
              <p><span class="rewrite-label">Current</span> <em>{_esc(before)}</em></p>
              <p><span class="rewrite-label rewrite-label--updated">Updated</span> {_esc(after)}</p>
              <p class="rewrite-why">Why this helps: {_esc(why)}</p>
            </article>
            """
        )
    return "".join(chunks)


def _build_rewrite_tab(doc: ReportPdfDocument) -> str:
    access = doc.access.rewrite_tab
    hint = doc.unlock_hints.get("rewrite")

    if access in {"teaser", "none"}:
        return _locked_tab(
            tab_id="Rewrite tab",
            title="Resume rewrite workspace",
            lede="Get before/after bullet rewrites, recruiter scoring, and an ATS-friendly resume draft grounded in your upload.",
            locked_title="Quick-win rewrite tip",
            locked_description="Unlock one actionable rewrite grounded in your resume text and the top missing keywords from your postings.",
            hint=hint,
        )

    rewrites = doc.rewrite_recommendations
    if not rewrites:
        return _locked_tab(
            tab_id="Rewrite tab",
            title="No rewrite suggestions yet",
            lede="Rewrite guidance for this report.",
            locked_title="Rewrite unavailable",
            locked_description="We could not generate rewrite pairs for this report.",
            hint=None,
        )

    visible = rewrites[:1] if access == "one_tip" else rewrites
    is_full = access == "full"
    title = "Quick-win rewrite tip" if access == "one_tip" else "Full rewrite workspace"
    description = (
        "One grounded rewrite from the Rewrite tab."
        if access == "one_tip"
        else "Recruiter scoring, rewrite suggestions, and ATS-friendly draft from the Rewrite tab."
    )

    recruiter_markup = ""
    ats_markup = ""
    if is_full and isinstance(doc.premium_rewrite, dict):
        premium = doc.premium_rewrite
        glance = premium.get("glance") if isinstance(premium.get("glance"), dict) else {}
        if glance:
            recruiter_markup = f"""
            <section class="sub-section">
              <h3 class="sub-title">Recruiter glance review</h3>
              <p class="recruiter-score"><strong>{_esc(str(glance.get('overall', '')))}</strong> <span>{_esc(str(glance.get('label', '')))}</span></p>
              <p class="body">{_esc(str(glance.get('headline', '')))}</p>
            </section>
            """
        ats_text = premium.get("ats_resume_text")
        if isinstance(ats_text, str) and ats_text.strip():
            notes = premium.get("formatting_notes") if isinstance(premium.get("formatting_notes"), list) else []
            notes_markup = "".join(f"<li>{_esc(str(note))}</li>" for note in notes if isinstance(note, str))
            ats_markup = f"""
            <section class="sub-section">
              <h3 class="sub-title">ATS-friendly resume draft</h3>
              {f'<ul>{notes_markup}</ul>' if notes_markup else ''}
              <pre class="ats-resume">{_esc(ats_text.strip())}</pre>
            </section>
            """

    return f"""
    <section class="tab-page tab-page--rewrite">
      {_tab_header('Rewrite tab', title, description)}
      {recruiter_markup}
      <section class="sub-section">
        <h3 class="sub-title">Rewrite suggestions</h3>
        {_rewrite_entries_markup(visible)}
      </section>
      {ats_markup}
    </section>
    """


def _question_block(title: str, items: list[Any]) -> str:
    cleaned = [str(item).strip() for item in items if isinstance(item, str) and str(item).strip()]
    if not cleaned:
        return ""
    list_markup = "".join(f"<li>{_esc(item)}</li>" for item in cleaned)
    return f'<div class="question-block"><h4 class="sub-title">{_esc(title)}</h4><ul>{list_markup}</ul></div>'


def _build_interview_tab(doc: ReportPdfDocument) -> str:
    access = doc.access.interview_tab
    hint = doc.unlock_hints.get("interview")

    if access in {"teaser", "none"}:
        return _locked_tab(
            tab_id="Interview Prep tab",
            title="Interview preparation",
            lede="Rehearse technical and non-technical paths personalized to your chosen JD and uploaded resume.",
            locked_title="Full interview prep",
            locked_description="Unlock JD-personalized questions, technical and behavioral interview paths, and resume-backed talking points.",
            hint=hint,
        )

    prep = doc.interview_prep
    if not prep:
        return _locked_tab(
            tab_id="Interview Prep tab",
            title="Interview preparation",
            lede="Interview paths for this report.",
            locked_title="Interview prep unavailable",
            locked_description="We could not generate interview prep for this report yet.",
            hint=None,
        )

    chosen = prep.chosen_jd if isinstance(prep.chosen_jd, dict) else {}
    paths = prep.paths if isinstance(prep.paths, dict) else {}
    personalized = prep.personalized if isinstance(prep.personalized, dict) else {}

    role_title = str(chosen.get("role_title") or chosen.get("posting_label") or "Primary posting")
    preview = str(chosen.get("preview") or "")
    chosen_label = (
        "Based on your chosen JD from the postings page"
        if chosen.get("explicitly_chosen")
        else "Based on your primary posting for this report"
    )

    primary_questions = paths.get("primary_questions") if isinstance(paths.get("primary_questions"), list) else []
    secondary_questions = paths.get("secondary_questions") if isinstance(paths.get("secondary_questions"), list) else []
    primary_label = str(paths.get("primary_label") or "Primary interview path")
    secondary_label = str(paths.get("secondary_label") or "Secondary interview path")

    is_full = access == "full"
    variant_note = "Full interview pack" if is_full else "Interview prep preview — upgrade to Premium for the complete JD-personalized pack."

    personalized_blocks = ""
    if is_full and isinstance(personalized, dict):
        personalized_blocks = "".join(
            [
                _question_block("Lead with these strengths", personalized.get("strengths") or []),
                _question_block("Gap-focused questions to rehearse", personalized.get("gap_questions") or []),
                _question_block("Questions mapped to this JD", personalized.get("jd_specific_questions") or []),
                _question_block("Talking points from your report", personalized.get("talking_points") or []),
            ]
        )

    return f"""
    <section class="tab-page tab-page--interview">
      {_tab_header('Interview Prep tab', 'Interview preparation', variant_note)}
      <section class="sub-section">
        <h3 class="sub-title">{_esc(chosen_label)}</h3>
        <p class="label">{_esc(role_title)}</p>
        {f'<pre class="jd-preview">{_esc(preview)}</pre>' if preview else ''}
      </section>
      <section class="sub-section">
        <h3 class="sub-title">Interview paths</h3>
        <article class="path-card">{_question_block(primary_label, primary_questions)}</article>
        <article class="path-card">{_question_block(secondary_label, secondary_questions)}</article>
      </section>
      {f'<section class="sub-section"><h3 class="sub-title">Personalized for this role + your resume</h3>{personalized_blocks}</section>' if personalized_blocks else ''}
    </section>
    """


def _format_pipeline_status(status: str, stage: str) -> str:
    return f"{(status or 'unknown').replace('_', ' ').title()} · {(stage or 'unknown').replace('_', ' ').title()}"


def build_merged_report_pdf_html(doc: ReportPdfDocument) -> str:
    """Render the full multi-tab PDF HTML document."""
    tabs = [
        _build_overview_tab(doc),
        _build_target_role_tab(doc),
        _build_rewrite_tab(doc),
        _build_interview_tab(doc),
    ]

    return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>Revue Report — {_esc(doc.job_id)}</title>
  <style>{PDF_STYLES}</style>
</head>
<body>
  <header class="doc-header">
    <h1>Revue Report</h1>
    <p class="doc-meta">Report ID: {_esc(doc.job_id)} · {_esc(_format_pipeline_status(doc.status, doc.stage))} · Tier: {_esc(doc.access.report_tier)}</p>
    <p class="doc-meta">This PDF merges the same tab content visible in your report workflow.</p>
  </header>
  {''.join(tabs)}
  <p class="doc-footer">Generated by Revue.ai</p>
</body>
</html>"""
