import type { RoleGuidance } from '../components/report/TargetRoleTab';
import type { RewriteEntry } from '../components/report/RewriteTab';
import type { PaidReportTier, ReportTier } from '../types/credits';
import type { ReportAccessResponse } from '../types/report';
import type { ExpandedInterviewPrep } from './interviewPrep';
import { TIER_PRICES } from '../data/pricing';
import { FIT_BANDS, FIT_SCORE_GUIDE_BODY, FIT_SCORE_GUIDE_TITLE } from './fitMetrics';
import { buildAtsResumeResult } from './atsResume';
import { buildPremiumTargetRoleContent } from './premiumTargetRole';
import type { TargetRoleDeepDiveContent, RewriteWorkspaceContent, TargetRoleSnapshotContent } from '../types/premiumSections';
import { nextTierForFeature, upgradeCreditDelta } from './reportUpgrade';

type ReportSection = {
  title: string;
  body?: string;
  items?: string[];
};

type ReportSummary = {
  matchScore: string;
  embeddingSimilarity: string;
  combinedFitScore: string;
  fitLabel: string;
};

type FitBandLabel = { label: string; guidance?: string };

function serializeFitBand(band: FitBandLabel) {
  return {
    label: band.label,
    guidance: band.guidance ?? '',
  };
}

function serializeTargetRoleSnapshot(snapshot: TargetRoleSnapshotContent | null | undefined) {
  if (!snapshot) {
    return null;
  }

  return {
    target_posting_label: snapshot.target_posting_label,
    target_posting_fit_score: snapshot.target_posting_fit_score,
    snapshot_summary: snapshot.snapshot_summary,
    top_strengths: snapshot.top_strengths || [],
    top_gaps: snapshot.top_gaps || [],
    posting_similarities: snapshot.posting_similarities || [],
  };
}

export type ReportPdfPayloadInput = {
  jobId: string;
  status: string;
  stage: string;
  access: ReportAccessResponse;
  reportSummary: ReportSummary;
  coreSections: ReportSection[];
  recommendationSection?: ReportSection;
  roleGuidance: RoleGuidance | null;
  groupedRecommendations: { rewrites: RewriteEntry[]; others: string[] };
  matchedKeywords: string[];
  missingKeywords: string[];
  rewriteRecommendations: RewriteEntry[];
  interviewPrep: ExpandedInterviewPrep;
  resumeText: string;
  legendGuidance: string;
  activeFitBand: FitBandLabel;
  matchBand: FitBandLabel;
  embeddingBand: FitBandLabel;
  deepDiveContent?: TargetRoleDeepDiveContent | null;
  rewriteWorkspaceContent?: RewriteWorkspaceContent | null;
  snapshotContent?: TargetRoleSnapshotContent | null;
  fitScores: { matchScore: number; embeddingSimilarity: number };
  postings: string[];
  targetPostingIndex?: number | null;
};

function unlockHint(currentTier: ReportTier, feature: 'target_role' | 'rewrite' | 'interview') {
  const unlockTier = nextTierForFeature(currentTier, feature);
  return {
    unlock_tier: unlockTier,
    credit_cost: upgradeCreditDelta(currentTier, unlockTier),
    price_label: TIER_PRICES[unlockTier as PaidReportTier],
  };
}

function serializeRoleGuidance(role: RoleGuidance | null) {
  if (!role) {
    return null;
  }

  return {
    primary_role: role.primaryRole,
    current_resume_read: role.currentResumeRead,
    better_fit_roles: role.betterFitRoles,
    pivot_summary: role.pivotSummary,
    pivot_tips: role.pivotTips,
  };
}

function serializePremiumTargetRole(input: ReportPdfPayloadInput): Record<string, unknown> | null {
  if (input.access.target_role_tab !== 'full' || !input.roleGuidance) {
    return null;
  }

  const deepDive = input.deepDiveContent;
  if (deepDive) {
    return {
      positioning_statement: deepDive.positioning_statement,
      pivot_plan: deepDive.pivot_plan,
      tailored_tips: deepDive.tailored_tips?.map((tip) => ({
        area: tip.area,
        tip: tip.tip,
        evidence_prompt: tip.evidence_prompt,
      })),
    };
  }

  const generated = buildPremiumTargetRoleContent({
    roleGuidance: input.roleGuidance,
    missingKeywords: input.missingKeywords,
    fitLabel: input.reportSummary.fitLabel,
  });

  return {
    positioning_statement: generated.positioningStatement,
    pivot_plan: generated.pivotPlan,
    tailored_tips: generated.tailoredTips.map((tip) => ({
      area: tip.area,
      tip: tip.tip,
      evidence_prompt: tip.evidencePrompt,
    })),
  };
}

function serializePremiumRewrite(input: ReportPdfPayloadInput): Record<string, unknown> | null {
  if (input.access.rewrite_tab !== 'full') {
    return null;
  }

  const workspace = input.rewriteWorkspaceContent;
  const atsResult = buildAtsResumeResult({
    resumeText: input.resumeText,
    rewrites: input.rewriteRecommendations,
    matchedKeywords: input.matchedKeywords,
    missingKeywords: input.missingKeywords,
    primaryRole: input.roleGuidance?.primaryRole || null,
    fitLabel: input.reportSummary.fitLabel,
  });

  if (workspace?.recruiter_glance || workspace?.ats_resume_text) {
    return {
      glance: workspace.recruiter_glance || atsResult?.glance || null,
      deep_dive: atsResult?.deepDive || null,
      ats_resume_text: workspace.ats_resume_text,
      formatting_notes: workspace.formatting_notes || [],
      keywords_added: workspace.keywords_added || [],
    };
  }

  if (!atsResult) {
    return null;
  }

  return {
    glance: atsResult.glance,
    deep_dive: atsResult.deepDive,
    ats_resume_text: atsResult.atsResumeText,
    formatting_notes: atsResult.formattingNotes,
    keywords_added: atsResult.keywordsAdded,
  };
}

function serializeInterviewPrep(prep: ExpandedInterviewPrep) {
  return {
    chosen_jd: {
      index: prep.chosenJd.index,
      preview: prep.chosenJd.preview,
      role_title: prep.chosenJd.roleTitle,
      explicitly_chosen: prep.chosenJd.explicitlyChosen,
      posting_label: prep.chosenJd.postingLabel,
    },
    paths: {
      primary_label: prep.paths.primaryLabel,
      primary_questions: prep.paths.primaryQuestions,
      secondary_label: prep.paths.secondaryLabel,
      secondary_questions: prep.paths.secondaryQuestions,
    },
    personalized: {
      strengths: prep.personalized.strengths,
      gap_questions: prep.personalized.gapQuestions,
      jd_specific_questions: prep.personalized.jdSpecificQuestions,
      talking_points: prep.personalized.talkingPoints,
    },
    tool_prep: prep.toolPrep.map((item) => ({
      tool: item.tool,
      status: item.status,
      status_label: item.statusLabel,
      practice_ideas: item.practiceIdeas,
    })),
    questions_to_ask: {
      jd_specific: prep.questionsToAsk.jdSpecific,
      general: prep.questionsToAsk.general,
    },
  };
}

/** Build SSRF-safe structured JSON for server-side PDF rendering. */
export function buildReportPdfPayload(input: ReportPdfPayloadInput): Record<string, unknown> {
  const tier = input.access.report_tier;

  return {
    job_id: input.jobId,
    status: input.status,
    stage: input.stage,
    access: {
      report_tier: input.access.report_tier,
      target_role_tab: input.access.target_role_tab,
      rewrite_tab: input.access.rewrite_tab,
      interview_tab: input.access.interview_tab,
      pdf_download: input.access.pdf_download,
    },
    report_summary: {
      match_score: input.reportSummary.matchScore,
      embedding_similarity: input.reportSummary.embeddingSimilarity,
      combined_fit_score: input.reportSummary.combinedFitScore,
      fit_label: input.reportSummary.fitLabel,
    },
    core_sections: input.coreSections.map((section) => ({
      title: section.title,
      body: section.body ?? null,
      items: section.items ?? [],
    })),
    recommendation_section: input.recommendationSection
      ? {
          title: input.recommendationSection.title,
          body: input.recommendationSection.body ?? null,
          items: input.recommendationSection.items ?? [],
        }
      : null,
    role_guidance: serializeRoleGuidance(input.roleGuidance),
    grouped_recommendations: {
      rewrites: input.groupedRecommendations.rewrites.map((entry) => ({
        before: entry.before,
        after: entry.after,
        why: entry.why,
      })),
      others: input.groupedRecommendations.others,
    },
    matched_keywords: input.matchedKeywords,
    missing_keywords: input.missingKeywords,
    rewrite_recommendations: input.rewriteRecommendations.map((entry) => ({
      before: entry.before,
      after: entry.after,
      why: entry.why,
    })),
    interview_prep: serializeInterviewPrep(input.interviewPrep),
    resume_text: input.resumeText,
    legend_guidance: input.legendGuidance,
    active_fit_band: serializeFitBand(input.activeFitBand),
    match_band: serializeFitBand(input.matchBand),
    embedding_band: serializeFitBand(input.embeddingBand),
    premium_target_role: serializePremiumTargetRole(input),
    premium_rewrite: serializePremiumRewrite(input),
    unlock_hints: {
      target_role: unlockHint(tier, 'target_role'),
      rewrite: unlockHint(tier, 'rewrite'),
      interview: unlockHint(tier, 'interview'),
    },
    fit_guide_title: FIT_SCORE_GUIDE_TITLE,
    fit_guide_body: FIT_SCORE_GUIDE_BODY,
    fit_bands: FIT_BANDS.map((band) => ({
      label: band.label,
      min_match_score: band.minMatchScore,
      min_embedding_similarity: band.minEmbeddingSimilarity,
      guidance: band.guidance,
    })),
    fit_scores: {
      match_score: input.fitScores.matchScore,
      embedding_similarity: input.fitScores.embeddingSimilarity,
    },
    source_documents: {
      resume_text: input.resumeText,
      postings: input.postings,
      target_posting_index: input.targetPostingIndex ?? null,
    },
    target_role_snapshot: serializeTargetRoleSnapshot(input.snapshotContent),
  };
}
