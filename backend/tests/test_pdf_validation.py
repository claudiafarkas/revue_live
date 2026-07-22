"""Tests for resume PDF upload validation."""

from __future__ import annotations

import pytest

from api.services.pdf_validation import PdfValidationError, validate_pdf_upload
from api.services.report_pdf import render_report_pdf


def test_validate_pdf_upload_rejects_non_pdf_bytes() -> None:
    with pytest.raises(PdfValidationError, match="valid PDF"):
        validate_pdf_upload(b"not-a-pdf", max_pages=20)


def test_validate_pdf_upload_accepts_generated_pdf() -> None:
    pdf_bytes = render_report_pdf("<html><body><p>Resume</p></body></html>")
    validate_pdf_upload(pdf_bytes, max_pages=20)


def test_validate_pdf_upload_rejects_too_many_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    from pypdf import PdfWriter

    writer = PdfWriter()
    for _ in range(3):
        writer.add_blank_page(width=72, height=72)

    buffer = __import__("io").BytesIO()
    writer.write(buffer)
    pdf_bytes = buffer.getvalue()

    validate_pdf_upload(pdf_bytes, max_pages=3)

    with pytest.raises(PdfValidationError, match="maximum of 2 pages"):
        validate_pdf_upload(pdf_bytes, max_pages=2)
