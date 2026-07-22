"""Rate limiting helpers for abuse-prone API routes."""

from __future__ import annotations

import os

from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address


def _rate_limit_key(request: Request) -> str:
    """Prefer authenticated bearer tokens, then proxy IP, then direct client IP."""
    authorization = request.headers.get("Authorization", "")
    if authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        if token:
            return f"auth:{token[:32]}"

    forwarded_for = request.headers.get("X-Forwarded-For", "").strip()
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()

    return get_remote_address(request)


def job_rate_limit_key(request: Request) -> str:
    """Scope rate limits to a single report job id."""
    job_id = request.path_params.get("job_id", "unknown")
    return f"job:{job_id}"


def rate_limits_enabled() -> bool:
    """Allow disabling throttling in local tests via RATE_LIMIT_ENABLED=false."""
    return os.getenv("RATE_LIMIT_ENABLED", "true").strip().lower() not in {"0", "false", "no"}


limiter = Limiter(key_func=_rate_limit_key, default_limits=["100/minute"])
