"""Tests for interview prep field classification and JD preview."""

from __future__ import annotations

# Frontend logic is tested in TypeScript; this file documents backend source_documents contract.


def test_report_source_documents_includes_target_posting_index_field() -> None:
    from api.schemas.report import ReportSourceDocuments

    payload = ReportSourceDocuments(
        resume_text="Sample resume",
        postings=["Posting A", "Posting B"],
        target_posting_index=1,
    )
    assert payload.target_posting_index == 1
