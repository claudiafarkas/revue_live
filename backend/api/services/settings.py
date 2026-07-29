"""Application settings and environment-specific safety guards."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _parse_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _expand_origin_pairs(origins: list[str]) -> list[str]:
    """Include www/non-www variants for each configured HTTPS origin."""
    expanded: set[str] = set(origins)
    for origin in origins:
        if origin.startswith("https://www."):
            expanded.add(f"https://{origin[len('https://www.'):]}")
        elif origin.startswith("https://"):
            expanded.add(f"https://www.{origin[len('https://'):]}")
        elif origin.startswith("http://www."):
            expanded.add(f"http://{origin[len('http://www.'):]}")
        elif origin.startswith("http://"):
            expanded.add(f"http://www.{origin[len('http://'):]}")
    return sorted(expanded)


@dataclass(frozen=True)
class AppSettings:
    """Runtime settings for API behavior across local and production deployments."""

    app_env: str
    cors_allow_origins: list[str]
    cors_allow_origin_regex: str | None
    auth_token_ttl_hours: int
    max_resume_upload_bytes: int
    max_resume_pdf_pages: int
    max_request_body_bytes: int
    orphan_job_batch_ttl_hours: int

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def expose_openapi_docs(self) -> bool:
        """Expose Swagger/ReDoc only during local development."""
        return self.app_env == "local"

    @property
    def require_email_verification(self) -> bool:
        """Require Supabase email confirmation before credit-consuming workflows."""
        override = os.getenv("REQUIRE_EMAIL_VERIFICATION", "").strip().lower()
        if override in {"0", "false", "no"}:
            return False
        if override in {"1", "true", "yes"}:
            return True
        return self.app_env != "local"


def get_settings() -> AppSettings:
    """Load and validate settings from environment variables."""
    app_env = os.getenv("APP_ENV", "local").strip().lower()
    if app_env not in {"local", "staging", "production"}:
        raise RuntimeError("APP_ENV must be one of: local, staging, production")

    configured_origins = _parse_csv(os.getenv("CORS_ALLOW_ORIGINS", ""))

    if app_env == "local":
        local_origins = configured_origins or [
            "http://localhost:3100",
            "http://127.0.0.1:3100",
            "http://localhost:3101",
            "http://127.0.0.1:3101",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
        ]
        cors_allow_origin_regex = os.getenv(
            "CORS_ALLOW_ORIGIN_REGEX",
            r"^https?://(localhost|127\.0\.0\.1|192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3})(:\d+)?$",
        )
        cors_allow_origins = local_origins
    else:
        if not configured_origins:
            raise RuntimeError("CORS_ALLOW_ORIGINS must be set in staging/production")
        cors_allow_origins = _expand_origin_pairs(configured_origins)
        configured_regex = os.getenv("CORS_ALLOW_ORIGIN_REGEX", "").strip()
        cors_allow_origin_regex = configured_regex or None

    auth_token_ttl_hours = int(os.getenv("AUTH_TOKEN_TTL_HOURS", "24"))
    if auth_token_ttl_hours < 1 or auth_token_ttl_hours > 168:
        raise RuntimeError("AUTH_TOKEN_TTL_HOURS must be between 1 and 168")

    max_resume_upload_bytes = int(os.getenv("MAX_RESUME_UPLOAD_BYTES", str(5 * 1024 * 1024)))
    if max_resume_upload_bytes < 1024 or max_resume_upload_bytes > 25 * 1024 * 1024:
        raise RuntimeError("MAX_RESUME_UPLOAD_BYTES must be between 1024 and 26214400")

    max_resume_pdf_pages = int(os.getenv("MAX_RESUME_PDF_PAGES", "20"))
    if max_resume_pdf_pages < 1 or max_resume_pdf_pages > 100:
        raise RuntimeError("MAX_RESUME_PDF_PAGES must be between 1 and 100")

    max_request_body_bytes = int(os.getenv("MAX_REQUEST_BODY_BYTES", str(6 * 1024 * 1024)))
    if max_request_body_bytes < 1024 or max_request_body_bytes > 25 * 1024 * 1024:
        raise RuntimeError("MAX_REQUEST_BODY_BYTES must be between 1024 and 26214400")

    orphan_job_batch_ttl_hours = int(os.getenv("ORPHAN_JOB_BATCH_TTL_HOURS", "48"))
    if orphan_job_batch_ttl_hours < 1 or orphan_job_batch_ttl_hours > 720:
        raise RuntimeError("ORPHAN_JOB_BATCH_TTL_HOURS must be between 1 and 720")

    return AppSettings(
        app_env=app_env,
        cors_allow_origins=cors_allow_origins,
        cors_allow_origin_regex=cors_allow_origin_regex,
        auth_token_ttl_hours=auth_token_ttl_hours,
        max_resume_upload_bytes=max_resume_upload_bytes,
        max_resume_pdf_pages=max_resume_pdf_pages,
        max_request_body_bytes=max_request_body_bytes,
        orphan_job_batch_ttl_hours=orphan_job_batch_ttl_hours,
    )