export type FitBand = {
  label: 'Limited' | 'Emerging' | 'Moderate' | 'Strong';
  minMatchScore: number;
  minEmbeddingSimilarity: number;
  guidance: string;
};

export const FIT_BANDS: FitBand[] = [
  {
    label: 'Limited',
    minMatchScore: 0,
    minEmbeddingSimilarity: 0,
    guidance: 'Start with the top requirement gaps and add direct, evidence-backed bullets for each one.',
  },
  {
    label: 'Emerging',
    minMatchScore: 0.25,
    minEmbeddingSimilarity: 0.5,
    guidance: 'You have partial overlap. Prioritize requirement language and add measurable outcomes for each missing signal.',
  },
  {
    label: 'Moderate',
    minMatchScore: 0.4,
    minEmbeddingSimilarity: 0.62,
    guidance: 'Good baseline alignment. Tighten phrasing to mirror requirements and deepen proof for your key tools.',
  },
  {
    label: 'Strong',
    minMatchScore: 0.58,
    minEmbeddingSimilarity: 0.74,
    guidance: 'Strong fit. Focus on role-specific tailoring and quantifiable impact to maximize competitiveness.',
  },
];

/** Simple average of keyword match and semantic alignment (0–1 each). */
export function averageFitScore(matchScore: number, embeddingSimilarity: number): number {
  return (matchScore + embeddingSimilarity) / 2;
}

export function formatAverageFitScore(matchScore: number, embeddingSimilarity: number): string {
  const avg = averageFitScore(matchScore, embeddingSimilarity);
  if (Number.isNaN(avg)) {
    return 'n/a';
  }
  return `${Math.round(avg * 100)}%`;
}

export const FIT_METRIC_SUBTITLES = {
  matchScore:
    'Share of recurring keywords from your job postings that appear in your resume—explicit requirement language, not a full job match.',
  alignmentSimilarity:
    'How closely your overall experience wording matches the roles (tools, scope, domain)—beyond keyword stuffing.',
  fitLevelCombined:
    'Band label when both metrics meet the thresholds below—not a separate third score.',
} as const;

export const FIT_SCORE_GUIDE_TITLE = 'How to read these scores';

export const FIT_SCORE_GUIDE_BODY =
  'Match Score tracks keyword overlap with your postings; Alignment Similarity tracks broader experience fit. Together they form your Fit Level. A combined score around 55–75% is often a solid, credible target for a typical application. Above ~85% combined usually means heavy tailoring to one posting’s exact wording—it can help that single role but may not travel well across similar jobs.';
