"""Tier-aware HTML and PDF export for Revue reports."""

from __future__ import annotations

import html
import io
import logging
import re
from pathlib import Path
from typing import Any

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from xhtml2pdf import pisa

logger = logging.getLogger(__name__)

_FONTS_DIR = Path(__file__).resolve().parent.parent / "static" / "fonts"
_FONTS_REGISTERED = False


def _register_pdf_fonts() -> None:
    """Register embedded TTF fonts for xhtml2pdf (must run before CreatePDF)."""
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return

    font_specs = (
        ("PTSerif", "PTSerif-Regular.ttf"),
        ("PTSerif-Bold", "PTSerif-Bold.ttf"),
        ("PTSans", "PTSans-Regular.ttf"),
        ("PTSans-Bold", "PTSans-Bold.ttf"),
    )
    for name, filename in font_specs:
        path = _FONTS_DIR / filename
        if path.is_file():
            pdfmetrics.registerFont(TTFont(name, str(path)))
        else:
            logger.warning("PDF font file missing: %s", path)

    _FONTS_REGISTERED = True

_REWRITE_LINE = re.compile(
    r'^Rewrite\s+"(?P<before>[\s\S]+?)"\s*->\s*"(?P<after>[\s\S]+?)"\s*\|\s*Why:\s*(?P<why>[\s\S]+)$',
    re.IGNORECASE,
)


def _escape(value: str) -> str:
    return html.escape(value, quote=True)


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _to_percent(value: Any) -> str:
    if not isinstance(value, (int, float)):
        return "n/a"
    return f"{round(float(value) * 100)}%"


def _format_pipeline_status(status: str, stage: str) -> str:
    normalized_status = (status or "unknown").replace("_", " ")
    normalized_stage = (stage or "unknown").replace("_", " ")
    return f"{normalized_status.title()} · {normalized_stage.title()}"


def _format_analysis_mode(summary: dict[str, Any]) -> str:
    return "Gemini-enhanced" if summary.get("llm_enhanced") else "Local heuristic"


def _extract_primary_role(current_resume_read: str | None) -> str | None:
    if not isinstance(current_resume_read, str) or not current_resume_read.strip():
        return None
    patterns = (
        r"\b(?:reads(?:\s+most\s+clearly)?\s+as|as)\s+(?:an?|the)\s+([a-z][a-z0-9/\-\s]+?)(?:\s+with\b|\s+profile\b|\s+role\b|\s+because\b|[.,;]|$)",
        r"\breads\s+(?:most\s+clearly\s+)?as\s+([a-z][a-z0-9/\-\s]+?)(?:\s+with\b|\s+profile\b|\s+role\b|\s+because\b|[.,;]|$)",
    )
    for pattern in patterns:
        match = re.search(pattern, current_resume_read, re.IGNORECASE)
        if match and match.group(1):
            label = match.group(1).strip()
            return " ".join(word.capitalize() if len(word) > 3 else word.upper() for word in label.split())
    return None


def _parse_rewrites(recommendations: list[Any]) -> list[dict[str, str]]:
    parsed: list[dict[str, str]] = []
    for item in recommendations:
        if not isinstance(item, str):
            continue
        match = _REWRITE_LINE.match(item.strip())
        if not match:
            continue
        parsed.append(
            {
                "before": match.group("before").strip(),
                "after": match.group("after").strip(),
                "why": match.group("why").strip(),
            }
        )
    return parsed


def _filter_keywords(keywords: list[Any], *, limit: int = 12) -> list[str]:
    seen: set[str] = set()
    filtered: list[str] = []
    for keyword in keywords:
        if not isinstance(keyword, str):
            continue
        cleaned = keyword.strip().lower()
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        filtered.append(cleaned)
        if len(filtered) >= limit:
            break
    return filtered


def _build_overview_sections(report_json: dict[str, Any], source_documents: dict[str, Any] | None) -> list[dict[str, Any]]:
    summary = _as_dict(report_json.get("summary"))
    highlights = _as_dict(report_json.get("highlights"))
    narrative = _as_dict(report_json.get("narrative"))
    recommendations = [item for item in _as_list(report_json.get("recommendations")) if isinstance(item, str)]

    matched = _filter_keywords(_as_list(highlights.get("matched_keywords")))
    missing = _filter_keywords(_as_list(highlights.get("missing_keywords")))
    strengths = _filter_keywords(_as_list(highlights.get("section_three_strengths")), limit=8)
    tools = _filter_keywords(
        _as_list(highlights.get("tool_keywords")) or _as_list(highlights.get("common_tools")),
        limit=10,
    )

    experience_note = ""
    resume_level = narrative.get("resume_experience_level")
    posting_level = narrative.get("posting_experience_level")
    if isinstance(resume_level, str) and isinstance(posting_level, str):
        experience_note = (
            f" Your resume signals a {resume_level}-level candidate; these postings target {posting_level}-level."
        )

    overview_text = narrative.get("overview")
    if not isinstance(overview_text, str) or not overview_text.strip():
        overview_text = (
            f"Overall fit currently reads as {summary.get('fit_label', 'n/a')}, with a match score of "
            f"{_to_percent(summary.get('match_score'))} and an alignment similarity of "
            f"{_to_percent(summary.get('embedding_similarity'))}.{experience_note}"
        )

    strengths_body = narrative.get("strengths_summary")
    if not isinstance(strengths_body, str) or not strengths_body.strip():
        strengths_body = (
            f"Your resume clearly addresses the following requirements from the postings: {', '.join(strengths[:6])}."
            if strengths
            else "No dominant strengths were detected in the current pass."
        )

    gaps_body = narrative.get("gaps_summary")
    if not isinstance(gaps_body, str) or not gaps_body.strip():
        gaps_body = (
            "These signals appear more often in the postings than in your current resume language."
            if missing
            else "No major missing or under-emphasized signals were detected."
        )

    non_rewrite_recommendations = [item for item in recommendations if not _REWRITE_LINE.match(item.strip())]

    return [
        {"title": "Overall Assessment", "body": overview_text, "items": []},
        {
            "title": "Most Common Tools and Requirements",
            "body": None if tools else "No recurring tools or terms were detected in the postings.",
            "items": tools,
        },
        {
            "title": "Where Your Resume Is Strongest",
            "body": strengths_body,
            "items": strengths,
        },
        {
            "title": "What's Missing or Under-Emphasized",
            "body": gaps_body,
            "items": missing,
        },
        {
            "title": "Recommended Next Steps",
            "body": None if non_rewrite_recommendations else "No recommendations were generated.",
            "items": non_rewrite_recommendations,
        },
    ]


def _section_markup(sections: list[dict[str, Any]]) -> str:
    chunks: list[str] = []
    for section in sections:
        if section.get("title") == "Recommended Next Steps":
            continue
        items = section.get("items") if isinstance(section.get("items"), list) else []
        item_markup = "".join(
            f'<span class="tag">{_escape(str(item))}</span>' for item in items if isinstance(item, str)
        )
        body = section.get("body")
        body_markup = f'<p class="body">{_escape(str(body))}</p>' if isinstance(body, str) and body.strip() else ""
        chunks.append(
            f"""
            <section class="report-section">
              <h2>{_escape(str(section.get("title", "")))}</h2>
              {f'<div class="tags">{item_markup}</div>' if item_markup else ''}
              {body_markup}
            </section>
            """
        )
    return "".join(chunks)


def _conclusion_markup(
    sections: list[dict[str, Any]],
    role_positioning: dict[str, Any],
    *,
    rewrite_access_level: str,
) -> str:
    recommendation = next((section for section in sections if section.get("title") == "Recommended Next Steps"), None)
    if recommendation is None:
        return ""

    current_resume_read = role_positioning.get("current_resume_read")
    primary_role = _extract_primary_role(current_resume_read if isinstance(current_resume_read, str) else None)
    role_markup = ""
    if primary_role or (isinstance(current_resume_read, str) and current_resume_read.strip()):
        role_markup = f"""
        <div class="role-box">
          <p class="eyebrow">At a glance</p>
          {f'<p><strong>Current read:</strong> {_escape(primary_role)}</p>' if primary_role else ''}
          {f'<p class="body">{_escape(current_resume_read.strip())}</p>' if isinstance(current_resume_read, str) and current_resume_read.strip() else ''}
        </div>
        """

    items = recommendation.get("items") if isinstance(recommendation.get("items"), list) else []
    non_rewrite_items = [item for item in items if isinstance(item, str) and not _REWRITE_LINE.match(item.strip())]
    if rewrite_access_level in {"teaser", "none"}:
        non_rewrite_items = [
            item
            for item in non_rewrite_items
            if "| Why:" not in item and "| why:" not in item.lower()
        ]
    list_markup = "".join(f"<li>{_escape(item)}</li>" for item in non_rewrite_items)
    body = recommendation.get("body")
    body_markup = f'<p class="body">{_escape(str(body))}</p>' if isinstance(body, str) and body.strip() else ""

    return f"""
    <section class="report-section conclusion">
      <h2>{_escape(str(recommendation.get("title", "Recommended Next Steps")))}</h2>
      {role_markup}
      {f'<ul>{list_markup}</ul>' if list_markup else body_markup}
    </section>
    """


def _target_role_markup(role_positioning: dict[str, Any], *, access_level: str) -> str:
    if access_level not in {"snapshot", "full"}:
        return ""

    current_resume_read = role_positioning.get("current_resume_read")
    better_fit_roles = [role for role in _as_list(role_positioning.get("better_fit_roles")) if isinstance(role, str)]
    pivot_summary = role_positioning.get("pivot_summary")
    pivot_tips = [tip for tip in _as_list(role_positioning.get("pivot_tips")) if isinstance(tip, str)]
    primary_role = _extract_primary_role(current_resume_read if isinstance(current_resume_read, str) else None)

    snapshot_markup = f"""
    <section class="report-section page-break">
      <h2>Target Role — {_escape('Snapshot' if access_level == 'snapshot' else 'Deep-dive')}</h2>
      {f'<p class="eyebrow">Identified role family</p><p><strong>{_escape(primary_role)}</strong></p>' if primary_role else ''}
      {f'<p class="body">{_escape(current_resume_read.strip())}</p>' if isinstance(current_resume_read, str) and current_resume_read.strip() else ''}
      {f'<p class="eyebrow">Top adjacent roles right now</p><p class="body">{_escape(", ".join(better_fit_roles[:3]))}</p>' if better_fit_roles else ''}
      {f'<p class="body">{_escape(pivot_summary.strip())}</p>' if isinstance(pivot_summary, str) and pivot_summary.strip() else ''}
    </section>
    """

    if access_level == "snapshot":
        return snapshot_markup

    tips_markup = "".join(f"<li>{_escape(tip)}</li>" for tip in pivot_tips[:6])
    return snapshot_markup + (
        f"""
        <section class="report-section">
          <h3>Tailored pivot tips</h3>
          {f'<ul>{tips_markup}</ul>' if tips_markup else '<p class="body">No pivot tips were generated for this report.</p>'}
        </section>
        """
        if tips_markup
        else ""
    )


def _rewrite_markup(recommendations: list[Any], *, access_level: str) -> str:
    if access_level not in {"one_tip", "full"}:
        return ""

    rewrites = _parse_rewrites(recommendations)
    if not rewrites:
        return ""

    visible = rewrites[:1] if access_level == "one_tip" else rewrites
    entries = []
    for rewrite in visible:
        entries.append(
            f"""
            <div class="rewrite-entry">
              <p><span class="label">Current</span> <em>{_escape(rewrite['before'])}</em></p>
              <p><span class="label label--updated">Updated</span> {_escape(rewrite['after'])}</p>
              <p class="why">Why this helps: {_escape(rewrite['why'])}</p>
            </div>
            """
        )

    title = "Quick-win rewrite tip" if access_level == "one_tip" else "Rewrite workspace"
    return f"""
    <section class="report-section page-break">
      <h2>{_escape(title)}</h2>
      {''.join(entries)}
    </section>
    """


def _interview_markup(highlights: dict[str, Any], *, access_level: str) -> str:
    if access_level != "full":
        return ""

    strengths = [item for item in _as_list(highlights.get("section_three_strengths")) if isinstance(item, str)][:4]
    missing = [item for item in _as_list(highlights.get("missing_keywords")) if isinstance(item, str)][:4]

    strength_questions = [
        f"Tell me about a project where {strength} made a measurable difference."
        for strength in strengths
    ]
    gap_questions = [
        f"How have you used {gap} in a recent role, and what was the outcome?"
        for gap in missing
    ]

    if not strength_questions and not gap_questions:
        return ""

    strength_markup = "".join(f"<li>{_escape(question)}</li>" for question in strength_questions)
    gap_markup = "".join(f"<li>{_escape(question)}</li>" for question in gap_questions)

    return f"""
    <section class="report-section page-break">
      <h2>Interview Prep</h2>
      <p class="body">Practice technical and behavioral interview paths built from your posting and resume signals.</p>
      {f'<h3>Lead with these strengths</h3><ul>{strength_markup}</ul>' if strength_markup else ''}
      {f'<h3>Gap-focused questions to rehearse</h3><ul>{gap_markup}</ul>' if gap_markup else ''}
    </section>
    """


def _source_documents_markup(source_documents: dict[str, Any] | None) -> str:
    if not isinstance(source_documents, dict):
        return ""

    resume_text = source_documents.get("resume_text")
    postings = [posting for posting in _as_list(source_documents.get("postings")) if isinstance(posting, str)]

    chunks: list[str] = []
    if isinstance(resume_text, str) and resume_text.strip():
        formatted = _escape(resume_text).replace("\n", "<br />")
        chunks.append(
            f"""
            <section class="report-section page-break">
              <h2>Uploaded Resume Text</h2>
              <div class="source-box">{formatted}</div>
            </section>
            """
        )

    if postings:
        posting_chunks = []
        for index, posting in enumerate(postings, start=1):
            formatted = _escape(posting.strip()).replace("\n", "<br />")
            posting_chunks.append(
                f"""
                <article class="source-posting">
                  <p class="eyebrow">Posting {index}</p>
                  <div class="source-box">{formatted}</div>
                </article>
                """
            )
        chunks.append(
            f"""
            <section class="report-section page-break">
              <h2>Uploaded Job Postings</h2>
              {''.join(posting_chunks)}
            </section>
            """
        )

    return "".join(chunks)


def build_report_pdf_html(
    *,
    job_id: str,
    status: str,
    stage: str,
    report_json: dict[str, Any],
    access: dict[str, Any],
    source_documents: dict[str, Any] | None = None,
) -> str:
    """Build tier-aware HTML used for PDF export."""
    report_tier = str(access.get("report_tier", "trial"))
    target_role_tab = str(access.get("target_role_tab", "teaser"))
    rewrite_tab = str(access.get("rewrite_tab", "teaser"))
    interview_tab = str(access.get("interview_tab", "teaser"))
    summary = _as_dict(report_json.get("summary"))
    highlights = _as_dict(report_json.get("highlights"))
    narrative = _as_dict(report_json.get("narrative"))
    role_positioning = _as_dict(narrative.get("role_positioning"))
    recommendations = _as_list(report_json.get("recommendations"))

    sections = _build_overview_sections(report_json, source_documents)
    fit_label = str(summary.get("fit_label", "n/a")).upper()

    metrics_markup = f"""
    <div class="metrics">
      <div class="metric"><p class="eyebrow">Match Score</p><p class="metric-value">{_to_percent(summary.get('match_score'))}</p></div>
      <div class="metric"><p class="eyebrow">Fit Level</p><p class="metric-value">{_escape(fit_label)}</p></div>
      <div class="metric"><p class="eyebrow">Alignment Similarity</p><p class="metric-value">{_to_percent(summary.get('embedding_similarity'))}</p></div>
    </div>
    """

    tier_appendix = "".join(
        [
            _target_role_markup(role_positioning, access_level=target_role_tab),
            _rewrite_markup(recommendations, access_level=rewrite_tab),
            _interview_markup(highlights, access_level=interview_tab),
        ]
    )

    return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>Revue Report — {_escape(job_id)}</title>
  <style>
    @page {{
      size: letter;
      margin: 0.65in;
    }}
    body {{
      font-family: Georgia, serif;
      color: #202625;
      font-size: 11pt;
      line-height: 1.55;
    }}
    h1 {{
      margin: 0 0 4px;
      font-size: 24pt;
      letter-spacing: -0.01em;
    }}
    h2 {{
      margin: 0 0 10px;
      font-size: 10pt;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: #5b6662;
    }}
    h3 {{
      margin: 18px 0 8px;
      font-size: 11pt;
      color: #2d3834;
    }}
    .header {{
      border-bottom: 2px solid #202625;
      padding-bottom: 14px;
      margin-bottom: 12px;
    }}
    .meta {{
      margin: 0;
      color: #5b6662;
      font-size: 9pt;
    }}
    .metrics {{
      display: table;
      width: 100%;
      margin: 14px 0 0;
      border-spacing: 10px 0;
    }}
    .metric {{
      display: table-cell;
      width: 33%;
      border: 1px solid #e1d6c3;
      border-radius: 8px;
      padding: 12px;
      vertical-align: top;
    }}
    .metric-value {{
      margin: 0;
      font-size: 20pt;
      font-weight: 700;
    }}
    .eyebrow {{
      margin: 0 0 4px;
      font-size: 8pt;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: #5b6662;
    }}
    .report-section {{
      margin-top: 22px;
      padding-top: 16px;
      border-top: 1px solid #e1d6c3;
      page-break-inside: avoid;
    }}
    .page-break {{
      page-break-before: always;
    }}
    .tags {{
      margin-top: 8px;
    }}
    .tag {{
      display: inline-block;
      margin: 0 8px 8px 0;
      padding: 5px 10px;
      border-radius: 999px;
      background: #f2ede3;
      border: 1px solid #e1d6c3;
      font-size: 9pt;
    }}
    .body {{
      margin: 10px 0 0;
      line-height: 1.65;
    }}
    ul {{
      margin: 10px 0 0;
      padding-left: 18px;
    }}
    li {{
      margin-bottom: 8px;
    }}
    .role-box {{
      margin-top: 12px;
      padding: 12px;
      border: 1px solid rgba(122, 109, 86, 0.22);
      border-radius: 12px;
      background: #fbf8f2;
    }}
    .rewrite-entry {{
      margin-top: 12px;
      padding-bottom: 10px;
      border-bottom: 1px dashed rgba(29, 42, 38, 0.14);
    }}
    .label {{
      display: inline-block;
      margin-right: 8px;
      padding: 2px 7px;
      border-radius: 999px;
      border: 1px solid rgba(122, 109, 86, 0.28);
      background: #f0ebe2;
      font-size: 8pt;
      text-transform: uppercase;
      letter-spacing: 0.06em;
    }}
    .label--updated {{
      border-color: rgba(72, 112, 86, 0.34);
      background: #e4f2e8;
      color: #2f5a43;
    }}
    .why {{
      margin: 8px 0 0;
      font-size: 10pt;
      color: #3b4f49;
    }}
    .source-box {{
      padding: 12px;
      border: 1px solid #e1d6c3;
      border-radius: 10px;
      background: #fbf8f2;
      font-size: 9pt;
      line-height: 1.6;
      white-space: normal;
    }}
    .source-posting {{
      margin-top: 10px;
    }}
    .footer {{
      margin-top: 28px;
      font-size: 8pt;
      color: #9aada8;
    }}
  </style>
</head>
<body>
  <div class="header">
    <h1>Revue Report</h1>
    <p class="meta">Report ID: {_escape(job_id)} · {_escape(_format_pipeline_status(status, stage))}</p>
    <p class="meta">Analysis mode: {_escape(_format_analysis_mode(summary))} · Tier: {_escape(report_tier)}</p>
  </div>
  {metrics_markup}
  {_section_markup(sections)}
  {_conclusion_markup(sections, role_positioning, rewrite_access_level=rewrite_tab)}
  {tier_appendix}
  {_source_documents_markup(source_documents)}
  <p class="footer">Generated by Revue.ai</p>
</body>
</html>"""


def render_report_pdf(html_content: str) -> bytes:
    """Convert HTML content into a PDF byte stream."""
    _register_pdf_fonts()
    buffer = io.BytesIO()
    result = pisa.CreatePDF(
        src=html_content,
        dest=buffer,
        encoding="utf-8",
        link_callback=_pdf_link_callback,
    )
    if result.err:
        raise RuntimeError("PDF generation failed.")
    return buffer.getvalue()


def _pdf_link_callback(uri: str, rel: str) -> str:
    """Block remote resource fetches during PDF rendering (SSRF hardening)."""
    normalized = uri.strip().lower()
    if normalized.startswith(("http://", "https://", "ftp://", "file://", "//")):
        logger.warning("Blocked remote PDF resource fetch: uri=%s rel=%s", uri, rel)
        return ""
    return uri


def generate_report_pdf_bytes(
    *,
    job_id: str,
    status: str,
    stage: str,
    report_json: dict[str, Any],
    access: dict[str, Any],
    source_documents: dict[str, Any] | None = None,
) -> bytes:
    """Build tier-aware HTML and return formatted PDF bytes."""
    html_content = build_report_pdf_html(
        job_id=job_id,
        status=status,
        stage=stage,
        report_json=report_json,
        access=access,
        source_documents=source_documents,
    )
    return render_report_pdf(html_content)
