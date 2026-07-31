"""Structured report payload for SSRF-safe PDF rendering."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ReportPdfAccess(BaseModel):
    report_tier: str
    target_role_tab: str = "teaser"
    rewrite_tab: str = "teaser"
    interview_tab: str = "teaser"
    pdf_download: bool = True


class ReportPdfSummary(BaseModel):
    match_score: str
    embedding_similarity: str
    combined_fit_score: str
    fit_label: str


class ReportPdfSection(BaseModel):
    title: str
    body: str | None = None
    items: list[str] = Field(default_factory=list)


class ReportPdfRoleGuidance(BaseModel):
    primary_role: str | None = None
    current_resume_read: str
    better_fit_roles: list[str] = Field(default_factory=list)
    pivot_summary: str
    pivot_tips: list[str] = Field(default_factory=list)


class ReportPdfRewriteEntry(BaseModel):
    before: str
    after: str
    why: str


class ReportPdfInterviewPrep(BaseModel):
    chosen_jd: dict[str, Any] = Field(default_factory=dict)
    paths: dict[str, Any] = Field(default_factory=dict)
    personalized: dict[str, Any] = Field(default_factory=dict)
    tool_prep: list[dict[str, Any]] = Field(default_factory=list)
    questions_to_ask: dict[str, Any] = Field(default_factory=dict)


class ReportPdfUnlockHint(BaseModel):
    unlock_tier: str
    credit_cost: int
    price_label: str


class ReportPdfDocument(BaseModel):
    """Validated structured report content — server builds HTML; no client HTML accepted."""

    job_id: str = Field(..., min_length=8, max_length=64)
    status: str
    stage: str
    access: ReportPdfAccess
    report_summary: ReportPdfSummary
    core_sections: list[ReportPdfSection] = Field(default_factory=list)
    recommendation_section: ReportPdfSection | None = None
    role_guidance: ReportPdfRoleGuidance | None = None
    grouped_recommendations: dict[str, Any] = Field(default_factory=dict)
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    rewrite_recommendations: list[ReportPdfRewriteEntry] = Field(default_factory=list)
    interview_prep: ReportPdfInterviewPrep | None = None
    resume_text: str = ""
    legend_guidance: str = ""
    active_fit_band: dict[str, Any] = Field(default_factory=dict)
    match_band: dict[str, Any] = Field(default_factory=dict)
    embedding_band: dict[str, Any] = Field(default_factory=dict)
    premium_target_role: dict[str, Any] | None = None
    premium_rewrite: dict[str, Any] | None = None
    unlock_hints: dict[str, ReportPdfUnlockHint] = Field(default_factory=dict)
    fit_guide_title: str = "How to read these scores"
    fit_guide_body: str = ""
    fit_bands: list[dict[str, Any]] = Field(default_factory=list)
    fit_scores: dict[str, float] = Field(default_factory=dict)
    source_documents: dict[str, Any] = Field(default_factory=dict)
    target_role_snapshot: dict[str, Any] | None = None
