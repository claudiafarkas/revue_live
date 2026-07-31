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

  return `<ul class="tag-list">${items.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>`;
}

function sectionBlock(heading: string, content: string, options?: { breakBefore?: boolean }): string {
  const breakClass = options?.breakBefore ? ' content-block--break' : '';
  return `
    <section class="content-block${breakClass}">
      <div class="section-head">${escapeHtml(heading)}</div>
      <div class="section-body">${content}</div>
    </section>
  `;
}

function tabPageHeader(tabId: string, title: string, description: string): string {
  return sectionBlock(
    tabId,
    `
      <h3 class="block-title">${escapeHtml(title)}</h3>
      <p class="body block-lede">${escapeHtml(description)}</p>
    `,
  );
}

function renderScoreRow(reportSummary: ReportSummary): string {
  return `
    <div class="score-row">
      <div class="score-item">
        <p class="score-number">${escapeHtml(reportSummary.matchScore)}</p>
        <p class="score-label">Match Score</p>
        <p class="score-caption">${escapeHtml(FIT_METRIC_SUBTITLES.matchScore)}</p>
      </div>
      <div class="score-item score-item--accent">
        <p class="score-number">${escapeHtml(reportSummary.fitLabel)}</p>
        <p class="score-number score-number--secondary">${escapeHtml(reportSummary.combinedFitScore)}</p>
        <p class="score-label">Fit Level</p>
        <p class="score-caption">${escapeHtml(FIT_METRIC_SUBTITLES.fitLevelCombined)}</p>
      </div>
      <div class="score-item">
        <p class="score-number">${escapeHtml(reportSummary.embeddingSimilarity)}</p>
        <p class="score-label">Alignment Similarity</p>
        <p class="score-caption">${escapeHtml(FIT_METRIC_SUBTITLES.alignmentSimilarity)}</p>
      </div>
    </div>
  `;
}

function buildOverviewTab(input: ReportPdfInput): string {
  const { reportSummary, coreSections, recommendationSection, roleGuidance, groupedRecommendations, legendGuidance, activeFitBand, matchBand, embeddingBand } = input;

  const sectionMarkup = coreSections
    .map((section, index) => {
      const content = `
        ${renderTags(section.items || [])}
        ${section.body ? formatBodyParagraphs(section.body) : ''}
      `;
      return sectionBlock(`Section ${String(index + 1).padStart(2, '0')} · ${section.title}`, content);
    })
    .join('');

  const conclusionContent = recommendationSection
    ? `
        ${
          roleGuidance?.primaryRole || roleGuidance?.currentResumeRead
            ? `
              <div class="inset-panel">
                <p class="mini-label">At a glance</p>
                ${roleGuidance?.primaryRole ? `<p class="body"><strong>Current read:</strong> ${escapeHtml(roleGuidance.primaryRole)}</p>` : ''}
                ${roleGuidance?.currentResumeRead ? `<p class="body">${escapeHtml(roleGuidance.currentResumeRead)}</p>` : ''}
              </div>
            `
            : ''
        }
        ${
          groupedRecommendations.others.length
            ? `<ol class="numbered-list">${groupedRecommendations.others.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ol>`
            : recommendationSection.body
              ? formatBodyParagraphs(recommendationSection.body)
              : ''
        }
      `
    : '';

  const conclusionMarkup = recommendationSection
    ? sectionBlock(`Conclusion · ${recommendationSection.title}`, conclusionContent, { breakBefore: true })
    : '';

  const fitGuideMarkup = sectionBlock(
    FIT_SCORE_GUIDE_TITLE,
    `<p class="body">${escapeHtml(FIT_SCORE_GUIDE_BODY)}</p>`,
  );

  const fitLegendMarkup = sectionBlock(
    'Fit Legend',
    `
      <p class="body">Fit Level is the band below when both metrics meet the thresholds. Your combined average is ${escapeHtml(reportSummary.combinedFitScore)}.</p>
      <div class="two-col two-col--legend">
        <div class="inset-panel">
          <p class="mini-label">Keyword Track</p>
          <p class="track-value">${escapeHtml(matchBand.label)}</p>
        </div>
        <div class="inset-panel">
          <p class="mini-label">Alignment Track</p>
          <p class="track-value">${escapeHtml(embeddingBand.label)}</p>
        </div>
      </div>
      <p class="body"><strong>Current:</strong> ${escapeHtml(activeFitBand.label)}. ${escapeHtml(legendGuidance)}</p>
    `,
  );

  return `
    <section class="tab-page tab-page--overview">
      ${tabPageHeader('Overview Tab', 'Fit overview and report sections', 'The same content shown on the Overview tab in your Revue report.')}
      ${sectionBlock('Fit Overview', renderScoreRow(reportSummary))}
      ${fitGuideMarkup}
      ${fitLegendMarkup}
      ${sectionMarkup}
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

  const snapshotContent = `
    ${roleGuidance.primaryRole ? `<p class="mini-label">Identified role family</p><p class="body role-primary"><strong>${escapeHtml(roleGuidance.primaryRole)}</strong></p>` : ''}
    <p class="body">${escapeHtml(roleGuidance.currentResumeRead)}</p>
    ${
      roleGuidance.betterFitRoles.length
        ? `<p class="mini-label">Top adjacent roles right now</p>${renderTags(roleGuidance.betterFitRoles)}`
        : ''
    }
  `;

  if (accessLevel === 'snapshot') {
    return `
      <section class="tab-page tab-page--target-role">
        ${tabPageHeader('Target Role Tab', title, description)}
        ${sectionBlock('Role Snapshot', snapshotContent)}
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
      (milestone, index) => `
        <div class="numbered-item">
          <p class="numbered-item__title">${index + 1}. ${escapeHtml(milestone.phase)} <span>${escapeHtml(milestone.timeframe)}</span></p>
          <p class="body">${escapeHtml(milestone.focus)}</p>
          <ul>${milestone.actions.map((action) => `<li>${escapeHtml(action)}</li>`).join('')}</ul>
        </div>
      `,
    )
    .join('');

  const tipsMarkup = premium.tailoredTips
    .map(
      (item, index) => `
        <div class="numbered-item">
          <p class="numbered-item__title">${index + 1}. ${escapeHtml(item.area)}</p>
          <p class="body">${escapeHtml(item.tip)}</p>
          <p class="body"><strong>Proof prompt:</strong> ${escapeHtml(item.evidencePrompt)}</p>
        </div>
      `,
    )
    .join('');

  return `
    <section class="tab-page tab-page--target-role">
      ${tabPageHeader('Target Role Tab', title, description)}
      ${sectionBlock('Role Snapshot', snapshotContent)}
      ${sectionBlock('Positioning Narrative', `<p class="body">${escapeHtml(premium.positioningStatement)}</p>`)}
      ${sectionBlock('4-Week Pivot Plan', pivotPlanMarkup)}
      ${sectionBlock('Tailored Tips', tipsMarkup)}
    </section>
  `;
}

function renderRewriteEntries(rewrites: RewriteEntry[]): string {
  return rewrites
    .map(
      (rewrite, index) => `
        <div class="numbered-item">
          <p class="numbered-item__title">${index + 1}. Rewrite suggestion</p>
          <p class="body"><span class="chip chip--current">Current</span> <em>${escapeHtml(rewrite.before)}</em></p>
          <p class="body"><span class="chip chip--updated">Updated</span> ${escapeHtml(rewrite.after)}</p>
          <p class="body rewrite-why"><strong>Why this helps:</strong> ${escapeHtml(rewrite.why)}</p>
        </div>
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
      recruiterMarkup = sectionBlock(
        'Recruiter Glance Review',
        `
          <div class="score-inline">
            <span class="score-number score-number--inline">${atsResult.glance.overall}%</span>
            <span class="score-inline-label">${escapeHtml(atsResult.glance.label)}</span>
          </div>
          <p class="body">${escapeHtml(atsResult.glance.headline)}</p>
          <div class="two-col">
            ${atsResult.glance.signals
              .map(
                (signal) => `
                  <div class="inset-panel">
                    <p class="mini-label">${escapeHtml(signal.label)}</p>
                    <p class="track-value">${signal.score}%</p>
                    <p class="body">${escapeHtml(signal.note)}</p>
                  </div>
                `,
              )
              .join('')}
          </div>
          <p class="body">${escapeHtml(atsResult.deepDive.intro)}</p>
          <p class="mini-label">Score breakdown</p>
          ${atsResult.deepDive.scoreSections
            .map(
              (section) => `
                <div class="numbered-item">
                  <p class="numbered-item__title">${escapeHtml(section.label)} · ${section.score}%</p>
                  <p class="body">${escapeHtml(section.whatDrivesIt)}</p>
                  <p class="body"><strong>Focus next:</strong> ${escapeHtml(section.focusNext)}</p>
                </div>
              `,
            )
            .join('')}
          <p class="mini-label">Resume section read</p>
          ${atsResult.deepDive.resumeSections
            .map(
              (section) => `
                <div class="numbered-item">
                  <p class="numbered-item__title">${escapeHtml(section.title)}${section.present ? '' : ' · Not detected'}</p>
                  <p class="body">${escapeHtml(section.read)}</p>
                  <p class="body"><strong>Suggestion:</strong> ${escapeHtml(section.suggestion)}</p>
                </div>
              `,
            )
            .join('')}
        `,
      );

      atsMarkup = sectionBlock(
        'ATS-Friendly Resume Draft',
        `
          <p class="body">Generated from your uploaded resume, premium rewrites, and posting keyword gaps.</p>
          <ul class="bullet-list">${atsResult.formattingNotes.map((note) => `<li>${escapeHtml(note)}</li>`).join('')}</ul>
          ${
            atsResult.keywordsAdded.length
              ? `<p class="body"><strong>Keywords to surface explicitly:</strong> ${escapeHtml(atsResult.keywordsAdded.join(', '))}</p>`
              : ''
          }
          <pre class="code-block">${escapeHtml(atsResult.atsResumeText)}</pre>
        `,
      );
    }
  }

  return `
    <section class="tab-page tab-page--rewrite">
      ${tabPageHeader('Rewrite Tab', title, description)}
      ${recruiterMarkup}
      ${sectionBlock('Rewrite Suggestions', renderRewriteEntries(visibleRewrites))}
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
    if (!items.length) {
      return '';
    }

    return `
      <div class="question-block">
        <p class="mini-label">${escapeHtml(title)}</p>
        <ol class="numbered-list">${items.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ol>
      </div>
    `;
  }

  const jdMarkup = sectionBlock(
    interviewPrep.chosenJd.explicitlyChosen ? 'Chosen Job Description' : 'Primary Posting',
    `
      <p class="body"><strong>${escapeHtml(interviewPrep.chosenJd.roleTitle || interviewPrep.chosenJd.postingLabel)}</strong></p>
      <pre class="code-block">${escapeHtml(interviewPrep.chosenJd.preview)}</pre>
    `,
  );

  const pathsMarkup = sectionBlock(
    'Interview Paths',
    `
      <p class="body">Rehearse both domain-depth and behavioral questions tailored to this role and your resume.</p>
      <div class="two-col">
        <div class="inset-panel">${renderQuestionList(interviewPrep.paths.primaryLabel, interviewPrep.paths.primaryQuestions)}</div>
        <div class="inset-panel">${renderQuestionList(interviewPrep.paths.secondaryLabel, interviewPrep.paths.secondaryQuestions)}</div>
      </div>
    `,
  );

  const toolPrepMarkup = interviewPrep.toolPrep.length
    ? sectionBlock(
        'Tools To Practice',
        `
          <p class="body">Skills and tools called out in this posting, with practical ways to brush up.</p>
          ${interviewPrep.toolPrep
            .map(
              (item) => `
                <div class="numbered-item">
                  <p class="numbered-item__title">${escapeHtml(item.tool)} · ${escapeHtml(item.statusLabel)}</p>
                  <ul class="bullet-list">${item.practiceIdeas.map((idea) => `<li>${escapeHtml(idea)}</li>`).join('')}</ul>
                </div>
              `,
            )
            .join('')}
        `,
      )
    : '';

  const askMarkup = sectionBlock(
    'Questions To Ask Them',
    `
      ${renderQuestionList('Based on this JD', interviewPrep.questionsToAsk.jdSpecific)}
      ${renderQuestionList('Good general questions', interviewPrep.questionsToAsk.general)}
    `,
  );

  const personalizedMarkup = sectionBlock(
    'Personalized For This Role + Your Resume',
    `
      ${renderQuestionList('Lead with these strengths', interviewPrep.personalized.strengths)}
      ${renderQuestionList('Gap-focused questions to rehearse', interviewPrep.personalized.gapQuestions)}
      ${renderQuestionList('Questions mapped to this JD', interviewPrep.personalized.jdSpecificQuestions)}
      ${renderQuestionList('Talking points from your report', interviewPrep.personalized.talkingPoints)}
    `,
  );

  return `
    <section class="tab-page tab-page--interview">
      ${tabPageHeader('Interview Prep Tab', 'Interview preparation', 'JD-personalized interview paths from the Interview Prep tab.')}
      ${jdMarkup}
      ${toolPrepMarkup}
      ${pathsMarkup}
      ${askMarkup}
      ${personalizedMarkup}
    </section>
  `;
}

const PDF_STYLES = `
  @page { size: letter; margin: 0.55in; }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    color: #1d2a26;
    font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
    font-size: 9.5pt;
    line-height: 1.5;
    background: #f0ece3;
  }

  /* ── Cover / document header ── */
  .doc-header {
    margin-bottom: 20px;
    padding: 22px 20px 18px;
    border: 1px solid rgba(29, 42, 38, 0.18);
    background: #fffdf9;
    text-align: center;
  }
  .doc-header h1 {
    margin: 0 0 14px;
    font-family: Georgia, 'Times New Roman', serif;
    font-size: 26pt;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #1d2a26;
  }
  .meta-grid {
    display: table;
    width: 100%;
    border: 1px solid rgba(29, 42, 38, 0.18);
    border-collapse: collapse;
    margin-top: 4px;
  }
  .meta-grid__row {
    display: table-row;
  }
  .meta-grid__cell {
    display: table-cell;
    width: 50%;
    padding: 8px 12px;
    border: 1px solid rgba(29, 42, 38, 0.14);
    vertical-align: top;
    background: #fffdf9;
  }
  .meta-grid__cell--full {
    width: 100%;
  }
  .meta-label {
    margin: 0 0 3px;
    font-size: 7pt;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #5e6a66;
    font-weight: 600;
  }
  .meta-value {
    margin: 0;
    font-size: 9.5pt;
    color: #1d2a26;
  }

  /* ── Tab pages ── */
  .tab-page {
    page-break-before: always;
    break-before: page;
  }
  .tab-page--overview {
    page-break-before: auto;
    break-before: auto;
  }

  /* ── Section blocks (template style) ── */
  .content-block {
    margin-top: 14px;
    page-break-inside: avoid;
    break-inside: avoid;
  }
  .content-block--break {
    page-break-before: always;
    break-before: page;
  }
  .section-head {
    margin: 0;
    padding: 7px 12px;
    background: #5d7767;
    color: #fffdf9;
    font-size: 8pt;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
  }
  .section-body {
    padding: 12px 14px;
    border: 1px solid rgba(29, 42, 38, 0.18);
    border-top: none;
    background: #fffdf9;
  }
  .block-title {
    margin: 0 0 6px;
    font-family: Georgia, 'Times New Roman', serif;
    font-size: 13pt;
    font-weight: 600;
    color: #1d2a26;
  }
  .block-lede {
    margin: 0;
    color: #5e6a66;
    font-size: 9pt;
  }
  .mini-label {
    margin: 10px 0 4px;
    font-size: 7pt;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #5e6a66;
    font-weight: 600;
  }
  .mini-label:first-child { margin-top: 0; }
  .body, p.body {
    margin: 6px 0 0;
    line-height: 1.55;
    color: #1d2a26;
  }
  .role-primary { font-size: 11pt; }

  /* ── Scores: big numbers, no boxes ── */
  .score-row {
    display: table;
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
  }
  .score-item {
    display: table-cell;
    width: 33.33%;
    padding: 6px 14px 4px 0;
    vertical-align: top;
    text-align: left;
    border-right: 1px solid rgba(29, 42, 38, 0.1);
  }
  .score-item:last-child {
    border-right: none;
    padding-right: 0;
    padding-left: 14px;
  }
  .score-item--accent {
    padding-left: 14px;
    padding-right: 14px;
  }
  .score-number {
    margin: 0;
    font-family: Georgia, 'Times New Roman', serif;
    font-size: 28pt;
    font-weight: 700;
    line-height: 1;
    color: #1d2a26;
    letter-spacing: -0.02em;
  }
  .score-number--secondary {
    margin-top: 2px;
    font-size: 18pt;
    color: #5d7767;
  }
  .score-number--inline {
    display: inline;
    font-size: 32pt;
    margin-right: 10px;
  }
  .score-label {
    margin: 4px 0 0;
    font-size: 7.5pt;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #5e6a66;
    font-weight: 600;
  }
  .score-caption {
    margin: 3px 0 0;
    font-size: 8pt;
    color: #7d9587;
    line-height: 1.35;
  }
  .score-inline {
    margin-bottom: 8px;
  }
  .score-inline-label {
    font-size: 10pt;
    font-weight: 600;
    color: #5d7767;
    vertical-align: super;
  }
  .track-value {
    margin: 0;
    font-family: Georgia, 'Times New Roman', serif;
    font-size: 16pt;
    font-weight: 700;
    color: #1d2a26;
  }

  /* ── Two-column layout ── */
  .two-col {
    display: table;
    width: 100%;
    border-collapse: separate;
    border-spacing: 10px 0;
    margin-top: 8px;
  }
  .two-col--legend { border-spacing: 8px 0; margin-top: 10px; }
  .two-col > .inset-panel {
    display: table-cell;
    width: 50%;
    vertical-align: top;
  }

  /* ── Inset panels ── */
  .inset-panel {
    padding: 10px 12px;
    border: 1px solid rgba(29, 42, 38, 0.12);
    background: #f5f2eb;
  }

  /* ── Lists ── */
  .tag-list, .bullet-list, .numbered-list, ul, ol {
    margin: 8px 0 0;
    padding-left: 18px;
  }
  .tag-list { list-style: disc; }
  .numbered-list { list-style: decimal; }
  li { margin-bottom: 6px; }

  .numbered-item {
    margin-top: 10px;
    padding-top: 10px;
    border-top: 1px solid rgba(29, 42, 38, 0.1);
  }
  .numbered-item:first-child {
    margin-top: 0;
    padding-top: 0;
    border-top: none;
  }
  .numbered-item__title {
    margin: 0 0 4px;
    font-weight: 700;
    font-size: 9.5pt;
    color: #1d2a26;
  }
  .numbered-item__title span {
    font-weight: 400;
    color: #5e6a66;
    font-size: 8.5pt;
  }

  /* ── Chips ── */
  .chip {
    display: inline-block;
    margin-right: 6px;
    padding: 1px 6px;
    border: 1px solid rgba(29, 42, 38, 0.15);
    font-size: 7pt;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    font-weight: 600;
    vertical-align: middle;
  }
  .chip--current { background: #f0ebe2; color: #554c3f; }
  .chip--updated { background: #e4f0e8; color: #2f5a43; border-color: #8eb79a; }
  .rewrite-why { color: #3b4f49; font-size: 9pt; }

  /* ── Code / pre blocks ── */
  .code-block, pre {
    margin: 8px 0 0;
    padding: 10px 12px;
    border: 1px solid rgba(29, 42, 38, 0.14);
    background: #f5f2eb;
    white-space: pre-wrap;
    word-break: break-word;
    font-family: 'Courier New', Courier, monospace;
    font-size: 8pt;
    line-height: 1.45;
    color: #1d2a26;
  }

  .question-block { margin-top: 10px; }
  .question-block:first-child { margin-top: 0; }

  .doc-footer {
    margin-top: 20px;
    padding-top: 10px;
    border-top: 1px solid rgba(29, 42, 38, 0.12);
    font-size: 7.5pt;
    color: #9aada8;
    text-align: center;
    letter-spacing: 0.06em;
  }
`;

function buildMetaGrid(input: ReportPdfInput): string {
  const humanStatus = formatPipelineStatus(input.status, input.stage);

  return `
    <div class="meta-grid">
      <div class="meta-grid__row">
        <div class="meta-grid__cell">
          <p class="meta-label">Report ID</p>
          <p class="meta-value">${escapeHtml(input.jobId)}</p>
        </div>
        <div class="meta-grid__cell">
          <p class="meta-label">Report Tier</p>
          <p class="meta-value">${escapeHtml(input.access.report_tier)}</p>
        </div>
      </div>
      <div class="meta-grid__row">
        <div class="meta-grid__cell">
          <p class="meta-label">Status</p>
          <p class="meta-value">${escapeHtml(humanStatus)}</p>
        </div>
        <div class="meta-grid__cell">
          <p class="meta-label">Generated</p>
          <p class="meta-value">${escapeHtml(new Date().toLocaleDateString(undefined, { year: 'numeric', month: 'long', day: 'numeric' }))}</p>
        </div>
      </div>
      <div class="meta-grid__row">
        <div class="meta-grid__cell meta-grid__cell--full">
          <p class="meta-label">Contents</p>
          <p class="meta-value">Merged tab content from your Revue report workflow — Overview and all unlocked tabs for your tier.</p>
        </div>
      </div>
    </div>
  `;
}

export function buildMergedReportPdfHtml(input: ReportPdfInput): string {
  const tabSections = [
    buildOverviewTab(input),
    buildTargetRoleTab(input),
    buildRewriteTab(input),
    buildInterviewTab(input),
  ].filter(Boolean);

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
    ${buildMetaGrid(input)}
  </header>
  ${tabSections.join('')}
  <p class="doc-footer">Generated by Revue.ai</p>
</body>
</html>`;
}
