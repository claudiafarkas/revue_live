"""JWT token generation and verification for local authentication."""

from __future__ import annotations

import logging
import os
from json import loads
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Any
from urllib import error, request

import jwt
from fastapi import HTTPException, status

from api.services.settings import get_settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _get_supabase_jwk_client() -> jwt.PyJWKClient:
    """Build a cached JWKS client for Supabase token verification."""
    supabase_url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    if not supabase_url:
        raise RuntimeError("SUPABASE_URL is not configured")
    return jwt.PyJWKClient(f"{supabase_url}/auth/v1/.well-known/jwks.json")


def _verify_supabase_token(token: str) -> dict[str, Any]:
    """Verify a Supabase access token using the project's JWKS endpoint."""
    supabase_url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    issuer = f"{supabase_url}/auth/v1"
    audience = os.getenv("SUPABASE_JWT_AUDIENCE", "authenticated").strip()

    signing_key = _get_supabase_jwk_client().get_signing_key_from_jwt(token)
    payload = jwt.decode(
        token,
        signing_key.key,
        algorithms=["RS256"],
        audience=audience,
        issuer=issuer,
        options={"require": ["exp", "sub"]},
    )
    return payload


def _lookup_supabase_user(token: str) -> dict[str, Any]:
    """Validate a Supabase access token by asking Supabase for the current user."""
    supabase_url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    service_role_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()

    if not supabase_url:
        raise RuntimeError("SUPABASE_URL is not configured")

    endpoint = f"{supabase_url}/auth/v1/user"
    headers = {
        "Authorization": f"Bearer {token}",
        "apikey": service_role_key or os.getenv("SUPABASE_ANON_KEY", "").strip(),
        "Accept": "application/json",
    }

    req = request.Request(endpoint, headers=headers, method="GET")
    try:
        with request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode("utf-8")
            payload = loads(body) if body else {}
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        logger.warning("Supabase user lookup failed: status=%s body=%s", exc.code, body)
        raise jwt.InvalidTokenError("Supabase user lookup failed") from exc
    except (error.URLError, TimeoutError) as exc:
        logger.warning("Supabase user lookup unreachable: reason=%s", str(exc))
        raise jwt.InvalidTokenError("Supabase user lookup unreachable") from exc

    if not isinstance(payload, dict) or not payload.get("id"):
        raise jwt.InvalidTokenError("Supabase user lookup returned no user")

    return payload


def _normalize_user_claims(payload: dict[str, Any]) -> dict[str, Any]:
    """Return claims with a stable user identifier under the sub claim."""
    if not isinstance(payload, dict):
        return payload

    if isinstance(payload.get("sub"), str) and payload["sub"]:
        return payload

    for key in ("id", "user_id"):
        candidate = payload.get(key)
        if isinstance(candidate, str) and candidate:
            normalized = dict(payload)
            normalized["sub"] = candidate
            return normalized

    return payload


def _get_jwt_secret() -> str:
    """Get JWT secret key with production safety checks."""
    settings = get_settings()
    secret = os.getenv("JWT_SECRET", "").strip()

    if settings.is_production and (not secret or len(secret) < 32):
        raise RuntimeError("JWT_SECRET must be set to at least 32 characters in production")

    if not secret:
        secret = "local-dev-secret-change-in-production"
        logger.warning("Using fallback JWT secret for local development only")

    return secret


def _get_jwt_algorithm() -> str:
    """Get JWT algorithm from environment or use default."""
    return os.getenv("JWT_ALGORITHM", "HS256").strip()


def generate_token(user_id: str, email: str | None = None, expires_in_hours: int | None = None) -> str:
    """
    Generate a JWT token for a user.
    
    Args:
        user_id: Unique user identifier (UUID or similar)
        email: Optional user email
        expires_in_hours: Token expiration time in hours (default 24)
    
    Returns:
        Encoded JWT token string
    """
    settings = get_settings()
    ttl_hours = expires_in_hours if expires_in_hours is not None else settings.auth_token_ttl_hours

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=ttl_hours)
    
    payload: dict[str, Any] = {
        "sub": user_id,
        "iat": now,
        "exp": expires_at,
    }
    
    if email:
        payload["email"] = email
    
    token = jwt.encode(
        payload,
        _get_jwt_secret(),
        algorithm=_get_jwt_algorithm(),
    )
    
    logger.info("Generated JWT token for user_id=%s expires_at=%s", user_id, expires_at)
    return token


def verify_token(token: str) -> dict[str, Any]:
    """
    Verify and decode a JWT token.
    
    Args:
        token: JWT token string
    
    Returns:
        Decoded token claims
    
    Raises:
        HTTPException: If token is invalid, expired, or malformed
    """
    try:
        header = jwt.get_unverified_header(token)
        algorithm = header.get("alg") if isinstance(header, dict) else None

        if os.getenv("SUPABASE_URL", "").strip():
            try:
                if algorithm == "RS256":
                    payload = _verify_supabase_token(token)
                else:
                    payload = _lookup_supabase_user(token)
            except jwt.InvalidTokenError:
                payload = _lookup_supabase_user(token)
        else:
            payload = jwt.decode(
                token,
                _get_jwt_secret(),
                algorithms=[_get_jwt_algorithm()],
            )
        return _normalize_user_claims(payload)
    except jwt.ExpiredSignatureError as exc:
        logger.warning("Token verification failed: token expired")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired.",
        ) from exc
    except jwt.InvalidTokenError as exc:
        logger.warning("Token verification failed: invalid token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or malformed token.",
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected error during token verification")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        ) from exc
