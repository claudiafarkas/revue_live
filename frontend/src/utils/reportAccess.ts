import type { ReportTier } from '../types/credits';
import type { ReportAccessResponse, TabAccessLevel } from '../types/report';

const TIER_ORDER: ReportTier[] = ['trial', 'basic', 'mid', 'premium'];

const POSTING_MAX_BY_TIER: Record<ReportTier, number> = {
  trial: 3,
  basic: 3,
  mid: 5,
  premium: 10,
};

const STORAGE_DAYS_BY_TIER: Record<ReportTier, number | null> = {
  trial: null,
  basic: 30,
  mid: 30,
  premium: null,
};

function tierRank(tier: ReportTier): number {
  return TIER_ORDER.indexOf(tier);
}

export function buildReportAccessFields(reportTier: ReportTier): Pick<
  ReportAccessResponse,
  | 'report_tier'
  | 'overview'
  | 'pdf_download'
  | 'share_link'
  | 'target_role_tab'
  | 'rewrite_tab'
  | 'interview_tab'
  | 'version_compare'
  | 'storage_days'
  | 'posting_max'
> {
  const rank = tierRank(reportTier);

  let target_role_tab: TabAccessLevel = 'none';
  if (rank >= tierRank('premium')) target_role_tab = 'full';
  else if (rank >= tierRank('mid')) target_role_tab = 'snapshot';
  else if (rank >= tierRank('trial')) target_role_tab = 'teaser';

  let rewrite_tab: TabAccessLevel = 'none';
  if (rank >= tierRank('premium')) rewrite_tab = 'full';
  else if (rank >= tierRank('mid')) rewrite_tab = 'one_tip';
  else if (rank >= tierRank('trial')) rewrite_tab = 'teaser';

  let interview_tab: TabAccessLevel = 'none';
  if (rank >= tierRank('premium')) interview_tab = 'full';
  else if (rank >= tierRank('mid')) interview_tab = 'teaser';

  let version_compare = 'none';
  if (rank >= tierRank('basic')) version_compare = 'score_delta';
  if (rank >= tierRank('premium')) version_compare = 'full';

  return {
    report_tier: reportTier,
    overview: 'full',
    pdf_download: rank >= tierRank('mid'),
    share_link: true,
    target_role_tab,
    rewrite_tab,
    interview_tab,
    version_compare,
    storage_days: STORAGE_DAYS_BY_TIER[reportTier],
    posting_max: POSTING_MAX_BY_TIER[reportTier],
  };
}

export function applyReportTierPreview(
  access: ReportAccessResponse,
  previewTier: ReportTier | null,
): ReportAccessResponse {
  if (!previewTier) {
    return access;
  }

  return {
    ...access,
    ...buildReportAccessFields(previewTier),
  };
}
