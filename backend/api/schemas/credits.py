"""Schemas for credits, workflow start, and feature access."""

from pydantic import BaseModel, Field

from api.services.tiers import ReportTier


class UserCreditsResponse(BaseModel):
    """Current credits balance for the authenticated user."""

    free_reports_remaining: int
    credit_balance: int
    trial_reports_included: int = 1
    trial_reports_used: int
    is_admin: bool = False


class CreditBundleResponse(BaseModel):
    """Purchasable credit bundle metadata."""

    bundle_id: str
    name: str
    credits: int
    bonus_credits: int
    total_credits: int
    price_cents: int
    description: str


class CreditTransactionResponse(BaseModel):
    """One ledger row for account transaction history."""

    id: int
    amount: int
    transaction_type: str
    bundle_id: str | None = None
    report_job_id: str | None = None
    description: str | None = None
    created_at: str


class CreditTransactionsResponse(BaseModel):
    """Paginated-style list of credit transactions for the account page."""

    items: list[CreditTransactionResponse]


class WorkflowStartRequest(BaseModel):
    """Choose a report tier before entering the postings workflow."""

    workflow_tier: ReportTier = "trial"


class WorkflowStartResponse(BaseModel):
    """Validated workflow tier and posting limits."""

    workflow_tier: ReportTier
    credit_cost: int
    posting_min: int
    posting_max: int
    free_reports_remaining: int
    credit_balance: int
    trial_reports_included: int
    detail: str = "Workflow tier validated. Continue to job postings."


class ReportAccessResponse(BaseModel):
    """Feature unlock map for a generated report."""

    job_id: str
    report_tier: ReportTier
    status: str
    expires_at: str | None = None
    expired: bool = False
    overview: str = "full"
    pdf_download: bool = False
    share_link: bool = True
    target_role_tab: str = "teaser"
    rewrite_tab: str = "teaser"
    interview_tab: str = "teaser"
    version_compare: str = "none"
    storage_days: int | None = None
    posting_max: int = Field(..., ge=1)


class ReportUpgradeRequest(BaseModel):
    """Upgrade an existing report to a higher tier."""

    target_tier: ReportTier


class ReportUpgradeResponse(BaseModel):
    """Result of a report tier upgrade."""

    job_id: str
    previous_tier: ReportTier
    report_tier: ReportTier
    credits_spent: int
    credit_balance: int
    access: ReportAccessResponse
    detail: str = "Report upgraded successfully."


class ReportShareResponse(BaseModel):
    """Share token for a generated report."""

    job_id: str
    share_token: str
    share_path: str
    detail: str = "Share link ready."


class ReportTargetPostingRequest(BaseModel):
    """Choose the primary posting for a Premium report after upgrade."""

    target_posting_index: int = Field(..., ge=0)


class ReportTargetPostingResponse(BaseModel):
    """Confirmation of a saved Premium target posting selection."""

    job_id: str
    target_posting_index: int
    detail: str = "Target posting saved."
