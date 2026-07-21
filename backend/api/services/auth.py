"""Local JWT authentication helpers for securing API routes."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from api.services.jwt_auth import assert_supabase_email_verified, verify_token
from api.services.settings import get_settings
from api.services.user_profiles import upsert_user_profile

logger = logging.getLogger(__name__)

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedUser:
    """Lightweight authenticated user payload from local JWT token claims."""

    uid: str
    email: str | None


def get_current_user(
    credentials_header: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AuthenticatedUser:
    """Validate JWT token from Authorization header and return user claims."""
    if credentials_header is None or credentials_header.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header.",
        )

    try:
        claims = verify_token(credentials_header.credentials)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Token verification failed")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        ) from exc

    uid = claims.get("sub")
    if not isinstance(uid, str) or not uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token does not include a valid user id.",
        )

    normalized_email = _extract_email_from_claims(claims)
    upsert_user_profile(uid, normalized_email)
    return AuthenticatedUser(uid=uid, email=normalized_email)


def require_verified_user(
    current_user: AuthenticatedUser = Depends(get_current_user),
    credentials_header: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AuthenticatedUser:
    """Require a confirmed Supabase email before credit-consuming workflow actions."""
    settings = get_settings()
    if not settings.require_email_verification:
        return current_user

    if not os.getenv("SUPABASE_URL", "").strip():
        if settings.app_env != "local":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication service is not configured.",
            )
        return current_user

    if credentials_header is None or credentials_header.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header.",
        )

    assert_supabase_email_verified(credentials_header.credentials)
    return current_user


def _extract_email_from_claims(claims: dict[str, object]) -> str | None:
    """Return a normalized email from JWT or Supabase user lookup claims."""
    email = claims.get("email")
    if isinstance(email, str) and email.strip():
        return email.strip().lower()

    user_metadata = claims.get("user_metadata")
    if isinstance(user_metadata, dict):
        meta_email = user_metadata.get("email")
        if isinstance(meta_email, str) and meta_email.strip():
            return meta_email.strip().lower()

    return None