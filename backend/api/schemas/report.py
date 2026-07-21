"""Schemas for report polling and status responses."""

from typing import Any

from pydantic import BaseModel, Field


class ReportStatusResponse(BaseModel):
    """Represent the current status of report generation."""

    job_id: str
    status: str
    stage: str
    report_available: bool
    poll_after_seconds: int


class ReportSourceDocuments(BaseModel):
    """Represent source text used to generate the report."""

    resume_text: str | None = None
    postings: list[str] = []
    target_posting_index: int | None = None


class ReportContentResponse(BaseModel):
    """Represent full report content once available."""

    job_id: str
    status: str
    stage: str
    report_json: dict[str, Any]
    source_documents: ReportSourceDocuments | None = None


class FitOverview(BaseModel):
    """Represent compact fit metrics for workflow history rows."""

    match_score: float | None = None
    fit_level: str | None = None
    alignment_similarity: float | None = None


class ReportPreview(BaseModel):
    """Represent a concise report preview for account history popups."""

    overview: str = ""
    strengths_summary: str = ""
    gaps_summary: str = ""
    recommendations: list[str] = []


class WorkflowHistoryItem(BaseModel):
    """Represent one historical workflow row for an authenticated user."""

    job_id: str
    workflow_date: str | None = None
    resume_name: str | None = None
    job_family_name: str | None = None
    report_tier: str = "trial"
    expires_at: str | None = None
    fit_overview: FitOverview
    report_preview: ReportPreview


class WorkflowHistoryResponse(BaseModel):
    """Represent account workflow history table payload."""

    items: list[WorkflowHistoryItem]


class ReportPdfRenderRequest(BaseModel):
    """Client-built report HTML to convert into a formatted PDF."""

    html: str = Field(..., min_length=32, max_length=5_000_000)


class PremiumSectionGenerateResponse(BaseModel):
    """Result of generating one cached premium section."""

    job_id: str
    section: str
    status: str
    generated_at: str | None = None
    source: str | None = None
    content: dict[str, Any] | None = None
    error: str | None = None


class PremiumSectionsGenerateResponse(BaseModel):
    """Result of generating all premium sections for the current tier."""

    job_id: str
    report_tier: str
    sections: dict[str, Any]


class ReportCompareResponse(BaseModel):
    """Tier-gated diff payload for two reports."""

    job_a: str
    job_b: str
    report_tier_a: str
    report_tier_b: str
    compare_access: str
    score_delta: dict[str, Any] | None = None
    keyword_diff: dict[str, Any] | None = None
    gap_diff: dict[str, Any] | None = None
    narrative: dict[str, Any] | None = None