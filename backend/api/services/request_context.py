"""Request-scoped context helpers for correlation IDs."""

from __future__ import annotations

from contextvars import ContextVar


request_id_ctx: ContextVar[str] = ContextVar("request_id", default="")


def set_request_id(request_id: str) -> None:
    """Store request_id in context var for the current request."""
    request_id_ctx.set(request_id)


def get_request_id() -> str:
    """Read request_id from context var."""
    return request_id_ctx.get()
