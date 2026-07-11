"""Schemas for job posting submission endpoints."""

from pydantic import BaseModel, Field, StringConstraints, model_validator
from typing import Annotated

from api.services.tiers import ReportTier, validate_posting_count


PostingText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=20, max_length=20000),
]


class JobPostingsSubmissionRequest(BaseModel):
    """Validate job postings for a selected workflow tier."""

    workflow_tier: ReportTier = "trial"
    postings: list[PostingText] = Field(
        ...,
        min_length=1,
        max_length=10,
        description="Job posting descriptions; count limits depend on workflow tier.",
    )

    @model_validator(mode="after")
    def validate_postings_for_tier(self) -> "JobPostingsSubmissionRequest":
        validate_posting_count(self.workflow_tier, len(self.postings))
        return self


class JobPostingsSubmissionResponse(BaseModel):
    """Describe the accepted job posting batch."""

    job_id: str
    posting_count: int
    workflow_tier: ReportTier
    status: str
    detail: str
