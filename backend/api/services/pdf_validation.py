"""Resume PDF upload validation helpers."""

from __future__ import annotations

from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PdfReadError

PDF_MAGIC = b"%PDF"


class PdfValidationError(ValueError):
    """Raised when uploaded PDF bytes fail safety checks."""


def validate_pdf_upload(file_data: bytes, *, max_pages: int) -> None:
    """Ensure uploaded bytes look like a PDF and stay within page limits."""
    if len(file_data) < len(PDF_MAGIC) or not file_data.startswith(PDF_MAGIC):
        raise PdfValidationError("Resume must be a valid PDF file.")

    if max_pages < 1:
        raise PdfValidationError("PDF page limit is misconfigured.")

    try:
        reader = PdfReader(BytesIO(file_data), strict=False)
        page_count = len(reader.pages)
    except PdfReadError as exc:
        raise PdfValidationError("Resume PDF could not be parsed.") from exc
    except Exception as exc:
        raise PdfValidationError("Resume PDF could not be parsed.") from exc

    if page_count < 1:
        raise PdfValidationError("Resume PDF must contain at least one page.")

    if page_count > max_pages:
        raise PdfValidationError(
            f"Resume PDF exceeds the maximum of {max_pages} pages (received {page_count})."
        )
