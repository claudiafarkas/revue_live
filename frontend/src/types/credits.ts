import { POSTING_MAX_BY_TIER, TIER_PRICES } from '../data/pricing';

export type ReportTier = 'trial' | 'basic' | 'mid' | 'premium';

export type UserCreditsResponse = {
  free_reports_remaining: number;
  credit_balance: number;
  trial_reports_included: number;
  trial_reports_used: number;
  is_admin?: boolean;
};

export type WorkflowStartResponse = {
  workflow_tier: ReportTier;
  credit_cost: number;
  posting_min: number;
  posting_max: number;
  free_reports_remaining: number;
  credit_balance: number;
  trial_reports_included: number;
  detail?: string;
};

export type PaidReportTier = Exclude<ReportTier, 'trial'>;

export type TierOption = {
  tier: PaidReportTier;
  name: string;
  creditCost: number;
  postingMax: number;
  badge: string;
  description: string;
};

export const PAID_TIER_OPTIONS: TierOption[] = [
  {
    tier: 'basic',
    name: 'Basic',
    creditCost: 1,
    postingMax: POSTING_MAX_BY_TIER.basic,
    badge: 'Take it with you',
    description: `Full report and shareable link · ${TIER_PRICES.basic}`,
  },
  {
    tier: 'mid',
    name: 'Mid',
    creditCost: 2,
    postingMax: POSTING_MAX_BY_TIER.mid,
    badge: 'Most Popular',
    description: `PDF download, rewrite tip · ${TIER_PRICES.mid}`,
  },
  {
    tier: 'premium',
    name: 'Premium',
    creditCost: 3,
    postingMax: POSTING_MAX_BY_TIER.premium,
    badge: 'Land the role',
    description: `Full rewrite, interview prep · ${TIER_PRICES.premium}`,
  },
];

export const TIER_CREDIT_COST: Record<ReportTier, number> = {
  trial: 0,
  basic: 1,
  mid: 2,
  premium: 3,
};
