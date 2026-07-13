"""Schemas for public shared report views."""

from typing import Any

from pydantic import BaseModel


class SharedReportOverview(BaseModel):
    """Overview-only report payload safe for anonymous share links."""

    summary: dict[str, Any] = {}
    highlights: dict[str, Any] = {}
    narrative: dict[str, Any] = {}
    recommendations: list[str] = []


class SharedReportResponse(BaseModel):
    """Public read-only report overview for a share token."""

    job_id: str
    status: str
    stage: str
    overview: SharedReportOverview
