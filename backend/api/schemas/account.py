"""Schemas for account management."""

from pydantic import BaseModel, EmailStr, Field


class AccountDeleteResponse(BaseModel):
    """Confirmation payload after account deletion."""

    user_uid: str
    detail: str = "Account deleted successfully."


class AbandonSignupRequest(BaseModel):
    """Clear an unfinished signup for an email that was never verified."""

    email: EmailStr


class AbandonSignupResponse(BaseModel):
    """Result of clearing an unverified signup."""

    email: str
    cleared: bool
    detail: str = "We removed the unfinished signup for this email. You can create a fresh account now."


class SignupStatusResponse(BaseModel):
    """Whether an email has a pending signup waiting for confirmation."""

    email: str
    status: str
