"""Tests for Supabase service key header helpers."""

from __future__ import annotations

from api.services.supabase_keys import supabase_service_headers


def test_legacy_service_role_uses_bearer_and_apikey() -> None:
    key = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.test"
    headers = supabase_service_headers(key)

    assert headers["apikey"] == key
    assert headers["Authorization"] == f"Bearer {key}"


def test_secret_key_uses_apikey_only() -> None:
    key = "sb_secret_example"
    headers = supabase_service_headers(key)

    assert headers["apikey"] == key
    assert "Authorization" not in headers
