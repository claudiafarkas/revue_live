import { useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/router';
import { CompareSimilarBanner } from '../components/CompareSimilarBanner';
import { ReportTabBar } from '../components/ReportTabBar';
import { ReportUpgradeButton } from '../components/ReportUpgradeButton';
import { ReportUpsellCards } from '../components/ReportUpsellCards';
import { InterviewPrepTab } from '../components/report/InterviewPrepTab';
import { RewriteTab } from '../components/report/RewriteTab';
import { PremiumTargetPostingPanel } from '../components/report/PremiumTargetPostingPanel';
import { ReportProcessingModal } from '../components/report/ReportProcessingModal';
import { SourceDocumentsSection } from '../components/report/SourceDocumentsSection';
import { TargetRoleTab } from '../components/report/TargetRoleTab';
import { StepShell } from '../components/StepShell';
import { UsageCounter } from '../components/UsageCounter';
import { useCredits } from '../context/CreditsContext';
import { useRevue } from '../context/RevueContext';
import { useAdminReportTierPreview } from '../hooks/useAdminReportTierPreview';
import { useRequireAuth } from '../hooks/useRequireAuth';
import type { PaidReportTier } from '../types/credits';
import type { ReportAccessResponse, ReportShareResponse, ReportTabId, ReportTargetPostingResponse, ReportUpgradeResponse } from '../types/report';
import type { PremiumSections, PremiumSectionsGenerateResponse } from '../types/premiumSections';
import { needsPremiumTargetPostingSelection } from '../utils/reportTargetPosting';
import { setAdminReportActualTier } from '../utils/adminReportPreview';
import { applyReportTierPreview } from '../utils/reportAccess';
import { buildExpandedInterviewPrep } from '../utils/interviewPrep';
import {
  buildInterviewPrepFromPremium,
  buildPremiumTargetRoleView,
  buildRewriteEntriesFromPremium,
  getPremiumSections,
  isPremiumSectionLoading,
  premiumSectionsNeededForAccess,
} from '../utils/premiumSections';
import { authenticatedApiFetch, readJsonResponse } from '../utils/api';
import { escapeHtml, escapeHtmlWithBreaks } from '../utils/escapeHtml';
import { getUpgradePaths, nextTierForFeature, upgradeCreditDelta } from '../utils/reportUpgrade';
import { formatPipelineStatus } from '../utils/status';
import {
  FIT_BANDS,
  FIT_METRIC_SUBTITLES,
  FIT_SCORE_GUIDE_BODY,
  FIT_SCORE_GUIDE_TITLE,
  averageFitScore,
  formatAverageFitScore,
  type FitBand,
} from '../utils/fitMetrics';
import { buildReportPdfPayload } from '../utils/reportPdfPayload';
import { workflowLog } from '../utils/workflowLogger';

const REPORT_STOPWORDS = new Set([
  'a',
  'about',
  'across',
  'an',
  'and',
  'and/or',
  'are',
  'as',
  'at',
  'be',
  'by',
  'can',
  'complex',
  'develop',
  'ensure',
  'experience',
  'familiarity',
  'for',
  'from',
  'in',
  'into',
  'is',
  'it',
  'more',
  'of',
  'on',
  'or',
  'the',
  'their',
  'these',
  'this',
  'to',
  'using',
  'with',
]);

const LOCATION_TERMS = new Set([
  'remote',
  'hybrid',
  'onsite',
  'united states',
  'usa',
  'canada',
  'mexico',
  'india',
  'germany',
  'france',
  'italy',
  'spain',
  'united kingdom',
  'uk',
  'london',
  'new york',
  'san francisco',
  'los angeles',
  'chicago',
  'boston',
  'seattle',
  'austin',
  'toronto',
  'vancouver',
  'montreal',
  'dublin',
  'berlin',
  'paris',
  'madrid',
  'rome',
  'singapore',
  'sydney',
  'melbourne',
]);

const TOOL_KEYWORDS = new Set([
  'airflow',
  'api',
  'apis',
  'aws',
  'azure',
  'bigquery',
  'dbt',
  'dagster',
  'ci/cd',
  'docker',
  'etl',
  'fastapi',
  'gcp',
  'github',
  'gitlab',
  'java',
  'jira',
  'kafka',
  'kubernetes',
  'looker',
  'mysql',
  'nextjs',
  'node',
  'postgres',
  'postgresql',
  'redshift',
  'python',
  'react',
  'redis',
  'snowflake',
  'spark',
  'sql',
  'tableau',
  'terraform',
  'typescript',
  'warehouse',
  'pytorch',
  'scikit-learn',
  'pandas',
  'numpy',
  'matplotlib',
  'gensim',
  'spacy',
  'nlp',
  'classification models',
  'databricks',
  'spark sql',
  'datameer',
  'airflow',
  'postgres',
  'aws',
  'serverless compute',
  'serverless functions',
  'relational databases',
  'jenkins',
  'restful apis',
  'docker',
  'firebase',
  'google cloud',
  'terraform',
  'Tableau', 
  'PowerPoint', 
  'Excel', 
  'Word', 
  'Looker', 
  'Mode Analytics', 
  'QlikView', 
  'Kibana', 
  'Grafana', 
  'Salesforce', 
  'HubSpot', 
  'Marketo', 
  'Google Analytics', 
  'Mixpanel', 
  'Amplitude', 
  'Figma', 
  'Sketch', 
  'Adobe Creative Suite',
  'GitHub', 
  'GitLab', 
  'BitBucket', 
  'SVN', 
  'Jira', 
  'Confluence', 
  'Trello', 
  'Atlassian Suite'

]);

function cleanReportKeyword(keyword: string): string {
  return keyword.trim().toLowerCase().replace(/\s+/g, ' ');
}

function looksLikeNoiseKeyword(keyword: string): boolean {
  if (!keyword) {
    return true;
  }

  if (keyword.length >= 40) {
    return true;
  }

  if (/@/.test(keyword)) {
    return true;
  }

  if (/(https?:\/\/|www\.|linkedin\.com|github\.com|gmail\.com|hotmail\.com|outlook\.com)/i.test(keyword)) {
    return true;
  }

  if (/\.(com|net|org|io|dev|co|ai|edu|gov)(\/|$)/i.test(keyword)) {
    return true;
  }

  if ((keyword.match(/\//g) || []).length >= 2) {
    return true;
  }

  if ((keyword.match(/\./g) || []).length >= 2) {
    return true;
  }

  return false;
}

function filterReportKeywords(keywords: string[]): string[] {
  const seen = new Set<string>();
  const filtered: string[] = [];

  for (const keyword of keywords) {
    const cleaned = cleanReportKeyword(keyword);
    if (!cleaned || cleaned.length <= 2) {
      continue;
    }
    if (looksLikeNoiseKeyword(cleaned)) {
      continue;
    }
    if (REPORT_STOPWORDS.has(cleaned)) {
      continue;
    }
    if (cleaned.replace(/[\s/-]/g, '') === 'andor') {
      continue;
    }
    if (seen.has(cleaned)) {
      continue;
    }
    seen.add(cleaned);
    filtered.push(cleaned);
  }

  return filtered;
}

function looksLikePersonalToken(keyword: string): boolean {
  if (!keyword) {
    return false;
  }
  if (looksLikeNoiseKeyword(keyword)) {
    return true;
  }
  if (/^[a-z]{3,}\d{1,4}$/i.test(keyword)) {
    return true;
  }
  if (keyword.includes('@')) {
    return true;
  }
  return false;
}

function extractIdentityAndLocationTokens(resumeText: string): Set<string> {
  const blocked = new Set<string>();
  if (!resumeText.trim()) {
    return blocked;
  }

  const lines = resumeText
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
    .slice(0, 10);

  const firstLine = lines[0] || '';
  if (firstLine && !/\d/.test(firstLine) && /^[a-zA-Z\s.'-]+$/.test(firstLine)) {
    const words = firstLine.split(/\s+/).filter((word) => word.length >= 2);
    if (words.length >= 1 && words.length <= 4) {
      for (const word of words) {
        const normalized = cleanReportKeyword(word);
        if (normalized.length >= 3 && !TOOL_KEYWORDS.has(normalized) && !REPORT_STOPWORDS.has(normalized)) {
          blocked.add(normalized);
        }
      }
    }
  }

  const contactOrLocationLineRe = /(@|linkedin|github|http|www\.|\bremote\b|\bhybrid\b|\bonsite\b|,\s*[A-Za-z]{2,}|\b(united states|usa|canada|uk)\b)/i;
  for (const line of lines) {
    if (!contactOrLocationLineRe.test(line)) {
      continue;
    }

    const tokens = line.toLowerCase().match(/[a-z][a-z'-]{2,}/g) || [];
    for (const token of tokens) {
      const normalized = cleanReportKeyword(token);
      if (normalized.length < 3) {
        continue;
      }
      if (TOOL_KEYWORDS.has(normalized) || REPORT_STOPWORDS.has(normalized)) {
        continue;
      }
      blocked.add(normalized);
    }
  }

  return blocked;
}

function isIdentityOrLocationKeyword(keyword: string, blockedTokens: Set<string>): boolean {
  const cleaned = cleanReportKeyword(keyword);
  if (!cleaned) {
    return true;
  }

  if (looksLikePersonalToken(cleaned) || LOCATION_TERMS.has(cleaned)) {
    return true;
  }

  if (blockedTokens.has(cleaned)) {
    return true;
  }

  const parts = cleaned.split(/\s+/).filter((part) => part.length >= 3);
  if (!parts.length) {
    return false;
  }

  const blockedPartCount = parts.filter((part) => blockedTokens.has(part) || LOCATION_TERMS.has(part)).length;
  if (parts.length <= 2 && blockedPartCount >= 1) {
    return true;
  }

  return blockedPartCount === parts.length;
}

function isStrengthKeyword(keyword: string): boolean {
  const cleaned = cleanReportKeyword(keyword);
  if (!cleaned || looksLikePersonalToken(cleaned)) {
    return false;
  }
  // Only confirmed technical tools and multi-word skill phrases qualify as
  // strength keywords. Hyphenated role labels like "full-stack" or
  // "full-time" must NOT pass on the hyphen alone.
  return TOOL_KEYWORDS.has(cleaned);
}

function selectSectionTwoSignals(highlights: ReportContent['report_json']['highlights']): string[] {
  const explicitTools = filterReportKeywords(highlights?.tool_keywords || []);
  if (explicitTools.length) {
    return explicitTools.slice(0, 10);
  }

  const commonTools = filterReportKeywords(highlights?.common_tools || []);
  if (commonTools.length) {
    return commonTools.slice(0, 10);
  }

  const postingKeywords = filterReportKeywords(highlights?.posting_keywords || []).filter((keyword) => TOOL_KEYWORDS.has(keyword));
  const matchedKeywords = filterReportKeywords(highlights?.matched_keywords || []).filter((keyword) => TOOL_KEYWORDS.has(keyword));

  const candidates = [...commonTools, ...postingKeywords, ...matchedKeywords];
  const seen = new Set<string>();
  const selected: string[] = [];

  for (const keyword of candidates) {
    if (seen.has(keyword)) {
      continue;
    }
    seen.add(keyword);
    selected.push(keyword);
  }

  return selected.slice(0, 10);
}

type DomainMatch = {
  domain: string;
  confidence: number;
  matched_terms: string[];
};

type Narrative = {
  overview?: string;
  strengths_summary?: string;
  gaps_summary?: string;
  resume_experience_level?: string;
  posting_experience_level?: string;
  role_positioning?: {
    current_resume_read?: string;
    better_fit_roles?: string[];
    pivot_summary?: string;
    pivot_tips?: string[];
  };
};

export type ReportContent = {
  job_id: string;
  status: string;
  stage: string;
  source_documents?: {
    resume_text?: string | null;
    postings?: string[];
    target_posting_index?: number | null;
  };
  report_json: {
    summary?: {
      match_score?: number;
      embedding_similarity?: number;
      fit_label?: string;
      llm_enhanced?: boolean;
      llm_status?: string;
    };
    highlights?: {
      common_tools?: string[];
      tool_keywords?: string[];
      common_achievements?: string[];
      section_three_strengths?: string[];
      matched_keywords?: string[];
      missing_keywords?: string[];
      posting_keywords?: string[];
      resume_keywords?: string[];
      posting_similarities?: number[];
      domain_matches?: DomainMatch[];
    };
    recommendations?: string[];
    narrative?: Narrative;
    premium_sections?: PremiumSections;
  };
};

type RenderSection = {
  title: string;
  body?: string;
  items?: string[];
  tone?: 'default' | 'signal' | 'conclusion';
};

type ReportSummary = {
  matchScore: string;
  embeddingSimilarity: string;
  combinedFitScore: string;
  fitLabel: string;
};

type RoleGuidance = {
  primaryRole: string | null;
  currentResumeRead: string;
  betterFitRoles: string[];
  pivotSummary: string;
  pivotTips: string[];
};

function toPercent(value: number | undefined): string {
  if (typeof value !== 'number' || Number.isNaN(value)) {
    return 'n/a';
  }
  return `${Math.round(value * 100)}%`;
}

function normalizeForMatch(value: string): string {
  return value
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function normalizeRoleLabel(value: string): string {
  return value
    .trim()
    .split(/\s+/)
    .map((word) => (word.length <= 3 ? word.toUpperCase() : word.charAt(0).toUpperCase() + word.slice(1).toLowerCase()))
    .join(' ');
}

function extractPrimaryRole(currentResumeRead: string | undefined, betterFitRoles: string[]): string | null {
  if (typeof currentResumeRead === 'string' && currentResumeRead.trim()) {
    const match = currentResumeRead.match(
      /\b(?:reads(?:\s+most\s+clearly)?\s+as|as)\s+(?:an?|the)\s+([a-z][a-z0-9/\-\s]+?)(?:\s+profile\b|\s+role\b|\s+because\b|[.,;]|$)/i,
    );
    if (match?.[1]) {
      return normalizeRoleLabel(match[1]);
    }
  }

  const fallbackRole = betterFitRoles.find((role) => typeof role === 'string' && role.trim());
  return fallbackRole ? normalizeRoleLabel(fallbackRole) : null;
}

function phraseAppearsInResume(phrase: string, resumeText: string): boolean {
  const normalizedPhrase = normalizeForMatch(phrase);
  const normalizedResume = normalizeForMatch(resumeText);
  if (!normalizedPhrase || !normalizedResume) {
    return false;
  }
  if (normalizedPhrase.length < 8) {
    return false;
  }

  if (normalizedResume.includes(normalizedPhrase)) {
    return true;
  }

  // Fallback for non-contiguous phrasing: require strong token overlap.
  const phraseTokens = normalizedPhrase.split(' ').filter((token) => token.length >= 3);
  if (phraseTokens.length < 3) {
    return false;
  }

  const resumeTokenSet = new Set(normalizedResume.split(' ').filter((token) => token.length >= 3));
  let matchedTokenCount = 0;
  for (const token of phraseTokens) {
    if (resumeTokenSet.has(token)) {
      matchedTokenCount += 1;
    }
  }

  return matchedTokenCount / phraseTokens.length >= 0.7;
}

function signalIsGrounded(signal: string, resumeKeywords: string[], resumeText: string): boolean {
  const normalizedSignal = cleanReportKeyword(signal);
  const resumeKeywordSet = new Set(resumeKeywords.map((keyword) => cleanReportKeyword(keyword)));
  if (resumeKeywordSet.has(normalizedSignal)) {
    return true;
  }
  return phraseAppearsInResume(signal, resumeText);
}

function parseRewriteRecommendation(item: string): { before: string; after: string; why: string } | null {
  const match = item.match(/^Rewrite\s+"([\s\S]+?)"\s*->\s*"([\s\S]+?)"\s*\|\s*Why:\s*([\s\S]+)$/i);
  if (!match) {
    return null;
  }

  const [, before, after, why] = match;
  return {
    before: before.trim(),
    after: after.trim(),
    why: why.trim(),
  };
}

function parseRecommendationWhy(item: string): { main: string; why?: string } {
  const match = item.match(/^([\s\S]+?)\s*\|\s*Why:\s*([\s\S]+)$/i);
  if (!match) {
    return { main: item };
  }

  return {
    main: match[1].trim(),
    why: match[2].trim(),
  };
}

function splitRecommendations(items: string[], resumeText?: string): {
  rewrites: Array<{ key: string; before: string; after: string; why: string }>;
  others: string[];
} {
  const rewrites: Array<{ key: string; before: string; after: string; why: string }> = [];
  const others: string[] = [];

  for (const item of items) {
    const parsed = parseRewriteRecommendation(item);
    if (parsed) {
      if (resumeText && !phraseAppearsInResume(parsed.before, resumeText)) {
        // Ignore rewrite pairs that cite a "current" phrase not found in the uploaded resume text.
        continue;
      }
      rewrites.push({ key: item, ...parsed });
      continue;
    }
    others.push(item);
  }

  return { rewrites, others };
}

function buildFallbackRewrites(resumeText: string, missingKeywords: string[]): Array<{ key: string; before: string; after: string; why: string }> {
  if (!resumeText.trim()) {
    return [];
  }

  const candidates = resumeText
    .split('\n')
    .map((line) => line.trim())
    .filter((line) => line.length >= 32 && line.length <= 220)
    .filter((line) => !/@|http|www\.|linkedin|github\.com/i.test(line))
    .slice(0, 10);

  if (!candidates.length) {
    return [];
  }

  const gaps = missingKeywords.slice(0, 3);
  const rewrites: Array<{ key: string; before: string; after: string; why: string }> = [];

  for (let index = 0; index < candidates.length && rewrites.length < 3; index += 1) {
    const before = candidates[index];
    const gap = gaps[rewrites.length] || 'the target role requirements';
    const normalizedBefore = before.replace(/[.;,:\s]+$/, '');
    const after = `${normalizedBefore}; used ${gap} to deliver measurable business impact and clear ownership outcomes.`;
    rewrites.push({
      key: `fallback-${index}-${gap}`,
      before,
      after,
      why: `Adds role-relevant evidence around ${gap} with clearer impact language.`,
    });
  }

  return rewrites;
}

function formatSourceText(value: string): string {
  return escapeHtmlWithBreaks(value);
}

function buildSourceDocumentsMarkup(content: ReportContent | null, resumePdfObjectUrl?: string): string {
  const sourceDocuments = content?.source_documents;
  const resumeText = sourceDocuments?.resume_text?.trim();
  const postings = (sourceDocuments?.postings || []).map((posting) => posting.trim()).filter(Boolean);

  if (!resumeText && !postings.length && !resumePdfObjectUrl) {
    return '';
  }

  const resumePdfMarkup = resumePdfObjectUrl
    ? `<section style="margin-top:28px;padding-top:20px;border-top:1px solid #e1d6c3;">
        <h2 style="margin:0 0 12px;font-size:13px;text-transform:uppercase;letter-spacing:0.08em;color:#5b6662;">Uploaded Resume PDF</h2>
        <div style="padding:12px;border-radius:14px;border:1px solid #e1d6c3;background:#fbf8f2;">
          <iframe title="Uploaded resume PDF" src="${escapeHtml(resumePdfObjectUrl)}" style="width:100%;height:860px;border:0;border-radius:10px;background:#fff;"></iframe>
        </div>
      </section>`
    : '';

  const resumeMarkup = resumeText
    ? `<section style="margin-top:28px;padding-top:20px;border-top:1px solid #e1d6c3;">
        <h2 style="margin:0 0 12px;font-size:13px;text-transform:uppercase;letter-spacing:0.08em;color:#5b6662;">Uploaded Resume Text</h2>
        <div style="padding:16px;border-radius:14px;border:1px solid #e1d6c3;background:#fbf8f2;font-size:13px;line-height:1.7;color:#2d3834;">${formatSourceText(resumeText)}</div>
      </section>`
    : '';

  const postingsMarkup = postings.length
    ? `<section style="margin-top:28px;padding-top:20px;border-top:1px solid #e1d6c3;">
        <h2 style="margin:0 0 12px;font-size:13px;text-transform:uppercase;letter-spacing:0.08em;color:#5b6662;">Uploaded Job Postings</h2>
        <div style="display:grid;gap:12px;">
          ${postings
            .map(
              (posting, index) => `<article style="padding:16px;border-radius:14px;border:1px solid #e1d6c3;background:#fbf8f2;">
                <p style="margin:0 0 10px;font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:#5b6662;">Posting ${index + 1}</p>
                <div style="font-size:13px;line-height:1.7;color:#2d3834;">${formatSourceText(posting)}</div>
              </article>`,
            )
            .join('')}
        </div>
      </section>`
    : '';

  return `${resumePdfMarkup}${resumeMarkup}${postingsMarkup}`;
}

const ROLE_CLUSTERS = [
  {
    label: 'Data Analyst',
    signals: ['sql', 'tableau', 'excel', 'looker', 'powerpoint', 'kpi', 'dashboard', 'analytics', 'stakeholder'],
  },
  {
    label: 'Data Engineer',
    signals: ['airflow', 'dbt', 'spark', 'kafka', 'docker', 'terraform', 'etl', 'pipeline', 'warehouse', 'snowflake'],
  },
  {
    label: 'Analytics Engineer',
    signals: ['dbt', 'sql', 'warehouse', 'snowflake', 'bigquery', 'looker', 'tableau', 'semantic layer'],
  },
  {
    label: 'Machine Learning Analyst',
    signals: ['python', 'pandas', 'numpy', 'scikit-learn', 'nlp', 'classification models', 'ml'],
  },
  {
    label: 'Full-Stack Software Engineer',
    signals: ['api', 'apis', 'backend', 'node', 'react', 'typescript', 'docker', 'ci/cd', 'github'],
  },
  {
    label: 'AI Infrastructure Engineer',
    signals: ['python', 'docker', 'kubernetes', 'terraform', 'aws', 'gcp', 'ml', 'pipeline', 'fastapi'],
  },
  {
    label: 'MLOps Engineer',
    signals: ['ml', 'python', 'docker', 'kubernetes', 'airflow', 'spark', 'terraform', 'aws', 'monitoring'],
  },
];

function rankRolesFromSignals(highlights: ReportContent['report_json']['highlights']) {
  const resumeSignals = filterReportKeywords([
    ...(highlights?.resume_keywords || []),
    ...(highlights?.matched_keywords || []),
    ...(highlights?.tool_keywords || []),
  ]);

  return ROLE_CLUSTERS.map((cluster) => ({
    label: cluster.label,
    score: cluster.signals.reduce((total, signal) => total + (resumeSignals.includes(signal) ? 1 : 0), 0),
    signals: cluster.signals.filter((signal) => resumeSignals.includes(signal)).slice(0, 4),
  }))
    .filter((cluster) => cluster.score > 0)
    .sort((left, right) => right.score - left.score);
}

function inferRoleGuidance(content: ReportContent | null): RoleGuidance | null {
  if (!content) {
    return null;
  }

  const highlights = content.report_json.highlights || {};
  const narrative = content.report_json.narrative;
  const rolePositioning = narrative?.role_positioning;

  // ── LLM path (primary) ────────────────────────────────────────────────────
  // The LLM reads the full resume and is the authoritative source for all role
  // positioning fields.  We never override its output with heuristic signals.
  if (rolePositioning?.current_resume_read || rolePositioning?.pivot_summary ||
      (rolePositioning?.better_fit_roles?.length ?? 0) > 0 ||
      (rolePositioning?.pivot_tips?.length ?? 0) > 0) {
    const llmRoles = (rolePositioning?.better_fit_roles || []).filter(
      (item) => typeof item === 'string' && item.trim(),
    );
    const llmTips = (rolePositioning?.pivot_tips || []).filter(
      (item) => typeof item === 'string' && (item as string).trim(),
    );
    const primaryRole = extractPrimaryRole(rolePositioning?.current_resume_read, llmRoles);

    return {
      primaryRole,
      currentResumeRead: rolePositioning?.current_resume_read || '',
      betterFitRoles: llmRoles.slice(0, 3),
      pivotSummary: rolePositioning?.pivot_summary || '',
      pivotTips: llmTips as string[],
    };
  }

  // ── Heuristic fallback (only when LLM produced no role_positioning at all) ─
  const rankedRoles = rankRolesFromSignals(highlights);
  const missingSignals = filterReportKeywords(highlights.missing_keywords || []);
  const primaryRole = rankedRoles[0]?.label || null;
  const primarySignals = rankedRoles[0]?.signals || [];
  const betterFitRoles = rankedRoles.slice(0, 3).map((cluster) => cluster.label);
  const gapFocus = missingSignals.slice(0, 3).join(', ');

  return {
    primaryRole: extractPrimaryRole(undefined, primaryRole ? [primaryRole] : []),
    currentResumeRead: primaryRole && primarySignals.length
      ? `Your resume currently reads most clearly as a ${primaryRole} profile because it emphasizes ${primarySignals.join(', ')}.`
      : 'Your resume currently reads closer to an adjacent data role than to the full target role scope in these postings.',
    betterFitRoles,
    pivotSummary: gapFocus
      ? `To move toward the target role family, strengthen evidence around ${gapFocus}.`
      : 'Tighten the narrative around the role family you want, then add stronger evidence for the missing requirements.',
    pivotTips: [
      'Rewrite your summary so it names the role family you want and the business problems you solve.',
      'For each target-role gap, add one bullet with tool, scope, stakeholder context, and a measurable result.',
    ],
  };
}

function buildRecommendationMarkup(
  recommendationSection: RenderSection | undefined,
  roleGuidance: RoleGuidance | null,
  resumeText: string,
  missingKeywords: string[],
): string {
  if (!recommendationSection) {
    return '';
  }

  const roleMarkup = roleGuidance
    ? `<section style="margin-top:18px;padding:16px;border-radius:16px;border:1px solid rgba(122,109,86,0.22);background:rgba(255,255,255,0.58);">
        <p style="margin:0 0 10px;font-size:12px;letter-spacing:0.09em;text-transform:uppercase;color:#6a624d;font-weight:600;">Role Positioning</p>
        ${roleGuidance.primaryRole ? `<p style="margin:0 0 8px;font-size:13px;text-transform:uppercase;letter-spacing:0.08em;color:#5b6662;">Identified role family</p><p style="margin:0;font-size:16px;line-height:1.4;color:#1f2a27;"><strong>${escapeHtml(roleGuidance.primaryRole)}</strong></p>` : ''}
        <p style="margin:0;line-height:1.7;font-size:15px;color:#2a3632;">${escapeHtml(roleGuidance.currentResumeRead)}</p>
        ${roleGuidance.betterFitRoles.length ? `<p style="margin:12px 0 0;font-size:13px;text-transform:uppercase;letter-spacing:0.08em;color:#5b6662;">Top 3 adjacent roles right now</p><p style="margin:8px 0 0;line-height:1.7;font-size:15px;color:#2a3632;">${roleGuidance.betterFitRoles.map((role) => escapeHtml(role)).join(', ')}</p>` : ''}
        <p style="margin:12px 0 0;line-height:1.7;font-size:15px;color:#2a3632;">${escapeHtml(roleGuidance.pivotSummary)}</p>
        ${roleGuidance.pivotTips.length ? `<ul style="margin:12px 0 0;padding-left:18px;display:grid;gap:8px;color:#2f3f39;font-size:14px;line-height:1.58;">${roleGuidance.pivotTips.map((tip) => `<li>${escapeHtml(tip)}</li>`).join('')}</ul>` : ''}
      </section>`
    : '';

  const grouped = splitRecommendations(recommendationSection.items || [], resumeText);
  const rewrites = grouped.rewrites.length ? grouped.rewrites : buildFallbackRewrites(resumeText, missingKeywords);

  const itemsMarkup = recommendationSection.items?.length
    ? `<ul style="margin:14px 0 0;padding-left:0;list-style:none;display:grid;gap:10px;">
        ${rewrites.length ? `<li style="margin:0;padding:12px 14px 12px 18px;border-radius:14px;border:1px solid rgba(29,42,38,0.12);background:rgba(255,255,255,0.7);font-size:15px;line-height:1.58;color:#263330;">
          <p style="margin:0 0 10px;font-size:11px;letter-spacing:0.08em;text-transform:uppercase;color:#5f6f69;font-weight:600;">Rewrite suggestions</p>
          <div style="display:grid;gap:14px;">
            ${rewrites
              .map((parsed) => `<div style="display:grid;gap:0;">
                <p style="margin:0;display:flex;align-items:flex-start;gap:8px;">
                  <span style="flex:0 0 auto;margin-top:2px;padding:2px 7px;border-radius:999px;border:1px solid rgba(122,109,86,0.28);background:rgba(240,235,226,0.75);color:#554c3f;font-size:11px;letter-spacing:0.06em;text-transform:uppercase;">Current</span>
                  <span style="display:inline-block;padding:4px 8px;border-radius:8px;background:rgba(248,244,236,0.9);border:1px solid rgba(29,42,38,0.09);font-style:italic;color:#364742;">${escapeHtml(parsed.before)}</span>
                </p>
                <p style="margin:8px 0 0;display:flex;align-items:flex-start;gap:8px;">
                  <span style="flex:0 0 auto;margin-top:2px;padding:2px 7px;border-radius:999px;border:1px solid rgba(72,112,86,0.34);background:rgba(228,242,232,0.88);color:#2f5a43;font-size:11px;letter-spacing:0.06em;text-transform:uppercase;">Updated</span>
                  <span style="display:inline-block;padding:4px 8px;border-radius:8px;background:rgba(235,244,236,0.88);border:1px solid rgba(76,124,92,0.24);color:#1f4933;">${escapeHtml(parsed.after)}</span>
                </p>
                <p style="margin:10px 0 0;padding-bottom:8px;border-bottom:1px dashed rgba(29,42,38,0.14);font-size:14px;color:#3b4f49;">Why this helps: ${escapeHtml(parsed.why)}</p>
              </div>`)
              .join('')}
          </div>
        </li>` : ''}
        ${grouped.others
          .map((item) => `<li style="position:relative;margin:0;padding:12px 14px 12px 34px;border-radius:14px;border:1px solid rgba(29,42,38,0.12);background:rgba(255,255,255,0.7);font-size:15px;line-height:1.58;color:#263330;">${escapeHtml(item)}</li>`)
          .join('')}
      </ul>`
    : recommendationSection.body
      ? `<p style="margin:14px 0 0;line-height:1.7;font-size:15px;color:#35413d;">${escapeHtml(recommendationSection.body)}</p>`
      : '';

  return `<section style="margin-top:28px;padding:24px;border-radius:24px;border:1px solid rgba(202,167,114,0.45);background:linear-gradient(180deg, rgba(255,244,225,0.9), rgba(255,251,243,0.94));box-shadow:0 18px 40px rgba(202,167,114,0.18);">
    <h2 style="margin:0;font-size:13px;text-transform:uppercase;letter-spacing:0.08em;color:#5b6662;">${escapeHtml(recommendationSection.title)}</h2>
    ${roleMarkup}
    ${itemsMarkup}
  </section>`;
}

function buildSections(content: ReportContent | null): RenderSection[] {
  if (!content) {
    return [];
  }

  const summary = content.report_json.summary || {};
  const highlights = content.report_json.highlights || {};
  const recommendations = content.report_json.recommendations || [];
  const narrative = content.report_json.narrative;
  const commonTools = selectSectionTwoSignals(highlights);
  const llmSectionThreeStrengths = filterReportKeywords(highlights.section_three_strengths || []).slice(0, 8);
  const postingKeywords = filterReportKeywords(highlights.posting_keywords || []).slice(0, 10);
  const resumeKeywords = filterReportKeywords(highlights.resume_keywords || []).slice(0, 10);
  const resumeText = content.source_documents?.resume_text || '';
  const blockedIdentityLocationTokens = extractIdentityAndLocationTokens(resumeText);

  const matched = filterReportKeywords(highlights.matched_keywords || []).slice(0, 12);
  const missing = filterReportKeywords(highlights.missing_keywords || []).slice(0, 12);

  const topPostingSignals = commonTools.length ? commonTools : filterReportKeywords([...postingKeywords, ...matched]).filter((keyword) => TOOL_KEYWORDS.has(keyword)).slice(0, 10);
  const differentiatorCandidates = matched.length ? matched : resumeKeywords;
  const differentiators = differentiatorCandidates.filter((item) => signalIsGrounded(item, resumeKeywords, resumeText)).slice(0, 12);
  const strengthsPool: string[] = [];
  const strengthsSeen = new Set<string>();

  function addStrengthCandidate(value: string) {
    if (!value || strengthsSeen.has(value)) {
      return;
    }
    strengthsSeen.add(value);
    strengthsPool.push(value);
  }

  matched
    .filter(
      (item) =>
        isStrengthKeyword(item) &&
        signalIsGrounded(item, resumeKeywords, resumeText) &&
        !isIdentityOrLocationKeyword(item, blockedIdentityLocationTokens),
    )
    .forEach(addStrengthCandidate);
  differentiators.forEach(addStrengthCandidate);
  if (strengthsPool.length < 4) {
    matched
      .filter(
        (item) =>
          !looksLikePersonalToken(item) &&
          signalIsGrounded(item, resumeKeywords, resumeText) &&
          !isIdentityOrLocationKeyword(item, blockedIdentityLocationTokens),
      )
      .slice(0, 10)
      .forEach(addStrengthCandidate);
  }
  if (strengthsPool.length < 4) {
    // Last-resort heuristic: only add items that are confirmed technical tools,
    // never dump raw resume keywords (which include names/role labels).
    filterReportKeywords([
      ...(highlights.matched_keywords || []),
      ...(highlights.resume_keywords || []),
    ])
      .filter(
        (item) =>
          TOOL_KEYWORDS.has(item) &&
          !isIdentityOrLocationKeyword(item, blockedIdentityLocationTokens),
      )
      .slice(0, 8)
      .forEach(addStrengthCandidate);
  }

  const heuristicStrengths = strengthsPool
    .filter((item) => !looksLikePersonalToken(item) && !isIdentityOrLocationKeyword(item, blockedIdentityLocationTokens))
    .slice(0, 8);

  const strengthsItems = (llmSectionThreeStrengths.length ? llmSectionThreeStrengths : heuristicStrengths)
    .filter((item) => !looksLikePersonalToken(item) && !isIdentityOrLocationKeyword(item, blockedIdentityLocationTokens))
    .slice(0, 8);

  const experienceNote =
    narrative?.resume_experience_level && narrative?.posting_experience_level
      ? ` Your resume signals a ${narrative.resume_experience_level}-level candidate; these postings target ${narrative.posting_experience_level}-level.`
      : '';

  const matchScore = typeof summary.match_score === 'number' ? summary.match_score : 0;
  const embeddingSimilarity = typeof summary.embedding_similarity === 'number' ? summary.embedding_similarity : 0;

  const overviewText =
    narrative?.overview ||
    `Overall fit currently reads as ${summary.fit_label || 'n/a'}, with a match score of ${toPercent(summary.match_score)} and an alignment similarity of ${toPercent(summary.embedding_similarity)}.${differentiators.length ? ` The strongest overlap appears in ${differentiators.slice(0, 6).join(', ')}.` : ''}${experienceNote}`;

  const alignmentSummary = `${overviewText}\n\n${buildSignalInterpretation(matchScore, embeddingSimilarity)}`;

  const defaultStrengthsBody = strengthsItems.length
    ? `Your resume clearly addresses the following requirements from the postings: ${strengthsItems.slice(0, 6).join(', ')}. This section is strongest because these values are selected from overlap between posting requirements and resume-evidenced skills, with name/location/contact terms excluded.`
    : 'No dominant strengths were detected in the current pass.';

  const strengthsBody = narrative?.strengths_summary
    ? `${narrative.strengths_summary}${strengthsItems.length ? ` This section is strongest because these requirements are repeated across the postings and also present in your resume: ${strengthsItems.slice(0, 4).join(', ')}.` : ''}`
    : defaultStrengthsBody;

  const gapsBody =
    narrative?.gaps_summary ||
    (missing.length
      ? 'These signals appear more often in the postings than in your current resume language.'
      : 'No major missing or under-emphasized signals were detected.');

  return [
    {
      title: 'Overall Assessment',
      body: alignmentSummary,
      tone: 'default',
    },
    {
      title: 'Most Common Tools and Requirements',
      items: topPostingSignals,
      body: topPostingSignals.length ? undefined : 'No recurring tools or terms were detected in the postings.',
      tone: 'signal',
    },
    {
      title: 'Where Your Resume Is Strongest',
      items: strengthsItems,
      body: strengthsBody,
      tone: 'signal',
    },
    {
      title: 'What’s Missing or Under-Emphasized',
      items: missing,
      body: gapsBody,
      tone: 'signal',
    },
    {
      title: 'Recommended Next Steps',
      items: recommendations,
      body: recommendations.length ? undefined : 'No recommendations were generated.',
      tone: 'conclusion',
    },
  ];
}

function buildSummary(content: ReportContent | null): ReportSummary {
  const summary = content?.report_json.summary || {};
  const matchRaw = summary.match_score;
  const embeddingRaw = summary.embedding_similarity;
  const hasNumericScores = typeof matchRaw === 'number' && typeof embeddingRaw === 'number';
  return {
    matchScore: toPercent(matchRaw),
    embeddingSimilarity: toPercent(embeddingRaw),
    combinedFitScore: hasNumericScores ? formatAverageFitScore(matchRaw, embeddingRaw) : 'n/a',
    fitLabel: summary.fit_label ? summary.fit_label.toUpperCase() : 'N/A',
  };
}

function getActiveFitBand(content: ReportContent | null): FitBand {
  const summary = content?.report_json.summary || {};
  const matchScore = typeof summary.match_score === 'number' ? summary.match_score : 0;
  const embeddingSimilarity = typeof summary.embedding_similarity === 'number' ? summary.embedding_similarity : 0;

  for (let i = FIT_BANDS.length - 1; i >= 0; i -= 1) {
    const band = FIT_BANDS[i];
    if (matchScore >= band.minMatchScore && embeddingSimilarity >= band.minEmbeddingSimilarity) {
      return band;
    }
  }

  return FIT_BANDS[0];
}

function getNextFitBand(activeBand: FitBand): FitBand | null {
  const index = FIT_BANDS.findIndex((band) => band.label === activeBand.label);
  if (index < 0 || index >= FIT_BANDS.length - 1) {
    return null;
  }
  return FIT_BANDS[index + 1];
}

function getFitScores(content: ReportContent | null): { matchScore: number; embeddingSimilarity: number } {
  const summary = content?.report_json.summary || {};
  return {
    matchScore: typeof summary.match_score === 'number' ? summary.match_score : 0,
    embeddingSimilarity: typeof summary.embedding_similarity === 'number' ? summary.embedding_similarity : 0,
  };
}

function getBandForMetric(value: number, metric: 'minMatchScore' | 'minEmbeddingSimilarity'): FitBand {
  for (let i = FIT_BANDS.length - 1; i >= 0; i -= 1) {
    const band = FIT_BANDS[i];
    if (value >= band[metric]) {
      return band;
    }
  }
  return FIT_BANDS[0];
}

function buildLegendGuidance(
  activeBand: FitBand,
  nextBand: FitBand | null,
  scores: { matchScore: number; embeddingSimilarity: number },
): string {
  if (!nextBand) {
    return 'You are already at the top band; focus on role-by-role tailoring to stay strong.';
  }

  const neededMatch = Math.max(0, nextBand.minMatchScore - scores.matchScore);
  const neededEmbedding = Math.max(0, nextBand.minEmbeddingSimilarity - scores.embeddingSimilarity);

  if (neededMatch > 0 && neededEmbedding > 0) {
    return `To reach ${nextBand.label}, aim for roughly ${Math.round(nextBand.minMatchScore * 100)}%+ Match Score and ${Math.round(nextBand.minEmbeddingSimilarity * 100)}%+ Alignment Similarity.`;
  }

  if (neededMatch > 0) {
    return `You already meet the ${nextBand.label} Alignment Similarity threshold. To reach ${nextBand.label} overall, raise Match Score from ${Math.round(scores.matchScore * 100)}% to about ${Math.round(nextBand.minMatchScore * 100)}%+ by aligning more exact requirement language.`;
  }

  if (neededEmbedding > 0) {
    return `You already meet the ${nextBand.label} Match Score threshold. To reach ${nextBand.label} overall, raise Alignment Similarity from ${Math.round(scores.embeddingSimilarity * 100)}% to about ${Math.round(nextBand.minEmbeddingSimilarity * 100)}%+ by expanding role-context evidence around your existing skills and tools.`;
  }

  return `${activeBand.guidance}`;
}

function buildSignalInterpretation(matchScore: number, embeddingSimilarity: number): string {
  const highMatch = matchScore >= 0.4;
  const highSimilarity = embeddingSimilarity >= 0.55;
  const lowMatch = matchScore < 0.25;
  const lowSimilarity = embeddingSimilarity < 0.35;

  const matchPct = Math.round(matchScore * 100);
  const simPct = Math.round(embeddingSimilarity * 100);

  if (lowMatch && highSimilarity) {
    return `A ${matchPct}% Match Score alongside ${simPct}% Alignment Similarity suggests your experience context is close, but explicit requirement-language coverage is still thin. Review missing keywords and mirror exact requirement phrasing where it genuinely matches your background.`;
  }
  if (highMatch && highSimilarity) {
    const combinedPct = Math.round(averageFitScore(matchScore, embeddingSimilarity) * 100);
    const overfitNote =
      combinedPct >= 85
        ? ' Combined scores above ~85% often mean heavy tailoring to one posting—make sure the resume still reads naturally for similar roles.'
        : '';
    return `A ${matchPct}% Match Score and ${simPct}% Alignment Similarity is a strong result. You are matching both explicit requirements and broader role context. Focus on impact depth and quantified outcomes instead of adding more keywords.${overfitNote}`;
  }
  if (highMatch && lowSimilarity) {
    return `A ${matchPct}% Match Score with only ${simPct}% Alignment Similarity means you hit many required terms, but supporting context is thin. Add stronger role-specific examples around those keywords to improve credibility.`;
  }
  if (lowMatch && lowSimilarity) {
    return `A ${matchPct}% Match Score and ${simPct}% Alignment Similarity indicates limited overlap in both requirements and context. Start with the highest-value missing requirements and add direct project evidence for each.`;
  }
  // Moderate zone
  if (matchScore >= 0.25 && embeddingSimilarity >= 0.35) {
    return `A ${matchPct}% Match Score and ${simPct}% Alignment Similarity shows reasonable alignment. Prioritize missing high-signal requirements and strengthen each with tool + scope + metric evidence.`;
  }
  return `Match Score: ${matchPct}%, Alignment Similarity: ${simPct}%. Review the missing keywords and Fit Legend below for guidance on where to focus.`;
}

export function buildPreviewHtml(content: ReportContent | null, resumePdfObjectUrl?: string): string {
  if (!content) {
    return '<html><body style="font-family: Georgia, serif; padding: 24px;">No report content yet.</body></html>';
  }

  const summary = content.report_json.summary || {};
  const matchScore = toPercent(summary.match_score);
  const fitLabel = summary.fit_label ? escapeHtml(summary.fit_label.toUpperCase()) : 'N/A';
  const embeddingSimilarity = escapeHtml(toPercent(summary.embedding_similarity));
  const safeMatchScore = escapeHtml(matchScore);
  const safeJobId = escapeHtml(content.job_id);
  const humanStatus = escapeHtml(formatPipelineStatus(content.status, content.stage));

  const metricsMarkup = `
    <div style="display:flex;gap:16px;margin:16px 0 0;">
      <div style="flex:1;padding:16px;border:1px solid #e1d6c3;border-radius:8px;">
        <p style="margin:0 0 4px;font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:#5b6662;">Match Score</p>
        <p style="margin:0;font-size:28px;font-weight:700;">${safeMatchScore}</p>
      </div>
      <div style="flex:1;padding:16px;border:1px solid #e1d6c3;border-radius:8px;">
        <p style="margin:0 0 4px;font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:#5b6662;">Fit Level</p>
        <p style="margin:0;font-size:28px;font-weight:700;">${fitLabel}</p>
      </div>
      <div style="flex:1;padding:16px;border:1px solid #e1d6c3;border-radius:8px;">
        <p style="margin:0 0 4px;font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:#5b6662;">Alignment Similarity</p>
        <p style="margin:0;font-size:28px;font-weight:700;">${embeddingSimilarity}</p>
      </div>
    </div>`;

  const sections = buildSections(content);
  const roleGuidance = inferRoleGuidance(content);
  const recommendationSection = sections.find((section) => section.title === 'Recommended Next Steps');
  const coreSections = sections.filter((section) => section.title !== 'Recommended Next Steps');
  const missingKeywords = filterReportKeywords(content?.report_json.highlights?.missing_keywords || []);
  const sectionMarkup = coreSections
    .map((section) => {
      const itemsMarkup = (section.items || [])
        .map((item) => `<span style="display:inline-block;margin:0 8px 8px 0;padding:6px 12px;border-radius:999px;background:#f2ede3;border:1px solid #e1d6c3;font-size:13px;">${escapeHtml(item)}</span>`)
        .join('');
      const bodyMarkup = section.body ? `<p style="margin: 10px 0 0; line-height: 1.7; font-size: 15px;">${escapeHtml(section.body)}</p>` : '';
      return `<section style="margin-top:28px;padding-top:20px;border-top:1px solid #e1d6c3;">
        <h2 style="margin:0 0 10px;font-size:13px;text-transform:uppercase;letter-spacing:0.08em;color:#5b6662;">${escapeHtml(section.title)}</h2>
        ${itemsMarkup ? `<div style="margin-top:8px;">${itemsMarkup}</div>` : ''}
        ${bodyMarkup}
      </section>`;
    })
    .join('');
  const recommendationMarkup = buildRecommendationMarkup(
    recommendationSection,
    roleGuidance,
    content?.source_documents?.resume_text || '',
    missingKeywords,
  );
  const sourceDocumentsMarkup = buildSourceDocumentsMarkup(content, resumePdfObjectUrl);

  return `<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Revue Report — ${safeJobId}</title>
  <style>
    * { box-sizing: border-box; }
    body { font-family: Georgia, serif; color: #202625; background: #fff; margin: 0; padding: 32px 40px; max-width: 820px; }
    @media print {
      body { padding: 0; }
      .no-print { display: none !important; }
      section { page-break-inside: avoid; }
    }
  </style>
</head>
<body>
  <div style="border-bottom:2px solid #202625;padding-bottom:16px;margin-bottom:8px;">
    <h1 style="margin:0 0 4px;font-size:32px;letter-spacing:-0.01em;">Revue Report</h1>
    <p style="margin:0;color:#5b6662;font-size:13px;">Report ID: ${safeJobId} &nbsp;·&nbsp; ${humanStatus}</p>
  </div>
  ${metricsMarkup}
  ${sectionMarkup}
  ${recommendationMarkup}
  ${sourceDocumentsMarkup}
  <p style="margin-top:40px;font-size:12px;color:#9aada8;" class="no-print">Generated by Revue.ai</p>
</body>
</html>`;
}

export function ReportPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useRequireAuth();
  const { jobId, resetWorkflow } = useRevue();
  const { credits, loading: creditsLoading, refreshCredits } = useCredits();
  const { previewTier: adminPreviewTier } = useAdminReportTierPreview();
  const [reportContent, setReportContent] = useState<ReportContent | null>(null);
  const [reportAccess, setReportAccess] = useState<ReportAccessResponse | null>(null);
  const [activeTab, setActiveTab] = useState<ReportTabId>('overview');
  const [error, setError] = useState('');
  const [shareMessage, setShareMessage] = useState('');
  const [downloadMessage, setDownloadMessage] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [isSharing, setIsSharing] = useState(false);
  const [isDownloadingPdf, setIsDownloadingPdf] = useState(false);
  const [isUpgrading, setIsUpgrading] = useState(false);
  const [isGeneratingPremium, setIsGeneratingPremium] = useState(false);
  const [showPremiumProcessingModal, setShowPremiumProcessingModal] = useState(false);
  const [isSavingTargetPosting, setIsSavingTargetPosting] = useState(false);
  const [targetPostingError, setTargetPostingError] = useState('');
  const [showFitLegend, setShowFitLegend] = useState(false);
  const [similarPriorReport, setSimilarPriorReport] = useState<{ jobId: string; label: string } | null>(null);

  const activeJobId = useMemo(() => {
    if (typeof router.query.job_id === 'string' && router.query.job_id) {
      return router.query.job_id;
    }
    return jobId;
  }, [jobId, router.query.job_id]);

  useEffect(() => {
    if (authLoading || !user) {
      return;
    }

    if (!activeJobId) {
      setError('Missing job id. Please run a report first.');
      setIsLoading(false);
      return;
    }

    let cancelled = false;

    const sleep = (ms: number) => new Promise<void>((resolve) => {
      window.setTimeout(resolve, ms);
    });

    async function fetchReportSnapshot() {
      const [contentResponse, accessResponse] = await Promise.all([
        authenticatedApiFetch(`/report/${encodeURIComponent(activeJobId)}/content`),
        authenticatedApiFetch(`/report/${encodeURIComponent(activeJobId)}/access`),
      ]);
      const body = (await readJsonResponse(contentResponse)) as ReportContent | { detail?: string } | null;
      const accessBody = (await readJsonResponse(accessResponse)) as ReportAccessResponse | { detail?: string } | null;
      return { contentResponse, accessResponse, body, accessBody };
    }

    async function loadReport(attempt = 1) {
      setIsLoading(true);
      workflowLog.info('report', 'Loading report content', { jobId: activeJobId, attempt });
      try {
        const { contentResponse, accessResponse, body, accessBody } = await fetchReportSnapshot();

        if (contentResponse.status === 409) {
          const maxAttempts = 12;
          const retryDelayMs = 2500;
          if (!cancelled && attempt < maxAttempts) {
            workflowLog.warn('report', 'Report content not ready yet; retrying', {
              jobId: activeJobId,
              attempt,
              maxAttempts,
              retryDelayMs,
            });
            await sleep(retryDelayMs);
            if (!cancelled) {
              return loadReport(attempt + 1);
            }
          }
        }

        if (!contentResponse.ok) {
          const detail = body && 'detail' in body && typeof body.detail === 'string' ? body.detail : 'Unable to load generated report.';
          workflowLog.error('report', 'Failed to load report content', {
            jobId: activeJobId,
            status: contentResponse.status,
            detail,
            attempt,
          });
          throw new Error(detail);
        }

        if (cancelled) {
          return;
        }

        const content = body as ReportContent;
        setReportContent(content);
        if (accessResponse.ok && accessBody && 'report_tier' in accessBody) {
          setReportAccess(accessBody);
          setAdminReportActualTier(accessBody.report_tier);
        } else {
          setReportAccess(null);
        }
        setError('');
        workflowLog.reportDiagnostics(activeJobId, content.report_json as Record<string, unknown> | undefined);

        if (!cancelled && accessResponse.ok && accessBody && 'report_tier' in accessBody) {
          const loadedSections = getPremiumSections(content.report_json);
          const needed = premiumSectionsNeededForAccess(accessBody.report_tier, accessBody);
          const missing = needed.filter((key) => loadedSections[key]?.status !== 'ready');
          const deferPremiumGeneration = needsPremiumTargetPostingSelection(
            accessBody.report_tier,
            content.source_documents?.postings,
            content.source_documents?.target_posting_index,
          );
          if (missing.length && !deferPremiumGeneration) {
            try {
              const generateResponse = await authenticatedApiFetch(
                `/report/${encodeURIComponent(activeJobId)}/generate`,
                { method: 'POST' },
              );
              if (generateResponse.ok) {
                const refreshed = await fetchReportSnapshot();
                if (!cancelled && refreshed.contentResponse.ok && refreshed.body && 'report_json' in refreshed.body) {
                  setReportContent(refreshed.body);
                }
              }
            } catch (generationError) {
              workflowLog.warn('report', 'Initial premium generation failed', {
                jobId: activeJobId,
                error: generationError instanceof Error ? generationError.message : 'unknown',
              });
            }
          }
        }
      } catch (loadError) {
        if (cancelled) {
          return;
        }

        const message = loadError instanceof Error ? loadError.message : 'Unable to load generated report.';
        workflowLog.error('report', 'Report load error', { jobId: activeJobId, error: message, attempt });
        setError(message);
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }

    loadReport();

    return () => {
      cancelled = true;
    };
  }, [activeJobId, authLoading, user]);

  useEffect(() => {
    if (authLoading || !user || !activeJobId || !reportContent) {
      setSimilarPriorReport(null);
      return;
    }

    let cancelled = false;

    async function loadSimilarPriorReport() {
      try {
        const response = await authenticatedApiFetch('/report/history');
        const body = (await readJsonResponse(response)) as {
          items?: Array<{
            job_id: string;
            job_family_name: string | null;
            resume_name: string | null;
          }>;
        } | null;

        if (!response.ok || !body?.items || cancelled) {
          return;
        }

        const currentItem = body.items.find((item) => item.job_id === activeJobId);
        if (!currentItem) {
          if (!cancelled) {
            setSimilarPriorReport(null);
          }
          return;
        }

        const prior = body.items.find((item) => {
          if (item.job_id === activeJobId) {
            return false;
          }
          if (currentItem.job_family_name && item.job_family_name === currentItem.job_family_name) {
            return true;
          }
          if (currentItem.resume_name && item.resume_name === currentItem.resume_name) {
            return true;
          }
          return false;
        });

        if (prior && !cancelled) {
          setSimilarPriorReport({
            jobId: prior.job_id,
            label: prior.job_family_name || prior.resume_name || 'a similar role',
          });
        } else if (!cancelled) {
          setSimilarPriorReport(null);
        }
      } catch {
        if (!cancelled) {
          setSimilarPriorReport(null);
        }
      }
    }

    void loadSimilarPriorReport();

    return () => {
      cancelled = true;
    };
  }, [activeJobId, authLoading, reportContent, user]);

  const reportSections = buildSections(reportContent);
  const fitScores = getFitScores(reportContent);
  const reportSummary = buildSummary(reportContent);
  const activeFitBand = getActiveFitBand(reportContent);
  const nextFitBand = getNextFitBand(activeFitBand);
  const matchBand = getBandForMetric(fitScores.matchScore, 'minMatchScore');
  const embeddingBand = getBandForMetric(fitScores.embeddingSimilarity, 'minEmbeddingSimilarity');
  const legendGuidance = buildLegendGuidance(activeFitBand, nextFitBand, fitScores);
  const recommendationSection = reportSections.find((section) => section.title === 'Recommended Next Steps');
  const coreSections = reportSections.filter((section) => section.title !== 'Recommended Next Steps');
  const groupedRecommendations = splitRecommendations(recommendationSection?.items || [], reportContent?.source_documents?.resume_text || '');
  const effectiveReportAccess = useMemo(() => {
    if (!reportAccess) {
      return null;
    }

    if (credits?.is_admin && adminPreviewTier) {
      return applyReportTierPreview(reportAccess, adminPreviewTier);
    }

    return reportAccess;
  }, [reportAccess, credits?.is_admin, adminPreviewTier]);

  const showTargetPostingPicker = useMemo(
    () =>
      needsPremiumTargetPostingSelection(
        effectiveReportAccess?.report_tier,
        reportContent?.source_documents?.postings,
        reportContent?.source_documents?.target_posting_index,
      ),
    [
      effectiveReportAccess?.report_tier,
      reportContent?.source_documents?.postings,
      reportContent?.source_documents?.target_posting_index,
    ],
  );

  const matchedKeywords = filterReportKeywords(reportContent?.report_json.highlights?.matched_keywords || []);
  const missingKeywords = filterReportKeywords(reportContent?.report_json.highlights?.missing_keywords || []);
  const fallbackRoleGuidance = inferRoleGuidance(reportContent);
  const premiumSections = getPremiumSections(reportContent?.report_json);
  const premiumTargetRoleView = buildPremiumTargetRoleView({
    sections: premiumSections,
    fallbackGuidance: fallbackRoleGuidance,
    accessLevel: effectiveReportAccess?.target_role_tab || 'teaser',
  });
  const roleGuidance = premiumTargetRoleView.roleGuidance;
  const fallbackRewriteRecommendations = groupedRecommendations.rewrites.length
    ? groupedRecommendations.rewrites
    : buildFallbackRewrites(reportContent?.source_documents?.resume_text || '', missingKeywords);
  const rewriteWorkspaceContent = premiumSections.rewrite_workspace?.content || null;
  const rewriteRecommendations = buildRewriteEntriesFromPremium({
    sections: premiumSections,
    accessLevel: effectiveReportAccess?.rewrite_tab || 'teaser',
    fallbackRewrites: fallbackRewriteRecommendations,
  });
  const fallbackInterviewPrep = buildExpandedInterviewPrep({
    strengths: reportContent?.report_json.highlights?.section_three_strengths || [],
    missingKeywords,
    matchedKeywords,
    resumeKeywords: reportContent?.report_json.highlights?.resume_keywords || [],
    primaryRole: roleGuidance?.primaryRole,
    recommendations: recommendationSection?.items || [],
    postings: reportContent?.source_documents?.postings || [],
    targetPostingIndex: reportContent?.source_documents?.target_posting_index,
  });
  const interviewPrep = buildInterviewPrepFromPremium(
    premiumSections.interview_prep?.content || null,
    fallbackInterviewPrep,
  );
  const premiumSectionsLoading = effectiveReportAccess
    ? isPremiumSectionLoading(
        premiumSections,
        premiumSectionsNeededForAccess(effectiveReportAccess.report_tier, effectiveReportAccess),
      )
    : false;
  const upgradePaths = getUpgradePaths(effectiveReportAccess?.report_tier || 'trial');
  const pdfUnlockTier = nextTierForFeature(effectiveReportAccess?.report_tier || 'trial', 'pdf');
  const canDownloadPdf = Boolean(effectiveReportAccess?.pdf_download);
  const isAdminPreviewing = Boolean(credits?.is_admin && adminPreviewTier);

  async function handleDownloadPdf() {
    if (!reportContent || !canDownloadPdf || !activeJobId || !effectiveReportAccess) {
      return;
    }

    setIsDownloadingPdf(true);
    setDownloadMessage('');

    try {
      const previewQuery =
        isAdminPreviewing && adminPreviewTier
          ? `?preview_tier=${encodeURIComponent(adminPreviewTier)}`
          : '';
      const payload = buildReportPdfPayload({
        jobId: activeJobId,
        status: reportContent.status,
        stage: reportContent.stage,
        access: effectiveReportAccess,
        reportSummary,
        coreSections,
        recommendationSection,
        roleGuidance,
        groupedRecommendations,
        matchedKeywords,
        missingKeywords,
        rewriteRecommendations,
        interviewPrep,
        resumeText: reportContent.source_documents?.resume_text || '',
        legendGuidance,
        activeFitBand,
        matchBand,
        embeddingBand,
        deepDiveContent: premiumTargetRoleView.deepDive,
        rewriteWorkspaceContent,
        snapshotContent: premiumTargetRoleView.snapshot,
        fitScores,
        postings: reportContent.source_documents?.postings || [],
        targetPostingIndex: reportContent.source_documents?.target_posting_index,
      });
      const response = await authenticatedApiFetch(
        `/report/${encodeURIComponent(activeJobId)}/download${previewQuery}`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        },
      );
      if (!response.ok) {
        const body = (await readJsonResponse(response)) as { detail?: string } | null;
        const detail =
          body && 'detail' in body && typeof body.detail === 'string' ? body.detail : 'Unable to download report PDF.';
        throw new Error(detail);
      }

      const blob = await response.blob();
      if (!blob.size) {
        throw new Error('Downloaded PDF was empty. Please retry.');
      }

      const objectUrl = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = objectUrl;
      link.download = `revue-report-${activeJobId}.pdf`;
      link.click();
      URL.revokeObjectURL(objectUrl);
      const tierLabel = response.headers.get('X-Report-Tier');
      setDownloadMessage(tierLabel ? `PDF downloaded (${tierLabel} tier).` : 'PDF downloaded.');
    } catch (downloadError) {
      const message = downloadError instanceof Error ? downloadError.message : 'Unable to download report PDF.';
      setDownloadMessage(message);
    } finally {
      setIsDownloadingPdf(false);
    }
  }

  async function handleShareReport() {
    if (!activeJobId) {
      return;
    }

    setIsSharing(true);
    setShareMessage('');

    try {
      const response = await authenticatedApiFetch(`/report/${encodeURIComponent(activeJobId)}/share`, {
        method: 'POST',
      });
      const body = (await readJsonResponse(response)) as ReportShareResponse | { detail?: string } | null;

      if (!response.ok || !body || !('share_path' in body)) {
        const detail =
          body && 'detail' in body && typeof body.detail === 'string' ? body.detail : 'Unable to create share link.';
        throw new Error(detail);
      }

      const shareUrl = `${window.location.origin}${body.share_path}`;
      await navigator.clipboard.writeText(shareUrl);
      setShareMessage('Share link copied to clipboard.');
    } catch (shareError) {
      const message = shareError instanceof Error ? shareError.message : 'Unable to create share link.';
      setShareMessage(message);
    } finally {
      setIsSharing(false);
    }
  }

  async function refreshReportContent() {
    if (!activeJobId) {
      return null;
    }

    const [contentResponse, accessResponse] = await Promise.all([
      authenticatedApiFetch(`/report/${encodeURIComponent(activeJobId)}/content`),
      authenticatedApiFetch(`/report/${encodeURIComponent(activeJobId)}/access`),
    ]);
    const body = (await readJsonResponse(contentResponse)) as ReportContent | { detail?: string } | null;
    const accessBody = (await readJsonResponse(accessResponse)) as ReportAccessResponse | { detail?: string } | null;

    if (contentResponse.ok && body && 'report_json' in body) {
      setReportContent(body);
    }
    if (accessResponse.ok && accessBody && 'report_tier' in accessBody) {
      setReportAccess(accessBody);
      setAdminReportActualTier(accessBody.report_tier);
    }
    return { body, accessBody, contentResponse, accessResponse };
  }

  async function generatePremiumSectionsForAccess(access: ReportAccessResponse) {
    if (!activeJobId) {
      return;
    }

    const needed = premiumSectionsNeededForAccess(access.report_tier, access);
    const currentSections = getPremiumSections(reportContent?.report_json);
    const missing = needed.filter((key) => currentSections[key]?.status !== 'ready');
    if (!missing.length) {
      return;
    }

    setIsGeneratingPremium(true);
    try {
      const response = await authenticatedApiFetch(`/report/${encodeURIComponent(activeJobId)}/generate`, {
        method: 'POST',
      });
      const payload = (await readJsonResponse(response)) as PremiumSectionsGenerateResponse | { detail?: string } | null;
      if (!response.ok) {
        const detail =
          payload && 'detail' in payload && typeof payload.detail === 'string'
            ? payload.detail
            : 'Unable to generate premium sections.';
        workflowLog.warn('report', 'Premium generation failed', { jobId: activeJobId, detail });
        return;
      }
      await refreshReportContent();
    } catch (generationError) {
      workflowLog.warn('report', 'Premium generation error', {
        jobId: activeJobId,
        error: generationError instanceof Error ? generationError.message : 'unknown',
      });
    } finally {
      setIsGeneratingPremium(false);
    }
  }

  async function handleUpgradeReport(targetTier: PaidReportTier) {
    if (!activeJobId) {
      return;
    }

    setIsUpgrading(true);
    setShowPremiumProcessingModal(true);
    setError('');

    try {
      const response = await authenticatedApiFetch(`/report/${encodeURIComponent(activeJobId)}/upgrade`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ target_tier: targetTier }),
      });
      const body = (await readJsonResponse(response)) as ReportUpgradeResponse | { detail?: string } | null;

      if (!response.ok || !body || !('access' in body)) {
        const detail =
          body && 'detail' in body && typeof body.detail === 'string' ? body.detail : 'Unable to upgrade report.';
        throw new Error(detail);
      }

      setReportAccess(body.access);
      await refreshCredits();
      const refreshed = await refreshReportContent();
      const refreshedContent =
        refreshed?.body && 'report_json' in refreshed.body ? refreshed.body : reportContent;
      const shouldPickTargetPosting = needsPremiumTargetPostingSelection(
        body.report_tier,
        refreshedContent?.source_documents?.postings,
        refreshedContent?.source_documents?.target_posting_index,
      );

      if (!shouldPickTargetPosting) {
        await generatePremiumSectionsForAccess(body.access);
      } else {
        setActiveTab('overview');
      }
      workflowLog.info('report', 'Report upgraded', {
        jobId: activeJobId,
        previousTier: body.previous_tier,
        reportTier: body.report_tier,
        creditsSpent: body.credits_spent,
      });
    } catch (upgradeError) {
      const message = upgradeError instanceof Error ? upgradeError.message : 'Unable to upgrade report.';
      setError(message);
    } finally {
      setIsUpgrading(false);
      setShowPremiumProcessingModal(false);
    }
  }

  async function handleConfirmTargetPosting(targetPostingIndex: number) {
    if (!activeJobId || !reportAccess) {
      return;
    }

    setIsSavingTargetPosting(true);
    setShowPremiumProcessingModal(true);
    setTargetPostingError('');

    try {
      const response = await authenticatedApiFetch(`/report/${encodeURIComponent(activeJobId)}/target-posting`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ target_posting_index: targetPostingIndex }),
      });
      const body = (await readJsonResponse(response)) as ReportTargetPostingResponse | { detail?: string } | null;

      if (!response.ok || !body || !('target_posting_index' in body)) {
        const detail =
          body && 'detail' in body && typeof body.detail === 'string'
            ? body.detail
            : 'Unable to save target posting selection.';
        throw new Error(detail);
      }

      const refreshed = await refreshReportContent();
      const access = refreshed?.accessBody && 'report_tier' in refreshed.accessBody ? refreshed.accessBody : reportAccess;
      await generatePremiumSectionsForAccess(access);
      workflowLog.info('report', 'Target posting saved from overview', {
        jobId: activeJobId,
        targetPostingIndex: body.target_posting_index,
      });
    } catch (saveError) {
      const message =
        saveError instanceof Error ? saveError.message : 'Unable to save target posting selection.';
      setTargetPostingError(message);
    } finally {
      setIsSavingTargetPosting(false);
      setShowPremiumProcessingModal(false);
    }
  }

  async function handleStartNewRevue() {
    resetWorkflow({ preservePostings: true });
    await router.push('/postings');
  }

  if (authLoading || !user) {
    return null;
  }

  return (
    <StepShell
      className="step-layout--report"
      stepIndex={2}
      eyebrow="Step 3"
      title="Your Revue Report"
      description="A structured analysis of how your resume aligns with the selected job postings."
    >
      <div className="report-container">
        <section className="report-meta">
          <div className="report-meta__identity">
            <p className="eyebrow">Report Metadata</p>
            <p className="report-meta__id">{reportContent ? `Report ID: ${reportContent.job_id}` : 'Report ID pending'}</p>
            <p className="report-meta__status">
              {reportContent
                ? formatPipelineStatus(reportContent.status, reportContent.stage)
                : isLoading
                  ? 'Loading generated report...'
                  : 'No report available.'}
            </p>
            {effectiveReportAccess ? (
              <p className="report-meta__tier">
                Report tier: <strong>{effectiveReportAccess.report_tier}</strong>
                {isAdminPreviewing ? <span className="report-meta__preview"> · admin preview</span> : null}
              </p>
            ) : null}
          </div>
          <div className="report-toolbar">
            {canDownloadPdf ? (
              <button
                type="button"
                className="button button--primary report-toolbar__download"
                disabled={!reportContent || isDownloadingPdf}
                onClick={() => void handleDownloadPdf()}
              >
                <span className="report-toolbar__icon" aria-hidden="true">
                  ↓
                </span>
                <span>{isDownloadingPdf ? 'Preparing PDF...' : 'Download PDF'}</span>
              </button>
            ) : (
              <div className="report-toolbar__locked">
                <button type="button" className="button button--primary report-toolbar__download" disabled>
                  <span className="report-toolbar__icon" aria-hidden="true">
                    ↓
                  </span>
                  <span>Download PDF</span>
                </button>
                <p className="report-toolbar__pdf-note">
                  Browser print (Cmd+P) breaks layout and cuts off sections. Upgrade to Mid for a formatted PDF built
                  for mentors and recruiters.
                </p>
                <button
                  type="button"
                  className="button button--secondary report-toolbar__unlock"
                  disabled={!reportContent || isUpgrading}
                  onClick={() => void handleUpgradeReport(pdfUnlockTier)}
                >
                  Unlock PDF · +{upgradeCreditDelta(effectiveReportAccess?.report_tier || 'trial', pdfUnlockTier)} credit
                  {upgradeCreditDelta(effectiveReportAccess?.report_tier || 'trial', pdfUnlockTier) === 1 ? '' : 's'}
                </button>
              </div>
            )}
            <button
              type="button"
              className="button button--secondary report-toolbar__share"
              disabled={!reportContent || isSharing}
              onClick={() => void handleShareReport()}
            >
              {isSharing ? 'Creating link...' : 'Share link'}
            </button>
          </div>
        </section>

        {shareMessage ? <p className="field-group__message">{shareMessage}</p> : null}
        {downloadMessage ? <p className="field-group__message">{downloadMessage}</p> : null}
        {upgradePaths.length > 0 && !isAdminPreviewing ? (
          <div className="report-inline-upgrades">
            {upgradePaths.map((path) => (
              <ReportUpgradeButton
                key={path.targetTier}
                label={path.label}
                creditCost={path.creditCost}
                targetTier={path.targetTier}
                onUpgrade={(tier) => void handleUpgradeReport(tier)}
                disabled={isUpgrading}
              />
            ))}
          </div>
        ) : null}

        {similarPriorReport ? (
          <CompareSimilarBanner
            currentJobId={activeJobId}
            priorJobId={similarPriorReport.jobId}
            priorLabel={similarPriorReport.label}
          />
        ) : null}

        <ReportTabBar activeTab={activeTab} onTabChange={setActiveTab} />

        {error ? <p className="field-group__message field-group__message--error">{error}</p> : null}

        {activeTab === 'overview' ? (
          <>
        <section className="report-fit-overview">
          <p className="eyebrow report-fit-overview__label">Fit Overview</p>
          <div className="report-fit-formula">
            <article className="report-metric-card report-metric-card--score">
              <p>1. Match Score</p>
              <strong>{reportSummary.matchScore}</strong>
              <span>{FIT_METRIC_SUBTITLES.matchScore}</span>
            </article>
            <span className="report-fit-formula__operator" aria-hidden="true">
              +
            </span>
            <article className="report-metric-card report-metric-card--feature">
              <p>2. Alignment Similarity</p>
              <strong>{reportSummary.embeddingSimilarity}</strong>
              <span>{FIT_METRIC_SUBTITLES.alignmentSimilarity}</span>
            </article>
            <span className="report-fit-formula__operator" aria-hidden="true">
              =
            </span>
            <article className="report-metric-card report-metric-card--fit report-metric-card--emphasis">
              <p>3. Fit Level</p>
              <strong>{reportSummary.fitLabel}</strong>
              <span className="report-metric-card__combined">{reportSummary.combinedFitScore}</span>
              <span>{FIT_METRIC_SUBTITLES.fitLevelCombined}</span>
            </article>
          </div>
          <div className="report-fit-overview__guide">
            <p className="report-fit-overview__guide-title">{FIT_SCORE_GUIDE_TITLE}</p>
            <p className="report-fit-overview__guide-body">{FIT_SCORE_GUIDE_BODY}</p>
          </div>
          <div className="report-fit-legend" aria-label="Fit scoring legend">
            <div className="report-fit-legend__header">
              <p className="eyebrow">Fit Legend</p>
              <div className="report-fit-legend__summary-row">
                <p>
                  Fit Level is the band below when both metrics meet the thresholds. Your combined average is{' '}
                  {reportSummary.combinedFitScore}.
                </p>
                <button
                  type="button"
                  className="report-fit-legend__toggle"
                  aria-expanded={showFitLegend}
                  aria-controls="fit-legend-details"
                  onClick={() => setShowFitLegend((value) => !value)}
                >
                  {showFitLegend ? 'Hide legend' : 'Show legend'}
                </button>
              </div>
            </div>
            {showFitLegend ? (
              <div id="fit-legend-details" className="report-fit-legend__details">
                <div className="report-fit-legend__axis" aria-label="Per-metric fit tracks">
                  <p className="report-fit-legend__axis-item">
                    <span className="report-fit-legend__axis-label">Keyword Track</span>
                    <strong>{matchBand.label}</strong>
                    <span>{Math.round(fitScores.matchScore * 100)}%</span>
                  </p>
                  <p className="report-fit-legend__axis-item">
                    <span className="report-fit-legend__axis-label">Alignment Track</span>
                    <strong>{embeddingBand.label}</strong>
                    <span>{Math.round(fitScores.embeddingSimilarity * 100)}%</span>
                  </p>
                </div>
                <div className="report-fit-legend__scale" role="list" aria-label="Fit levels scale">
                  {FIT_BANDS.map((band) => {
                    const isActive = band.label.toUpperCase() === reportSummary.fitLabel;
                    return (
                      <article key={band.label} className={`report-fit-band${isActive ? ' report-fit-band--active' : ''}`} role="listitem">
                        <p className="report-fit-band__title">{band.label}</p>
                        <p className="report-fit-band__metric">
                          <span>Match Score:</span>
                          <span>{Math.round(band.minMatchScore * 100)}%+</span>
                        </p>
                        <p className="report-fit-band__metric">
                          <span>Alignment Similarity:</span>
                          <span>{Math.round(band.minEmbeddingSimilarity * 100)}%+</span>
                        </p>
                        {isActive ? (
                          <p className="report-fit-band__metric report-fit-band__metric--combined">
                            <span>Your combined fit:</span>
                            <span>{reportSummary.combinedFitScore}</span>
                          </p>
                        ) : null}
                      </article>
                    );
                  })}
                </div>
                <p className="report-fit-legend__guidance">
                  <strong>Current:</strong> {activeFitBand.label}. {activeFitBand.guidance}{' '}
                  {legendGuidance}
                </p>
              </div>
            ) : null}
          </div>
        </section>

        <section className="report-content">

          <div className="report-grid report-grid--single">
            {coreSections.map((section, index) => (
              <article key={section.title} className="report-card report-card--bold">
                <p className="eyebrow report-card__label">Section {String(index + 1).padStart(2, '0')}</p>
                <h2 className="report-card__title">{section.title}</h2>
                {section.items?.length ? (
                  <div className="report-tags">
                    {section.items.map((item) => (
                      <span key={`${section.title}-${item}`} className="report-tag">
                        {item}
                      </span>
                    ))}
                  </div>
                ) : null}
                {section.body
                  ? section.body.split('\n\n').map((paragraph, i) => (
                      <p key={i} className={i === 0 ? 'report-card__body report-card__body--lede' : 'report-card__body'}>{paragraph}</p>
                    ))
                  : null}
              </article>
            ))}
          </div>

          {recommendationSection ? (
            <article className="report-conclusion">
              <p className="eyebrow report-card__label">Conclusion</p>
              <h2 className="report-card__title report-card__title--conclusion">{recommendationSection.title}</h2>
              {roleGuidance?.primaryRole || roleGuidance?.currentResumeRead ? (
                <section className="report-conclusion__snapshot">
                  <p className="report-role-guidance__eyebrow">At a glance</p>
                  {roleGuidance?.primaryRole ? (
                    <p className="report-conclusion__role-line">
                      Current read: <strong>{roleGuidance.primaryRole}</strong>
                    </p>
                  ) : null}
                  {roleGuidance?.currentResumeRead ? (
                    <p className="report-card__body">{roleGuidance.currentResumeRead}</p>
                  ) : null}
                </section>
              ) : null}
              {groupedRecommendations.others.length ? (
                <ul className="report-recommendations">
                  {groupedRecommendations.others.map((item) => {
                    const parsed = parseRecommendationWhy(item);
                    return (
                      <li key={item} className="report-recommendation">
                        <p className="report-recommendation__line">{parsed.main}</p>
                        {parsed.why ? (
                          <p className="report-recommendation__why report-recommendation__why--conclusion">
                            | <em>{parsed.why}</em>
                          </p>
                        ) : null}
                      </li>
                    );
                  })}
                </ul>
              ) : recommendationSection.body ? (
                <p className="report-card__body">{recommendationSection.body}</p>
              ) : null}
              <div className="report-conclusion__tab-links">
                <p className="report-conclusion__tab-links-title">Go deeper in dedicated tabs</p>
                <div className="report-conclusion__tab-links-grid">
                  <button type="button" className="report-conclusion__tab-link" onClick={() => setActiveTab('target-role')}>
                    <strong>Target Role</strong>
                    <span>Pivot plan and tailored tips in Premium</span>
                  </button>
                  <button type="button" className="report-conclusion__tab-link" onClick={() => setActiveTab('rewrite')}>
                    <strong>Rewrite</strong>
                    <span>Full workspace, recruiter scoring, and ATS draft in Premium</span>
                  </button>
                  <button type="button" className="report-conclusion__tab-link" onClick={() => setActiveTab('interview')}>
                    <strong>Interview Prep</strong>
                    <span>JD-personalized technical and behavioral paths</span>
                  </button>
                </div>
              </div>
            </article>
          ) : null}

          {showTargetPostingPicker ? (
            <PremiumTargetPostingPanel
              postings={reportContent?.source_documents?.postings || []}
              onConfirm={handleConfirmTargetPosting}
              confirming={isSavingTargetPosting}
              error={targetPostingError}
            />
          ) : null}

          <SourceDocumentsSection
            resumeText={reportContent?.source_documents?.resume_text}
            postings={reportContent?.source_documents?.postings}
            targetPostingIndex={reportContent?.source_documents?.target_posting_index}
          />
        </section>
          </>
        ) : null}

        {activeTab === 'target-role' ? (
          <TargetRoleTab
            accessLevel={effectiveReportAccess?.target_role_tab || 'teaser'}
            roleGuidance={roleGuidance}
            snapshotContent={premiumTargetRoleView.snapshot}
            deepDiveContent={premiumTargetRoleView.deepDive}
            currentTier={effectiveReportAccess?.report_tier || 'trial'}
            missingKeywords={missingKeywords}
            fitLabel={reportSummary.fitLabel}
            isGenerating={isGeneratingPremium || premiumSectionsLoading}
            onUpgrade={(tier) => void handleUpgradeReport(tier)}
            upgrading={isUpgrading}
          />
        ) : null}

        {activeTab === 'rewrite' ? (
          <RewriteTab
            accessLevel={effectiveReportAccess?.rewrite_tab || 'teaser'}
            rewrites={rewriteRecommendations}
            workspaceContent={premiumSections.rewrite_workspace?.content || null}
            currentTier={effectiveReportAccess?.report_tier || 'trial'}
            resumeText={reportContent?.source_documents?.resume_text || ''}
            matchedKeywords={matchedKeywords}
            missingKeywords={missingKeywords}
            primaryRole={roleGuidance?.primaryRole || null}
            fitLabel={reportSummary.fitLabel}
            isGenerating={isGeneratingPremium || premiumSectionsLoading}
            onUpgrade={(tier) => void handleUpgradeReport(tier)}
            upgrading={isUpgrading}
          />
        ) : null}

        {activeTab === 'interview' ? (
          <InterviewPrepTab
            accessLevel={effectiveReportAccess?.interview_tab || 'teaser'}
            interviewPrep={interviewPrep}
            currentTier={effectiveReportAccess?.report_tier || 'trial'}
            isGenerating={isGeneratingPremium || premiumSectionsLoading}
            onUpgrade={(tier) => void handleUpgradeReport(tier)}
            upgrading={isUpgrading}
          />
        ) : null}

        {effectiveReportAccess && !isAdminPreviewing ? (
          <ReportUpsellCards
            currentTier={effectiveReportAccess.report_tier}
            onUpgrade={(tier) => void handleUpgradeReport(tier)}
            upgrading={isUpgrading}
          />
        ) : null}
      </div>

      <div className="report-footer">
        {(credits?.free_reports_remaining ?? 0) <= 1 && !credits?.is_admin ? (
          <UsageCounter
            credits={credits}
            loading={creditsLoading}
            showUpgradeLink
            variant="inline"
          />
        ) : null}
        <div className="form-actions form-actions--report">
          <Link href="/resume" className="button button--ghost">
            Back
          </Link>
          <button type="button" className="button button--secondary" onClick={() => void handleStartNewRevue()}>
            Save & Start a new Revue
          </button>
        </div>
      </div>

      <ReportProcessingModal
        isOpen={isUpgrading || showPremiumProcessingModal}
        title={
          isUpgrading
            ? 'Processing upgrade'
            : isSavingTargetPosting
              ? 'Saving your posting selection'
              : 'Generating premium sections'
        }
        message={
          isUpgrading
            ? 'Applying your tier upgrade and updating report access. This usually takes a few seconds.'
            : isSavingTargetPosting
              ? 'Saving your primary posting choice before generating Premium sections.'
              : 'Building target-role analysis, rewrite workspace, and interview prep for your report.'
        }
      />
    </StepShell>
  );
}