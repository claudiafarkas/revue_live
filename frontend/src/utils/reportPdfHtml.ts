import type { RoleGuidance } from '../components/report/TargetRoleTab';
import type { RewriteEntry } from '../components/report/RewriteTab';
import type { ReportAccessResponse } from '../types/report';
import { FIT_METRIC_SUBTITLES, FIT_SCORE_GUIDE_BODY, FIT_SCORE_GUIDE_TITLE } from './fitMetrics';
import { buildAtsResumeResult } from './atsResume';
import type { ExpandedInterviewPrep } from './interviewPrep';
import { buildPremiumTargetRoleContent } from './premiumTargetRole';
import { formatPipelineStatus } from './status';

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
  analysisMode: string;
};

type FitBandLabel = {
  label: string;
};

type MetricBand = {
  label: string;
};

export type ReportPdfInput = {
  jobId: string;
  status: string;
  stage: string;
  access: ReportAccessResponse;
  reportSummary: ReportSummary;
  coreSections: ReportSection[];
  recommendationSection?: ReportSection;
  roleGuidance: RoleGuidance | null;
  groupedRecommendations: {
    rewrites: RewriteEntry[];
    others: string[];
  };
  matchedKeywords: string[];
  missingKeywords: string[];
  rewriteRecommendations: RewriteEntry[];
  interviewPrep: ExpandedInterviewPrep;
  resumeText: string;
  legendGuidance: string;
  activeFitBand: FitBandLabel;
  matchBand: MetricBand;
  embeddingBand: MetricBand;
};

function escapeHtml(value: string): string {
  return value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function formatBodyParagraphs(body: string): string {
  return body
    .split('\n\n')
    .map((paragraph) => `<p class="body">${escapeHtml(paragraph)}</p>`)
    .join('');
}

function renderTags(items: string[]): string {
  if (!items.length) {
    return '';
  }

  return `<div class="tags">${items.map((item) => `<span class="tag">${escapeHtml(item)}</span>`).join('')}</div>`;
}

function tabPageHeader(tabId: string, title: string, description: string): string {
  return `
    <header class="tab-page-header">
      <p class="tab-page-header__workflow">Revue Report · ${escapeHtml(tabId)}</p>
      <h2 class="tab-page-header__title">${escapeHtml(title)}</h2>
      <p class="tab-page-header__description">${escapeHtml(description)}</p>
    </header>
  `;
}

function buildOverviewTab(input: ReportPdfInput): string {
  const { reportSummary, coreSections, recommendationSection, roleGuidance, groupedRecommendations, legendGuidance, activeFitBand, matchBand, embeddingBand } = input;

  const sectionMarkup = coreSections
    .map(
      (section, index) => `
        <article class="report-card">
          <p class="eyebrow">Section ${String(index + 1).padStart(2, '0')}</p>
          <h3 class="card-title">${escapeHtml(section.title)}</h3>
          ${renderTags(section.items || [])}
          ${section.body ? formatBodyParagraphs(section.body) : ''}
        </article>
      `,
    )
    .join('');

  const conclusionMarkup = recommendationSection
    ? `
      <article class="report-conclusion">
        <p class="eyebrow">Conclusion</p>
        <h3 class="card-title">${escapeHtml(recommendationSection.title)}</h3>
        ${
          roleGuidance?.primaryRole || roleGuidance?.currentResumeRead
            ? `
              <section class="at-a-glance">
                <p class="eyebrow">At a glance</p>
                ${roleGuidance?.primaryRole ? `<p class="role-line"><strong>Current read:</strong> ${escapeHtml(roleGuidance.primaryRole)}</p>` : ''}
                ${roleGuidance?.currentResumeRead ? `<p class="body">${escapeHtml(roleGuidance.currentResumeRead)}</p>` : ''}
              </section>
            `
            : ''
        }
        ${
          groupedRecommendations.others.length
            ? `<ul class="recommendation-list">${groupedRecommendations.others.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>`
            : recommendationSection.body
              ? formatBodyParagraphs(recommendationSection.body)
              : ''
        }
      </article>
    `
    : '';

  return `
    <section class="tab-page tab-page--overview">
      ${tabPageHeader('Overview tab', 'Fit overview and report sections', 'The same content shown on the Overview tab in your Revue report.')}
      <div class="fit-metrics">
        <article class="metric-card">
          <p class="eyebrow">Match Score</p>
          <p class="metric-value">${escapeHtml(reportSummary.matchScore)}</p>
          <p class="metric-note">${escapeHtml(FIT_METRIC_SUBTITLES.matchScore)}</p>
        </article>
        <article class="metric-card">
          <p class="eyebrow">Fit Level</p>
          <p class="metric-value">${escapeHtml(reportSummary.fitLabel)}</p>
          <p class="metric-value metric-value--secondary">${escapeHtml(reportSummary.combinedFitScore)}</p>
          <p class="metric-note">${escapeHtml(FIT_METRIC_SUBTITLES.fitLevelCombined)}</p>
        </article>
        <article class="metric-card">
          <p class="eyebrow">Alignment Similarity</p>
          <p class="metric-value">${escapeHtml(reportSummary.embeddingSimilarity)}</p>
          <p class="metric-note">${escapeHtml(FIT_METRIC_SUBTITLES.alignmentSimilarity)}</p>
        </article>
      </div>
      <section class="fit-guide">
        <p class="eyebrow">${escapeHtml(FIT_SCORE_GUIDE_TITLE)}</p>
        <p class="body">${escapeHtml(FIT_SCORE_GUIDE_BODY)}</p>
      </section>
      <section class="fit-legend">
        <p class="eyebrow">Fit legend</p>
        <p class="body">Fit Level is the band below when both metrics meet the thresholds. Your combined average is ${escapeHtml(reportSummary.combinedFitScore)}.</p>
        <div class="fit-legend__grid">
          <p><span>Keyword track</span><strong>${escapeHtml(matchBand.label)}</strong></p>
          <p><span>Alignment track</span><strong>${escapeHtml(embeddingBand.label)}</strong></p>
        </div>
        <p class="body"><strong>Current:</strong> ${escapeHtml(activeFitBand.label)}. ${escapeHtml(legendGuidance)}</p>
      </section>
      <div class="report-grid">${sectionMarkup}</div>
      ${conclusionMarkup}
    </section>
  `;
}

function buildTargetRoleTab(input: ReportPdfInput): string {
  const accessLevel = input.access.target_role_tab;
  if (accessLevel === 'teaser' || accessLevel === 'none' || !input.roleGuidance) {
    return '';
  }

  const { roleGuidance, missingKeywords, reportSummary } = input;
  const title = accessLevel === 'snapshot' ? 'Target role snapshot' : 'Target role deep-dive';
  const description =
    accessLevel === 'snapshot'
      ? 'A quick read on your current role family and adjacent matches from the Target Role tab.'
      : 'Premium positioning from the Target Role tab, including pivot plan and tailored tips.';

  const snapshotMarkup = `
    <section class="role-snapshot">
      <p class="eyebrow">Role snapshot</p>
      ${roleGuidance.primaryRole ? `<p class="label">Identified role family</p><p class="role-primary"><strong>${escapeHtml(roleGuidance.primaryRole)}</strong></p>` : ''}
      <p class="body">${escapeHtml(roleGuidance.currentResumeRead)}</p>
      ${
        roleGuidance.betterFitRoles.length
          ? `<p class="label">Top adjacent roles right now</p><div class="tags">${roleGuidance.betterFitRoles.map((role) => `<span class="tag">${escapeHtml(role)}</span>`).join('')}</div>`
          : ''
      }
    </section>
  `;

  if (accessLevel === 'snapshot') {
    return `
      <section class="tab-page tab-page--target-role">
        ${tabPageHeader('Target Role tab', title, description)}
        ${snapshotMarkup}
      </section>
    `;
  }

  const premium = buildPremiumTargetRoleContent({
    roleGuidance,
    missingKeywords,
    fitLabel: reportSummary.fitLabel,
  });

  const pivotPlanMarkup = premium.pivotPlan
    .map(
      (milestone) => `
        <article class="pivot-card">
          <div class="pivot-card__header"><strong>${escapeHtml(milestone.phase)}</strong><span>${escapeHtml(milestone.timeframe)}</span></div>
          <p class="body">${escapeHtml(milestone.focus)}</p>
          <ul>${milestone.actions.map((action) => `<li>${escapeHtml(action)}</li>`).join('')}</ul>
        </article>
      `,
    )
    .join('');

  const tipsMarkup = premium.tailoredTips
    .map(
      (item) => `
        <article class="tip-card">
          <p class="label">${escapeHtml(item.area)}</p>
          <p class="body">${escapeHtml(item.tip)}</p>
          <p class="body"><strong>Proof prompt:</strong> ${escapeHtml(item.evidencePrompt)}</p>
        </article>
      `,
    )
    .join('');

  return `
    <section class="tab-page tab-page--target-role">
      ${tabPageHeader('Target Role tab', title, description)}
      ${snapshotMarkup}
      <section class="sub-section">
        <h3 class="sub-title">Positioning narrative</h3>
        <p class="body">${escapeHtml(premium.positioningStatement)}</p>
      </section>
      <section class="sub-section">
        <h3 class="sub-title">4-week pivot plan</h3>
        <div class="pivot-plan">${pivotPlanMarkup}</div>
      </section>
      <section class="sub-section">
        <h3 class="sub-title">Tailored tips</h3>
        <div class="tip-grid">${tipsMarkup}</div>
      </section>
    </section>
  `;
}

function renderRewriteEntries(rewrites: RewriteEntry[]): string {
  return rewrites
    .map(
      (rewrite) => `
        <article class="rewrite-entry">
          <p><span class="rewrite-label">Current</span> <em>${escapeHtml(rewrite.before)}</em></p>
          <p><span class="rewrite-label rewrite-label--updated">Updated</span> ${escapeHtml(rewrite.after)}</p>
          <p class="rewrite-why">Why this helps: ${escapeHtml(rewrite.why)}</p>
        </article>
      `,
    )
    .join('');
}

function buildRewriteTab(input: ReportPdfInput): string {
  const accessLevel = input.access.rewrite_tab;
  if (accessLevel === 'teaser' || accessLevel === 'none' || !input.rewriteRecommendations.length) {
    return '';
  }

  const visibleRewrites = accessLevel === 'one_tip' ? input.rewriteRecommendations.slice(0, 1) : input.rewriteRecommendations;
  const isFull = accessLevel === 'full';
  const title = accessLevel === 'one_tip' ? 'Quick-win rewrite tip' : 'Full rewrite workspace';
  const description = isFull
    ? 'Recruiter scoring, rewrite suggestions, and ATS-friendly draft from the Rewrite tab.'
    : 'One grounded rewrite from the Rewrite tab.';

  let recruiterMarkup = '';
  let atsMarkup = '';

  if (isFull) {
    const atsResult = buildAtsResumeResult({
      resumeText: input.resumeText,
      rewrites: visibleRewrites,
      matchedKeywords: input.matchedKeywords,
      missingKeywords: input.missingKeywords,
      primaryRole: input.roleGuidance?.primaryRole || null,
      fitLabel: input.reportSummary.fitLabel,
    });

    if (atsResult) {
      recruiterMarkup = `
        <section class="sub-section">
          <h3 class="sub-title">Recruiter glance review</h3>
          <div class="recruiter-score">
            <strong>${atsResult.glance.overall}</strong>
            <span>${escapeHtml(atsResult.glance.label)}</span>
          </div>
          <p class="body">${escapeHtml(atsResult.glance.headline)}</p>
          <div class="signal-grid">
            ${atsResult.glance.signals
              .map(
                (signal) => `
                  <article class="signal-card">
                    <p><span>${escapeHtml(signal.label)}</span><strong>${signal.score}</strong></p>
                    <p class="body">${escapeHtml(signal.note)}</p>
                  </article>
                `,
              )
              .join('')}
          </div>
          <p class="body"><strong>Deeper recruiter read:</strong> ${escapeHtml(atsResult.deepDive.summary)}</p>
          ${atsResult.deepDive.sections
            .map(
              (section) => `
                <article class="deep-dive-card">
                  <h4>${escapeHtml(section.title)}</h4>
                  <p class="body"><strong>Assessment:</strong> ${escapeHtml(section.assessment)}</p>
                  <p class="body"><strong>Fix:</strong> ${escapeHtml(section.fix)}</p>
                </article>
              `,
            )
            .join('')}
        </section>
      `;

      atsMarkup = `
        <section class="sub-section">
          <h3 class="sub-title">ATS-friendly resume draft</h3>
          <p class="body">Generated from your uploaded resume, premium rewrites, and posting keyword gaps.</p>
          <ul class="notes-list">${atsResult.formattingNotes.map((note) => `<li>${escapeHtml(note)}</li>`).join('')}</ul>
          ${
            atsResult.keywordsAdded.length
              ? `<p class="body"><strong>Keywords to surface explicitly:</strong> ${escapeHtml(atsResult.keywordsAdded.join(', '))}</p>`
              : ''
          }
          <pre class="ats-resume">${escapeHtml(atsResult.atsResumeText)}</pre>
        </section>
      `;
    }
  }

  return `
    <section class="tab-page tab-page--rewrite">
      ${tabPageHeader('Rewrite tab', title, description)}
      ${recruiterMarkup}
      <section class="sub-section">
        <h3 class="sub-title">Rewrite suggestions</h3>
        ${renderRewriteEntries(visibleRewrites)}
      </section>
      ${atsMarkup}
    </section>
  `;
}

function buildInterviewTab(input: ReportPdfInput): string {
  if (input.access.interview_tab !== 'full') {
    return '';
  }

  const { interviewPrep } = input;

  function renderQuestionList(title: string, items: string[]): string {
    const visibleItems = items;
    if (!visibleItems.length) {
      return '';
    }

    return `
      <div class="question-block">
        <h4 class="question-title">${escapeHtml(title)}</h4>
        <ul>${visibleItems.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>
      </div>
    `;
  }

  return `
    <section class="tab-page tab-page--interview">
      ${tabPageHeader('Interview Prep tab', 'Interview preparation', 'JD-personalized interview paths from the Interview Prep tab.')}
      <section class="sub-section">
        <h3 class="sub-title">${interviewPrep.chosenJd.explicitlyChosen ? 'Based on your chosen JD from the postings page' : 'Based on your primary posting for this report'}</h3>
        <p class="label">${escapeHtml(interviewPrep.chosenJd.roleTitle || interviewPrep.chosenJd.postingLabel)}</p>
        <pre class="jd-preview">${escapeHtml(interviewPrep.chosenJd.preview)}</pre>
      </section>
      <section class="sub-section">
        <h3 class="sub-title">Interview paths</h3>
        <p class="body">Rehearse both domain-depth and behavioral questions tailored to this role and your resume.</p>
        <div class="paths-grid">
          <article class="path-card">${renderQuestionList(interviewPrep.paths.primaryLabel, interviewPrep.paths.primaryQuestions)}</article>
          <article class="path-card">${renderQuestionList(interviewPrep.paths.secondaryLabel, interviewPrep.paths.secondaryQuestions)}</article>
        </div>
      </section>
      <section class="sub-section">
        <h3 class="sub-title">Personalized for this role + your resume</h3>
        ${renderQuestionList('Lead with these strengths', interviewPrep.personalized.strengths)}
        ${renderQuestionList('Gap-focused questions to rehearse', interviewPrep.personalized.gapQuestions)}
        ${renderQuestionList('Questions mapped to this JD', interviewPrep.personalized.jdSpecificQuestions)}
        ${renderQuestionList('Talking points from your report', interviewPrep.personalized.talkingPoints)}
      </section>
    </section>
  `;
}

const PDF_STYLES = `
  @page { size: letter; margin: 0.6in; }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    color: #202625;
    font-family: Georgia, 'Times New Roman', serif;
    font-size: 10.5pt;
    line-height: 1.55;
    background: #fff;
  }
  .doc-header {
    border-bottom: 2px solid #202625;
    padding-bottom: 14px;
    margin-bottom: 18px;
  }
  .doc-header h1 {
    margin: 0 0 6px;
    font-size: 24pt;
    letter-spacing: -0.01em;
  }
  .doc-meta {
    margin: 0;
    color: #5b6662;
    font-size: 9pt;
  }
  .tab-page {
    page-break-before: always;
    break-before: page;
    padding-top: 6px;
  }
  .tab-page--overview {
    page-break-before: auto;
    break-before: auto;
  }
  .tab-page-header {
    margin: 0 0 18px;
    padding: 16px 18px;
    border-radius: 14px;
    border: 1px solid #d8cdb8;
    background: linear-gradient(180deg, #fbf8f2 0%, #f4efe4 100%);
  }
  .tab-page-header__workflow {
    margin: 0 0 6px;
    font-size: 8pt;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #6d7a74;
  }
  .tab-page-header__title {
    margin: 0 0 6px;
    font-size: 16pt;
    color: #1f2a27;
  }
  .tab-page-header__description {
    margin: 0;
    color: #4f5d58;
    font-size: 10pt;
  }
  .eyebrow {
    margin: 0 0 6px;
    font-size: 8pt;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #6d7a74;
  }
  .label {
    margin: 12px 0 6px;
    font-size: 8pt;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #6d7a74;
  }
  .body, p.body {
    margin: 8px 0 0;
    line-height: 1.65;
    color: #2d3834;
  }
  .fit-metrics {
    display: table;
    width: 100%;
    border-spacing: 10px 0;
    margin-bottom: 14px;
  }
  .metric-card {
    display: table-cell;
    width: 33%;
    padding: 12px;
    border: 1px solid #e1d6c3;
    border-radius: 10px;
    vertical-align: top;
  }
  .metric-value {
    margin: 0;
    font-size: 20pt;
    font-weight: 700;
  }
  .metric-value--secondary {
    margin-top: 4px;
    font-size: 16pt;
    color: #2f4a3a;
  }
  .metric-note {
    margin: 6px 0 0;
    font-size: 8.5pt;
    color: #6d7a74;
  }
  .fit-legend, .fit-guide, .report-card, .report-conclusion, .sub-section, .role-snapshot, .at-a-glance {
    margin-top: 16px;
    padding: 14px 16px;
    border: 1px solid #e1d6c3;
    border-radius: 12px;
    background: #fbf8f2;
    page-break-inside: avoid;
    break-inside: avoid;
  }
  .fit-legend__grid {
    display: table;
    width: 100%;
    margin-top: 8px;
  }
  .fit-legend__grid p {
    display: table-cell;
    width: 50%;
    margin: 0;
    font-size: 9.5pt;
  }
  .fit-legend__grid span {
    display: block;
    color: #6d7a74;
    font-size: 8pt;
    text-transform: uppercase;
    letter-spacing: 0.08em;
  }
  .card-title, .sub-title {
    margin: 0 0 8px;
    font-size: 12pt;
    color: #2d3834;
  }
  .sub-title {
    font-size: 11pt;
  }
  .tags {
    margin-top: 8px;
  }
  .tag {
    display: inline-block;
    margin: 0 6px 6px 0;
    padding: 4px 10px;
    border-radius: 999px;
    border: 1px solid #e1d6c3;
    background: #f2ede3;
    font-size: 9pt;
  }
  .report-grid {
    display: block;
  }
  .report-conclusion {
    background: linear-gradient(180deg, #fff8ef 0%, #fffdf8 100%);
    border-color: #d9c39a;
  }
  .role-line {
    margin: 0 0 8px;
    font-size: 11pt;
  }
  .role-primary {
    margin: 0 0 8px;
    font-size: 12pt;
  }
  .recommendation-list, ul {
    margin: 10px 0 0;
    padding-left: 18px;
  }
  li {
    margin-bottom: 8px;
  }
  .rewrite-entry, .pivot-card, .tip-card, .signal-card, .deep-dive-card, .path-card {
    margin-top: 12px;
    padding: 12px;
    border: 1px solid #e1d6c3;
    border-radius: 10px;
    background: #fff;
    page-break-inside: avoid;
    break-inside: avoid;
  }
  .rewrite-label {
    display: inline-block;
    margin-right: 8px;
    padding: 2px 7px;
    border-radius: 999px;
    border: 1px solid #cdbda4;
    background: #f0ebe2;
    font-size: 8pt;
    text-transform: uppercase;
    letter-spacing: 0.06em;
  }
  .rewrite-label--updated {
    border-color: #8eb79a;
    background: #e4f2e8;
    color: #2f5a43;
  }
  .rewrite-why {
    margin: 8px 0 0;
    font-size: 9.5pt;
    color: #3b4f49;
  }
  .recruiter-score strong {
    font-size: 22pt;
    margin-right: 8px;
  }
  .signal-grid, .pivot-plan, .tip-grid, .paths-grid {
    display: block;
  }
  .pivot-card__header {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 6px;
  }
  .jd-preview, .ats-resume, pre {
    margin: 10px 0 0;
    padding: 12px;
    border-radius: 10px;
    border: 1px solid #e1d6c3;
    background: #fff;
    white-space: pre-wrap;
    word-break: break-word;
    font-family: 'Courier New', monospace;
    font-size: 8.5pt;
    line-height: 1.5;
  }
  .notes-list {
    margin-top: 8px;
  }
  .doc-footer {
    margin-top: 24px;
    font-size: 8pt;
    color: #9aada8;
    text-align: center;
  }
`;

export function buildMergedReportPdfHtml(input: ReportPdfInput): string {
  const tabSections = [
    buildOverviewTab(input),
    buildTargetRoleTab(input),
    buildRewriteTab(input),
    buildInterviewTab(input),
  ].filter(Boolean);

  const humanStatus = formatPipelineStatus(input.status, input.stage);

  return `<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>Revue Report — ${escapeHtml(input.jobId)}</title>
  <style>${PDF_STYLES}</style>
</head>
<body>
  <header class="doc-header">
    <h1>Revue Report</h1>
    <p class="doc-meta">Report ID: ${escapeHtml(input.jobId)} · ${escapeHtml(humanStatus)}</p>
    <p class="doc-meta">Analysis mode: ${escapeHtml(input.reportSummary.analysisMode)} · Tier: ${escapeHtml(input.access.report_tier)}</p>
    <p class="doc-meta">This PDF merges the same tab content visible in your report workflow.</p>
  </header>
  ${tabSections.join('')}
  <p class="doc-footer">Generated by Revue.ai</p>
</body>
</html>`;
}
