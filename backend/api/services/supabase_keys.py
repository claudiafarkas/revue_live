"""Helpers for Supabase server-side API keys (legacy JWT and new sb_secret format)."""


def supabase_service_headers(api_key: str) -> dict[str, str]:
    """Build headers for Supabase admin/service calls.

    Legacy service_role keys (eyJ...) must be sent as Bearer + apikey.
    New secret keys (sb_secret_...) must only be sent on apikey, not Bearer.
    """
    headers = {
        "apikey": api_key,
        "Accept": "application/json",
    }

    if api_key.startswith("eyJ"):
        headers["Authorization"] = f"Bearer {api_key}"

    return headers
