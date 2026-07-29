import type { ReportTier } from './credits';

export type ReportTabId = 'overview' | 'target-role' | 'rewrite' | 'interview';

export type TabAccessLevel = 'none' | 'teaser' | 'snapshot' | 'one_tip' | 'full';

export type ReportAccessResponse = {
  job_id: string;
  report_tier: ReportTier;
  status: string;
  expires_at: string | null;
  expired: boolean;
  overview: string;
  pdf_download: boolean;
  share_link: boolean;
  target_role_tab: TabAccessLevel;
  rewrite_tab: TabAccessLevel;
  interview_tab: TabAccessLevel;
  version_compare: string;
  storage_days: number | null;
  posting_max: number;
};

export type ReportUpgradeResponse = {
  job_id: string;
  previous_tier: ReportTier;
  report_tier: ReportTier;
  credits_spent: number;
  credit_balance: number;
  access: ReportAccessResponse;
  detail?: string;
};

export type ReportShareResponse = {
  job_id: string;
  share_token: string;
  share_path: string;
  detail?: string;
};

export type ReportTargetPostingResponse = {
  job_id: string;
  target_posting_index: number;
  detail?: string;
};
