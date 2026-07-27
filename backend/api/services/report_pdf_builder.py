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
        <td class="fit-emphasis">
          <p class="eyebrow">3. Fit Level</p>
          <p class="metric-value metric-value--emphasis">{_esc(summary.fit_label)}</p>
          <p class="metric-value metric-value--combined">{_esc(summary.combined_fit_score)}</p>
          <p class="metric-note">Combined average — your overall result</p>
        </td>
      </tr>
    </table>
    """


def _fit_legend_markup(doc: ReportPdfDocument) -> str:
    active_band = doc.active_fit_band.get("label", "") if isinstance(doc.active_fit_band, dict) else ""
    match_band = doc.match_band.get("label", "") if isinstance(doc.match_band, dict) else ""
    embedding_band = doc.embedding_band.get("label", "") if isinstance(doc.embedding_band, dict) else ""
    guidance = doc.active_fit_band.get("guidance", "") if isinstance(doc.active_fit_band, dict) else ""
    scores = doc.fit_scores if isinstance(doc.fit_scores, dict) else {}
    match_pct = scores.get("match_score")
    embedding_pct = scores.get("embedding_similarity")
    match_pct_label = f"{round(float(match_pct) * 100)}%" if isinstance(match_pct, (int, float)) else "n/a"
    embedding_pct_label = f"{round(float(embedding_pct) * 100)}%" if isinstance(embedding_pct, (int, float)) else "n/a"

    band_rows = []
    fit_label = doc.report_summary.fit_label.upper()
    for band in doc.fit_bands if isinstance(doc.fit_bands, list) else []:
        if not isinstance(band, dict):
            continue
        label = str(band.get("label", ""))
        is_active = label.upper() == fit_label
        min_match = band.get("min_match_score", 0)
        min_embedding = band.get("min_embedding_similarity", 0)
        match_threshold = f"{round(float(min_match) * 100)}%+" if isinstance(min_match, (int, float)) else "n/a"
        embedding_threshold = f"{round(float(min_embedding) * 100)}%+" if isinstance(min_embedding, (int, float)) else "n/a"
        combined = (
            f'<p class="body"><strong>Your combined fit:</strong> {_esc(doc.report_summary.combined_fit_score)}</p>'
            if is_active
            else ""
        )
        band_rows.append(
            f"""
            <div class="fit-band-scale__cell{' fit-band-scale__cell--active' if is_active else ''}">
              <p class="body"><strong>{_esc(label)}</strong></p>
              <p class="body">Match Score: {match_threshold}</p>
              <p class="body">Alignment Similarity: {embedding_threshold}</p>
              {combined}
            </div>
            """
        )

    return f"""
    <section class="fit-legend section-block">
      <p class="eyebrow">Fit Legend</p>
      <p class="body">Fit Level is the band below when both metrics meet the thresholds. Your combined average is {_esc(doc.report_summary.combined_fit_score)}.</p>
      <p class="body"><strong>Keyword track:</strong> {_esc(match_band)} · {match_pct_label}</p>
      <p class="body"><strong>Alignment track:</strong> {_esc(embedding_band)} · {embedding_pct_label}</p>
      <div class="fit-band-scale">{''.join(band_rows)}</div>
      <p class="body"><strong>Current:</strong> {_esc(active_band)}. {_esc(guidance)} {_esc(doc.legend_guidance)}</p>
    </section>
    """


def _section_card(section: ReportPdfSection, index: int) -> str:
    return f"""
    <article class="report-card section-block">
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
            <div class="subsection-divider">
              <p class="eyebrow">At a glance</p>
              {f'<p class="body"><strong>Current read:</strong> {_esc(role.primary_role)}</p>' if role.primary_role else ''}
              <p class="body">{_esc(role.current_resume_read)}</p>
            </div>
            """
        others = doc.grouped_recommendations.get("others") if isinstance(doc.grouped_recommendations, dict) else []
        others_list = [item for item in others if isinstance(item, str)] if isinstance(others, list) else []
        list_markup = "".join(f"<li>{_esc(item)}</li>" for item in others_list)
        body_markup = _format_body_paragraphs(rec.body) if rec.body and not others_list else ""
        conclusion = f"""
        <article class="report-conclusion section-block">
          <p class="eyebrow">Conclusion</p>
          <h3 class="card-title">{_esc(rec.title)}</h3>
          {role_markup}
          {f'<ul class="recommendation-list">{list_markup}</ul>' if list_markup else body_markup}
        </article>
        """

    return f"""
    <section class="workflow-page workflow-page--overview">
      {_workflow_header('Overview', 'Fit overview and report sections', 'Keyword overlap, alignment similarity, and the generated report sections from your workflow.')}
      {_fit_formula_markup(doc)}
      <section class="fit-guide section-block">
        <p class="eyebrow">{_esc(doc.fit_guide_title)}</p>
        <p class="body">{_esc(doc.fit_guide_body)}</p>
      </section>
      {_fit_legend_markup(doc)}
      {sections_markup}
      {conclusion}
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


def _snapshot_tile(doc: ReportPdfDocument, role: Any) -> str:
    snapshot = doc.target_role_snapshot if isinstance(doc.target_role_snapshot, dict) else {}
    roles_markup = _render_tag_line(role.better_fit_roles[:6])
    strengths = snapshot.get("top_strengths") if isinstance(snapshot.get("top_strengths"), list) else []
    gaps = snapshot.get("top_gaps") if isinstance(snapshot.get("top_gaps"), list) else []
    similarities = snapshot.get("posting_similarities") if isinstance(snapshot.get("posting_similarities"), list) else []

    strength_markup = _render_tag_line([str(item) for item in strengths if isinstance(item, str)])
    gap_markup = _render_tag_line([str(item) for item in gaps if isinstance(item, str)])
    sim_markup = "".join(
        f"<li>Posting {index + 1}: {round(float(score) * 100)}%</li>"
        for index, score in enumerate(similarities)
        if isinstance(score, (int, float))
    )

    target_label = snapshot.get("target_posting_label")
    target_score = snapshot.get("target_posting_fit_score")
    target_markup = ""
    if isinstance(target_label, str) and target_label.strip():
        score_note = f" · {round(float(target_score) * 100)}% similarity" if isinstance(target_score, (int, float)) else ""
        target_markup = f'<p class="label">Target posting: <strong>{_esc(target_label.strip())}</strong>{score_note}</p>'

    snapshot_summary = snapshot.get("snapshot_summary")
    summary_markup = f'<p class="body">{_esc(str(snapshot_summary))}</p>' if isinstance(snapshot_summary, str) and snapshot_summary.strip() else ""

    return f"""
    <section class="tab-tile section-block">
      <p class="eyebrow">Role snapshot</p>
      {f'<p class="label">Identified role family</p><p class="body"><strong>{_esc(role.primary_role)}</strong></p>' if role.primary_role else ''}
      {target_markup}
      <p class="body">{_esc(role.current_resume_read)}</p>
      {summary_markup}
      {f'<div class="subsection-divider"><p class="label">Top adjacent roles right now</p>{roles_markup}</div>' if role.better_fit_roles else ''}
      {f'<div class="subsection-divider"><p class="label">Top strengths</p>{strength_markup}</div>' if strength_markup else ''}
      {f'<div class="subsection-divider"><p class="label">Top gaps</p>{gap_markup}</div>' if gap_markup else ''}
      {f'<div class="subsection-divider"><p class="label">Posting similarity scores</p><ul>{sim_markup}</ul></div>' if sim_markup else ''}
    </section>
    """


def _build_target_role_tab(doc: ReportPdfDocument) -> str:
    access = doc.access.target_role_tab
    hint = doc.unlock_hints.get("target_role")

    if access in {"teaser", "none"}:
        return _locked_tab(
            step="Target Role",
            title="Where this resume fits today",
            lede="See how recruiters read your profile, which adjacent roles match now, and how to pivot toward your target family.",
            locked_title="Target role deep-dive",
            locked_description="Unlock a 4-week pivot plan, tailored tips, and premium positioning guidance beyond the Overview conclusion.",
            hint=hint,
        )

    role = doc.role_guidance
    if not role:
        return _locked_tab(
            step="Target Role",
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
        else "Premium positioning goes beyond the Overview conclusion with a sequenced pivot plan and tailored proof prompts."
    )

    premium_markup = ""
    if access == "full" and isinstance(doc.premium_target_role, dict):
        premium = doc.premium_target_role
        positioning = premium.get("positioning_statement")
        if isinstance(positioning, str) and positioning.strip():
            premium_markup += f"""
            <section class="tab-tile section-block">
              <p class="tile-title">Positioning narrative</p>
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
                    <article class="inner-card">
                      <p class="body"><strong>{_esc(str(phase))}</strong> · {_esc(str(timeframe))}</p>
                      <p class="body">{_esc(str(focus))}</p>
                      {f'<ul>{action_markup}</ul>' if action_markup else ''}
                    </article>
                    """
                )
            if cards:
                premium_markup += f'<section class="tab-tile section-block"><p class="tile-title">4-week pivot plan</p>{"".join(cards)}</section>'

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
                    <article class="inner-card">
                      <p class="label">{_esc(str(area))}</p>
                      <p class="body">{_esc(str(text))}</p>
                      {f'<p class="body"><strong>Proof prompt:</strong> {_esc(str(prompt))}</p>' if prompt else ''}
                    </article>
                    """
                )
            if tip_cards:
                premium_markup += f'<section class="tab-tile section-block"><p class="tile-title">Tailored tips</p>{"".join(tip_cards)}</section>'

    elif access == "snapshot" and role.pivot_tips:
        tips_markup = "".join(f"<li>{_esc(tip)}</li>" for tip in role.pivot_tips[:6])
        premium_markup = f'<section class="tab-tile section-block"><p class="tile-title">Pivot tips</p><ul>{tips_markup}</ul></section>'

    return f"""
    <section class="workflow-page">
      {_workflow_header('Target Role', title, description)}
      {_snapshot_tile(doc, role)}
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
            <article class="inner-card">
              <p><span class="rewrite-label">Current</span> <em>{_esc(before)}</em></p>
              <p><span class="rewrite-label rewrite-label--updated">Updated</span> {_esc(after)}</p>
              <p class="rewrite-why">Why this helps: {_esc(why)}</p>
            </article>
            """
        )
    return "".join(chunks)


def _recruiter_tile(premium: dict[str, Any]) -> str:
    glance = premium.get("glance") if isinstance(premium.get("glance"), dict) else {}
    deep_dive = premium.get("deep_dive") if isinstance(premium.get("deep_dive"), dict) else {}
    if not glance and not deep_dive:
        return ""

    signals = glance.get("signals") if isinstance(glance.get("signals"), list) else []
    signal_markup = "".join(
        f"""
        <article class="inner-card">
          <p class="body"><strong>{_esc(str(signal.get('label', '')))}</strong> · {_esc(str(signal.get('score', '')))}</p>
          <p class="body">{_esc(str(signal.get('note', '')))}</p>
        </article>
        """
        for signal in signals
        if isinstance(signal, dict)
    )

    deep_markup = ""
    if deep_dive:
        summary = deep_dive.get("summary")
        sections = deep_dive.get("sections") if isinstance(deep_dive.get("sections"), list) else []
        section_markup = "".join(
            f"""
            <article class="inner-card">
              <p class="tile-title">{_esc(str(section.get('title', '')))}</p>
              <p class="body"><strong>Assessment:</strong> {_esc(str(section.get('assessment', '')))}</p>
              <p class="body"><strong>Fix:</strong> {_esc(str(section.get('fix', '')))}</p>
            </article>
            """
            for section in sections
            if isinstance(section, dict)
        )
        deep_markup = f"""
        <div class="subsection-divider">
          <p class="tile-title">Deeper recruiter read</p>
          {f'<p class="body">{_esc(str(summary))}</p>' if summary else ''}
          {section_markup}
        </div>
        """

    return f"""
    <section class="tab-tile section-block">
      <p class="tile-title">Recruiter glance review</p>
      {f'<p class="recruiter-score"><strong>{_esc(str(glance.get("overall", "")))}</strong> <span>{_esc(str(glance.get("label", "")))}</span></p>' if glance else ''}
      {f'<p class="body">{_esc(str(glance.get("headline", "")))}</p>' if glance.get("headline") else ''}
      {signal_markup}
      {deep_markup}
    </section>
    """


def _build_rewrite_tab(doc: ReportPdfDocument) -> str:
    access = doc.access.rewrite_tab
    hint = doc.unlock_hints.get("rewrite")

    if access in {"teaser", "none"}:
        return _locked_tab(
            step="Rewrite",
            title="Resume rewrite workspace",
            lede="Get before/after bullet rewrites, recruiter scoring, and an ATS-friendly resume draft grounded in your upload.",
            locked_title="Quick-win rewrite tip",
            locked_description="Unlock one actionable rewrite grounded in your resume text and the top missing keywords from your postings.",
            hint=hint,
        )

    rewrites = doc.rewrite_recommendations
    if not rewrites:
        return _locked_tab(
            step="Rewrite",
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
        else "Start with how a recruiter would read your resume at a glance, then apply rewrites and export an ATS-friendly draft."
    )

    recruiter_markup = _recruiter_tile(doc.premium_rewrite) if is_full and isinstance(doc.premium_rewrite, dict) else ""
    ats_markup = ""
    if is_full and isinstance(doc.premium_rewrite, dict):
        premium = doc.premium_rewrite
        ats_text = premium.get("ats_resume_text")
        if isinstance(ats_text, str) and ats_text.strip():
            notes = premium.get("formatting_notes") if isinstance(premium.get("formatting_notes"), list) else []
            notes_markup = "".join(f"<li>{_esc(str(note))}</li>" for note in notes if isinstance(note, str))
            keywords = premium.get("keywords_added") if isinstance(premium.get("keywords_added"), list) else []
            keyword_markup = (
                f'<p class="body"><strong>Keywords to surface explicitly:</strong> {_esc(", ".join(str(k) for k in keywords))}</p>'
                if keywords
                else ""
            )
            ats_markup = f"""
            <section class="tab-tile section-block">
              <p class="tile-title">ATS-friendly resume draft</p>
              {f'<ul>{notes_markup}</ul>' if notes_markup else ''}
              {keyword_markup}
              <pre class="ats-resume">{_esc(ats_text.strip())}</pre>
            </section>
            """

    return f"""
    <section class="workflow-page">
      {_workflow_header('Rewrite', title, description)}
      {recruiter_markup}
      <section class="tab-tile section-block">
        <p class="tile-title">Rewrite suggestions</p>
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
    return f'<div class="inner-card"><p class="tile-title">{_esc(title)}</p><ul>{list_markup}</ul></div>'


def _build_interview_tab(doc: ReportPdfDocument) -> str:
    access = doc.access.interview_tab
    hint = doc.unlock_hints.get("interview")

    if access in {"teaser", "none"}:
        return _locked_tab(
            step="Interview Prep",
            title="Interview preparation",
            lede="Rehearse technical and non-technical paths personalized to your chosen JD and uploaded resume.",
            locked_title="Full interview prep",
            locked_description="Unlock JD-personalized questions, technical and behavioral interview paths, and resume-backed talking points.",
            hint=hint,
        )

    prep = doc.interview_prep
    if not prep:
        return _locked_tab(
            step="Interview Prep",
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
    <section class="workflow-page">
      {_workflow_header('Interview Prep', 'Interview preparation', 'Practice technical and non-technical interview paths built from your chosen posting and resume signals.')}
      <section class="tab-tile tab-tile--highlight section-block">
        <p class="jd-source">{_esc(chosen_label)}</p>
        <p class="jd-role">{_esc(role_title)}</p>
        {f'<pre class="jd-preview">{_esc(preview)}</pre>' if preview else ''}
      </section>
      <section class="tab-tile section-block">
        <p class="tile-title">Interview paths</p>
        {_question_block(primary_label, primary_questions)}
        {_question_block(secondary_label, secondary_questions)}
      </section>
      {f'<section class="tab-tile section-block"><p class="tile-title">Personalized for this role + your resume</p>{personalized_blocks}</section>' if personalized_blocks else ''}
    </section>
    """


def _build_source_documents(doc: ReportPdfDocument) -> str:
    source = doc.source_documents if isinstance(doc.source_documents, dict) else {}
    resume_text = source.get("resume_text") if isinstance(source.get("resume_text"), str) else doc.resume_text
    postings = source.get("postings") if isinstance(source.get("postings"), list) else []
    target_index = source.get("target_posting_index")

    posting_markup = ""
    cleaned_postings = [str(posting).strip() for posting in postings if isinstance(posting, str) and str(posting).strip()]
    if cleaned_postings:
        cards = []
        for index, posting in enumerate(cleaned_postings):
            is_target = isinstance(target_index, int) and target_index == index
            label = f"Job posting {index + 1}{' · Primary posting for this report' if is_target else ''}"
            cards.append(
                f"""
                <article class="inner-card{' tab-tile--highlight' if is_target else ''}">
                  <p class="label">{_esc(label)}</p>
                  <pre class="source-text">{_esc(posting)}</pre>
                </article>
                """
            )
        posting_markup = f'<div>{"".join(cards)}</div>'

    resume_markup = ""
    if isinstance(resume_text, str) and resume_text.strip():
        resume_markup = f"""
        <article class="tab-tile section-block">
          <p class="tile-title">Uploaded resume text</p>
          <pre class="source-text">{_esc(resume_text.strip())}</pre>
        </article>
        """

    if not posting_markup and not resume_markup:
        return ""

    return f"""
    <section class="workflow-page">
      {_workflow_header('Source Documents', 'Resume and job postings from your workflow', 'The uploaded materials used to generate this report.')}
      {posting_markup}
      {resume_markup}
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
        _build_source_documents(doc),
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
    <section class="report-metadata">
      <p class="report-metadata__title">Report Metadata</p>
      <p class="report-metadata__line"><strong>Report ID:</strong> {_esc(doc.job_id)}</p>
      <p class="report-metadata__line"><strong>Status:</strong> {_esc(_format_pipeline_status(doc.status, doc.stage))}</p>
      <p class="report-metadata__line"><strong>Report tier:</strong> {_esc(doc.access.report_tier)}</p>
    </section>
  </header>
  {''.join(tab for tab in tabs if tab)}
  <p class="doc-footer">Generated by Revue.ai</p>
</body>
</html>"""
