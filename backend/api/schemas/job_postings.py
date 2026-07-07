"""Schemas for job posting submission endpoints."""

from pydantic import BaseModel, Field, StringConstraints
from typing import Annotated


PostingText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=20, max_length=20000),
]


class JobPostingsSubmissionRequest(BaseModel):
    """Validate the initial set of job postings submitted by the frontend."""

    postings: list[PostingText] = Field(
        ...,
        min_length=3,
        max_length=20,
        description="At least three job posting URLs or pasted descriptions.",
    )


class JobPostingsSubmissionResponse(BaseModel):
    """Describe the accepted job posting batch."""

    job_id: str
    posting_count: int
    status: str
    detail: str