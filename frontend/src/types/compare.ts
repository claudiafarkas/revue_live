export type CompareAccess = 'none' | 'score_delta' | 'full';

export type CompareScoreDelta = {
  combined_a_pct: number | null;
  combined_b_pct: number | null;
  combined_delta_pct: number | null;
  match_delta_pct: number | null;
  alignment_delta_pct: number | null;
  fit_label_a: string | null;
  fit_label_b: string | null;
};

export type CompareKeywordDiff = {
  teaser?: boolean;
  keywords_gained_count?: number;
  gaps_resolved_count?: number;
  keywords_gained?: string[];
  keywords_lost?: string[];
  matched_a?: string[];
  matched_b?: string[];
};

export type CompareGapDiff = {
  teaser?: boolean;
  gaps_new_count?: number;
  gaps_resolved_count?: number;
  gaps_resolved?: string[];
  gaps_new?: string[];
  missing_a?: string[];
  missing_b?: string[];
};

export type CompareNarrativeContent = {
  narrative: string;
  summary_points?: string[];
};

export type CompareNarrative = {
  status: 'ready' | 'locked';
  source?: string;
  unlock_tier?: string;
  content?: CompareNarrativeContent;
  teaser?: CompareNarrativeContent;
};

export type ReportCompareResponse = {
  job_a: string;
  job_b: string;
  report_tier_a: string;
  report_tier_b: string;
  compare_access: CompareAccess;
  score_delta: CompareScoreDelta | null;
  keyword_diff: CompareKeywordDiff | null;
  gap_diff: CompareGapDiff | null;
  narrative: CompareNarrative | null;
};
