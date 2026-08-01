"""Schemas for account management."""

from pydantic import BaseModel


class AccountDeleteResponse(BaseModel):
    """Confirmation payload after account deletion."""

    user_uid: str
    detail: str = "Account deleted successfully."
