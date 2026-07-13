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
    postingMax: 5,
    badge: 'Take it with you',
    description: 'Full report, PDF download, and Mid feature previews.',
  },
  {
    tier: 'mid',
    name: 'Mid',
    creditCost: 2,
    postingMax: 8,
    badge: 'Most Popular',
    description: 'Target role snapshot, rewrite tip, and Premium previews.',
  },
  {
    tier: 'premium',
    name: 'Premium',
    creditCost: 3,
    postingMax: 10,
    badge: 'Land the role',
    description: 'Full rewrite workspace, interview prep, and permanent storage.',
  },
];

export const TIER_CREDIT_COST: Record<ReportTier, number> = {
  trial: 0,
  basic: 1,
  mid: 2,
  premium: 3,
};
