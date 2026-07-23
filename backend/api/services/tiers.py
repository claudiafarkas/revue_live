"""Tier definitions, posting limits, bundles, and feature access maps."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ReportTier = Literal["trial", "basic", "mid", "premium"]

TIER_ORDER: tuple[ReportTier, ...] = ("trial", "basic", "mid", "premium")

TIER_CREDIT_COST: dict[ReportTier, int] = {
    "trial": 0,
    "basic": 1,
    "mid": 2,
    "premium": 3,
}

POSTING_MIN = 3

POSTING_MAX_BY_TIER: dict[ReportTier, int] = {
    "trial": 3,
    "basic": 3,
    "mid": 5,
    "premium": 10,
}

TRIAL_REPORTS_INCLUDED = 1

STORAGE_DAYS_BY_TIER: dict[ReportTier, int | None] = {
    "trial": None,
    "basic": 30,
    "mid": 30,
    "premium": None,
}


@dataclass(frozen=True)
class PostingLimits:
    """Allowed posting count range for a workflow tier."""

    min_count: int
    max_count: int
    tier: ReportTier


@dataclass(frozen=True)
class CreditBundle:
    """Purchasable credit pack definition."""

    bundle_id: str
    name: str
    credits: int
    bonus_credits: int
    price_cents: int
    description: str

    @property
    def total_credits(self) -> int:
        return self.credits + self.bonus_credits


CREDIT_BUNDLES: tuple[CreditBundle, ...] = (
    CreditBundle(
        bundle_id="job_search",
        name="Job Search Bundle",
        credits=9,
        bonus_credits=0,
        price_cents=2599,
        description="Three Premium reports (9 credits) for an active search (~13% off solo rate).",
    ),
    CreditBundle(
        bundle_id="full_search",
        name="Full Search Bundle",
        credits=15,
        bonus_credits=0,
        price_cents=3799,
        description="Five Premium reports (15 credits) for a full search cycle (~24% off solo rate).",
    ),
)

BUNDLE_BY_ID: dict[str, CreditBundle] = {bundle.bundle_id: bundle for bundle in CREDIT_BUNDLES}


@dataclass(frozen=True)
class CreditSingle:
    """One-time credit purchase mapped to a report tier."""

    product_id: str
    name: str
    credits: int
    price_cents: int
    description: str


CREDIT_SINGLES: tuple[CreditSingle, ...] = (
    CreditSingle(
        product_id="basic",
        name="Basic Report",
        credits=TIER_CREDIT_COST["basic"],
        price_cents=199,
        description="One Basic-tier credit.",
    ),
    CreditSingle(
        product_id="mid",
        name="Mid Report",
        credits=TIER_CREDIT_COST["mid"],
        price_cents=399,
        description="Two credits — enough for one Mid report.",
    ),
    CreditSingle(
        product_id="premium",
        name="Premium Report",
        credits=TIER_CREDIT_COST["premium"],
        price_cents=699,
        description="Three credits — enough for one Premium report.",
    ),
)

SINGLE_BY_ID: dict[str, CreditSingle] = {single.product_id: single for single in CREDIT_SINGLES}


@dataclass(frozen=True)
class PurchasableProduct:
    """Unified checkout product for singles and bundles."""

    product_id: str
    name: str
    credits: int
    price_cents: int
    description: str
    kind: Literal["single", "bundle"]


def get_purchasable_product(product_id: str) -> PurchasableProduct | None:
    """Return a checkout product by id when configured in the catalog."""
    single = SINGLE_BY_ID.get(product_id)
    if single is not None:
        return PurchasableProduct(
            product_id=single.product_id,
            name=single.name,
            credits=single.credits,
            price_cents=single.price_cents,
            description=single.description,
            kind="single",
        )

    bundle = BUNDLE_BY_ID.get(product_id)
    if bundle is not None:
        return PurchasableProduct(
            product_id=bundle.bundle_id,
            name=bundle.name,
            credits=bundle.total_credits,
            price_cents=bundle.price_cents,
            description=bundle.description,
            kind="bundle",
        )

    return None


def list_purchasable_products() -> list[PurchasableProduct]:
    """Return all configured singles and bundles for checkout."""
    products: list[PurchasableProduct] = []
    for single in CREDIT_SINGLES:
        products.append(
            PurchasableProduct(
                product_id=single.product_id,
                name=single.name,
                credits=single.credits,
                price_cents=single.price_cents,
                description=single.description,
                kind="single",
            )
        )
    for bundle in CREDIT_BUNDLES:
        products.append(
            PurchasableProduct(
                product_id=bundle.bundle_id,
                name=bundle.name,
                credits=bundle.total_credits,
                price_cents=bundle.price_cents,
                description=bundle.description,
                kind="bundle",
            )
        )
    return products


def normalize_report_tier(value: str | None) -> ReportTier:
    """Return a validated report tier or raise ValueError."""
    if value not in TIER_ORDER:
        raise ValueError(f"Invalid report tier '{value}'. Expected one of: {', '.join(TIER_ORDER)}.")
    return value  # type: ignore[return-value]


def get_posting_limits(tier: ReportTier) -> PostingLimits:
    """Return posting count limits for a workflow tier."""
    return PostingLimits(min_count=POSTING_MIN, max_count=POSTING_MAX_BY_TIER[tier], tier=tier)


def validate_posting_count(tier: ReportTier, posting_count: int) -> None:
    """Raise ValueError when posting count is outside tier limits."""
    limits = get_posting_limits(tier)
    if posting_count < limits.min_count:
        raise ValueError(
            f"{tier} reports require at least {limits.min_count} job postings; received {posting_count}."
        )
    if posting_count > limits.max_count:
        raise ValueError(
            f"{tier} reports allow at most {limits.max_count} job postings; received {posting_count}."
        )


def tier_rank(tier: ReportTier) -> int:
    """Return numeric rank for tier comparisons."""
    return TIER_ORDER.index(tier)


def build_access_map(report_tier: ReportTier) -> dict[str, str | bool | int | None]:
    """Return feature unlock map used by the frontend to gate report views.

    Sequential upgrade funnel: each tier teases only the tier directly above it.
    Trial/Basic preview Mid features; Mid previews Premium features only.
    """
    rank = tier_rank(report_tier)

    if rank >= tier_rank("premium"):
        target_role_tab = "full"
    elif rank >= tier_rank("mid"):
        target_role_tab = "snapshot"
    elif rank >= tier_rank("trial"):
        target_role_tab = "teaser"
    else:
        target_role_tab = "none"

    if rank >= tier_rank("premium"):
        rewrite_tab = "full"
    elif rank >= tier_rank("mid"):
        rewrite_tab = "one_tip"
    elif rank >= tier_rank("trial"):
        rewrite_tab = "teaser"
    else:
        rewrite_tab = "none"

    if rank >= tier_rank("premium"):
        interview_tab = "full"
    elif rank >= tier_rank("mid"):
        interview_tab = "teaser"
    else:
        interview_tab = "none"

    version_compare = "none"
    if rank >= tier_rank("basic"):
        version_compare = "score_delta"
    if rank >= tier_rank("premium"):
        version_compare = "full"

    storage_days = STORAGE_DAYS_BY_TIER[report_tier]

    return {
        "report_tier": report_tier,
        "overview": "full",
        "pdf_download": rank >= tier_rank("mid"),
        "share_link": True,
        "target_role_tab": target_role_tab,
        "rewrite_tab": rewrite_tab,
        "interview_tab": interview_tab,
        "version_compare": version_compare,
        "storage_days": storage_days,
        "posting_max": POSTING_MAX_BY_TIER[report_tier],
    }


def upgrade_credit_delta(from_tier: ReportTier, to_tier: ReportTier) -> int:
    """Return additional credits required to upgrade an existing report."""
    if tier_rank(to_tier) <= tier_rank(from_tier):
        raise ValueError("Upgrade target tier must be higher than the current report tier.")
    return TIER_CREDIT_COST[to_tier] - TIER_CREDIT_COST[from_tier]
