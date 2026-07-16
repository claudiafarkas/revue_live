"""Tests for job posting submission schema validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from api.schemas.job_postings import JobPostingsSubmissionRequest

SAMPLE_POSTING = (
    "Senior Data Analyst role requiring SQL, Python, and dashboard experience. "
    "You will partner with product teams to deliver insights and reporting."
)


def _postings(count: int) -> list[str]:
    return [f"{SAMPLE_POSTING} Posting {index + 1}." for index in range(count)]


def test_job_postings_schema_rejects_trial_overflow() -> None:
    with pytest.raises(ValidationError):
        JobPostingsSubmissionRequest(workflow_tier="trial", postings=_postings(4))


def test_job_postings_schema_rejects_below_minimum() -> None:
    with pytest.raises(ValidationError):
        JobPostingsSubmissionRequest(workflow_tier="basic", postings=_postings(2))


def test_job_postings_schema_accepts_tier_limits() -> None:
    request = JobPostingsSubmissionRequest(workflow_tier="basic", postings=_postings(3))
    assert len(request.postings) == 3

    mid_request = JobPostingsSubmissionRequest(workflow_tier="mid", postings=_postings(5))
    assert len(mid_request.postings) == 5


def test_target_posting_index_only_allowed_for_premium() -> None:
    with pytest.raises(ValidationError):
        JobPostingsSubmissionRequest(
            workflow_tier="mid",
            postings=_postings(3),
            target_posting_index=1,
        )


def test_target_posting_index_must_be_within_posting_range() -> None:
    with pytest.raises(ValidationError):
        JobPostingsSubmissionRequest(
            workflow_tier="premium",
            postings=_postings(3),
            target_posting_index=3,
        )


def test_target_posting_index_accepts_valid_premium_selection() -> None:
    request = JobPostingsSubmissionRequest(
        workflow_tier="premium",
        postings=_postings(4),
        target_posting_index=2,
    )
    assert request.target_posting_index == 2
