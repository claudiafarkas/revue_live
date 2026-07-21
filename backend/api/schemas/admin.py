"""Pydantic schemas for admin API responses."""

from pydantic import BaseModel, Field


class AdminDashboardResponse(BaseModel):
    total_users: int
    reports_today: int
    reports_this_week: int
    credits_purchased: int
    credit_revenue_note: str
    trial_users: int
    paid_report_users: int
    trial_to_paid_users: int
    trial_to_paid_conversion_rate: float | None = None


class AdminUserSearchResult(BaseModel):
    user_uid: str
    email: str | None = None
    free_reports_remaining: int = 0
    credit_balance: int = 0
    updated_at: str | None = None


class AdminUserSearchResponse(BaseModel):
    items: list[AdminUserSearchResult]


class AdminGrantCreditsRequest(BaseModel):
    amount: int = Field(..., ge=1, le=1000)
    description: str | None = Field(default=None, max_length=500)


class AdminGrantCreditsResponse(BaseModel):
    user_uid: str
    amount_granted: int
    credit_balance: int
    detail: str = "Credits granted successfully."


class AdminReportItem(BaseModel):
    job_id: str
    user_uid: str | None = None
    email: str | None = None
    report_tier: str | None = None
    status: str | None = None
    stage: str | None = None
    llm_enhanced: bool | None = None
    llm_status: str | None = None
    llm_model: str | None = None
    match_score: float | None = None
    expires_at: str | None = None
    generated_at: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class AdminReportsResponse(BaseModel):
    items: list[AdminReportItem]


class AdminCreditTransactionItem(BaseModel):
    id: int
    user_uid: str
    email: str | None = None
    amount: int
    transaction_type: str
    bundle_id: str | None = None
    report_job_id: str | None = None
    description: str | None = None
    created_at: str


class AdminCreditTransactionsResponse(BaseModel):
    items: list[AdminCreditTransactionItem]


class AdminPipelineFailureItem(BaseModel):
    job_id: str
    user_uid: str | None = None
    email: str | None = None
    report_tier: str | None = None
    status: str | None = None
    stage: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class AdminPipelineStatsResponse(BaseModel):
    failures: list[AdminPipelineFailureItem]
    avg_processing_seconds: float | None = None
    completed_report_count: int = 0


class AdminAuditLogItem(BaseModel):
    id: int
    admin_uid: str
    admin_email: str | None = None
    action: str
    target_user_uid: str | None = None
    details: dict | None = None
    created_at: str


class AdminAuditLogResponse(BaseModel):
    items: list[AdminAuditLogItem]
