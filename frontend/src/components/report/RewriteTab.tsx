import { useMemo, useState } from 'react';
import { LockedSection } from '../LockedSection';
import type { PaidReportTier, ReportTier } from '../../types/credits';
import type { TabAccessLevel } from '../../types/report';
import type { RewriteWorkspaceContent } from '../../types/premiumSections';
import { buildAtsResumeResult } from '../../utils/atsResume';
import type { RecruiterDeepDive } from '../../utils/atsResume';
import { nextTierForFeature, upgradeCreditDelta } from '../../utils/reportUpgrade';

export type RewriteEntry = {
  key: string;
  before: string;
  after: string;
  why: string;
};

type RewriteTabProps = {
  accessLevel: TabAccessLevel;
  rewrites: RewriteEntry[];
  workspaceContent?: RewriteWorkspaceContent | null;
  currentTier: ReportTier;
  resumeText: string;
  matchedKeywords: string[];
  missingKeywords: string[];
  primaryRole: string | null;
  fitLabel: string;
  isGenerating?: boolean;
  onUpgrade: (tier: PaidReportTier) => void;
  upgrading?: boolean;
};

function RewriteWorkspace({ rewrites }: { rewrites: RewriteEntry[] }) {
  return (
    <div className="report-recommendation__group report-recommendation__group--spaced">
      {rewrites.map((parsed) => (
        <div key={parsed.key} className="report-recommendation__entry">
          <p className="report-recommendation__line">
            <span className="report-recommendation__tag">Current</span>
            <span className="report-recommendation__quote">{parsed.before}</span>
          </p>
          <p className="report-recommendation__line">
            <span className="report-recommendation__tag report-recommendation__tag--next">Updated</span>
            <span className="report-recommendation__quote report-recommendation__quote--after">{parsed.after}</span>
          </p>
          <p className="report-recommendation__why">Why this helps: {parsed.why}</p>
        </div>
      ))}
    </div>
  );
}

function formatScanScore(score: number | string | undefined): { value: string; suffix: string } {
  if (score === undefined || score === null || score === '') {
    return { value: '—', suffix: '' };
  }

  if (typeof score === 'number' && Number.isFinite(score)) {
    const rounded = Math.round(score);
    if (rounded >= 0 && rounded <= 100) {
      return { value: String(rounded), suffix: '%' };
    }
  }

  const normalized = String(score).trim();
  if (/^\d+$/.test(normalized)) {
    const numeric = Number(normalized);
    if (numeric >= 0 && numeric <= 100) {
      return { value: normalized, suffix: '%' };
    }
  }

  if (normalized.includes('/') || normalized.includes('%') || /^[A-F][+-]?$/i.test(normalized)) {
    return { value: normalized, suffix: '' };
  }

  if (/^\d+(\.\d+)?$/.test(normalized)) {
    return { value: normalized, suffix: '%' };
  }

  return { value: normalized, suffix: '' };
}

function ScoreValue({ score }: { score: number | string | undefined }) {
  const formatted = formatScanScore(score);
  return (
    <>
      {formatted.value}
      {formatted.suffix ? <span className="report-recruiter-glance__score-suffix">{formatted.suffix}</span> : null}
    </>
  );
}

function RecruiterDeepDivePanel({ deepDive }: { deepDive: RecruiterDeepDive }) {
  return (
    <div className="report-recruiter-deep-dive">
      <p className="report-recruiter-deep-dive__intro">{deepDive.intro}</p>

      <section className="report-recruiter-deep-dive__group">
        <p className="report-recruiter-deep-dive__group-title">Score breakdown</p>
        <div className="report-recruiter-deep-dive__score-grid">
          {deepDive.scoreSections.map((section) => (
            <article key={section.label} className="report-recruiter-deep-dive__score-card">
              <div className="report-recruiter-deep-dive__score-head">
                <span>{section.label}</span>
                <strong>
                  <ScoreValue score={section.score} />
                </strong>
              </div>
              <p className="report-recruiter-deep-dive__copy">{section.whatDrivesIt}</p>
              <p className="report-recruiter-deep-dive__focus">
                <strong>Focus next:</strong> {section.focusNext}
              </p>
            </article>
          ))}
        </div>
      </section>

      <section className="report-recruiter-deep-dive__group">
        <p className="report-recruiter-deep-dive__group-title">Resume section read</p>
        <div className="report-recruiter-deep-dive__sections">
          {deepDive.resumeSections.map((section) => (
            <article key={section.title} className="report-recruiter-deep-dive__section">
              <div className="report-recruiter-deep-dive__section-head">
                <p className="report-recruiter-deep-dive__section-title">{section.title}</p>
                {!section.present ? (
                  <span className="report-recruiter-deep-dive__missing">Not detected</span>
                ) : null}
              </div>
              <p className="report-recruiter-deep-dive__copy">{section.read}</p>
              <p className="report-recruiter-deep-dive__focus">
                <strong>Suggestion:</strong> {section.suggestion}
              </p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}

function RecruiterGlanceSection({
  resumeText,
  rewrites,
  matchedKeywords,
  missingKeywords,
  primaryRole,
  fitLabel,
  workspaceContent,
}: {
  resumeText: string;
  rewrites: RewriteEntry[];
  matchedKeywords: string[];
  missingKeywords: string[];
  primaryRole: string | null;
  fitLabel: string;
  workspaceContent?: RewriteWorkspaceContent | null;
}) {
  const [showDeepDive, setShowDeepDive] = useState(false);
  const premiumGlance = workspaceContent?.recruiter_glance;
  const atsResult = useMemo(
    () =>
      buildAtsResumeResult({
        resumeText,
        rewrites,
        matchedKeywords,
        missingKeywords,
        primaryRole,
        fitLabel,
      }),
    [resumeText, rewrites, matchedKeywords, missingKeywords, primaryRole, fitLabel],
  );

  const glance = premiumGlance
    ? {
        overall: premiumGlance.overall,
        label: premiumGlance.label,
        headline: premiumGlance.headline,
        signals: premiumGlance.signals || [],
      }
    : atsResult?.glance;

  const deepDive = atsResult?.deepDive;

  if (!glance) {
    return null;
  }

  return (
    <section className="report-tab-tile report-recruiter-tile">
      <p className="report-tab-tile__title">Resume scan review</p>
      <div className="report-recruiter-glance report-recruiter-glance--flat">
        <div className="report-recruiter-glance__score">
          <strong>
            <ScoreValue score={glance.overall} />
          </strong>
          <span>{glance.label}</span>
        </div>
        <p className="report-recruiter-glance__headline">{glance.headline}</p>
        <div className="report-recruiter-glance__signals report-recruiter-glance__signals--list">
          {glance.signals.map((signal) => (
            <article key={signal.label} className="report-recruiter-glance__signal">
              <div className="report-recruiter-glance__signal-top">
                <span>{signal.label}</span>
                <strong>
                  <ScoreValue score={signal.score} />
                </strong>
              </div>
              <p>{signal.note}</p>
            </article>
          ))}
        </div>
      </div>
      {deepDive ? (
        <>
          <button
            type="button"
            className="button button--ghost report-recruiter-glance__toggle"
            aria-expanded={showDeepDive}
            onClick={() => setShowDeepDive((value) => !value)}
          >
            {showDeepDive ? 'Hide deeper read' : 'Show deeper read'}
          </button>
          {showDeepDive ? (
            <RecruiterDeepDivePanel deepDive={deepDive} />
          ) : null}
        </>
      ) : null}
    </section>
  );
}

function AtsResumeSection({
  resumeText,
  rewrites,
  matchedKeywords,
  missingKeywords,
  primaryRole,
  fitLabel,
  workspaceContent,
}: {
  resumeText: string;
  rewrites: RewriteEntry[];
  matchedKeywords: string[];
  missingKeywords: string[];
  primaryRole: string | null;
  fitLabel: string;
  workspaceContent?: RewriteWorkspaceContent | null;
}) {
  const atsResult = useMemo(
    () =>
      buildAtsResumeResult({
        resumeText,
        rewrites,
        matchedKeywords,
        missingKeywords,
        primaryRole,
        fitLabel,
      }),
    [resumeText, rewrites, matchedKeywords, missingKeywords, primaryRole, fitLabel],
  );

  if (workspaceContent?.ats_resume_text) {
    return (
      <section className="report-tab-tile">
        <p className="report-tab-tile__title">ATS-friendly resume draft</p>
        <p className="report-tab-tile__body">
          Generated from your uploaded resume, premium rewrites, and posting keyword gaps. Copy this into a plain-text or
          DOCX template for ATS submission.
        </p>
        <ul className="report-ats-notes">
          {(workspaceContent.formatting_notes || []).map((note) => (
            <li key={note}>{note}</li>
          ))}
        </ul>
        {workspaceContent.keywords_added?.length ? (
          <p className="report-ats-keywords">
            <strong>Keywords to surface explicitly:</strong> {workspaceContent.keywords_added.join(', ')}
          </p>
        ) : null}
        <pre className="report-ats-resume">{workspaceContent.ats_resume_text}</pre>
      </section>
    );
  }

  if (!atsResult) {
    return (
      <section className="report-tab-tile">
        <p className="report-tab-tile__title">ATS-friendly resume draft</p>
        <p className="report-tab-tile__body">Upload resume text is required to generate an ATS-friendly draft.</p>
      </section>
    );
  }

  return (
    <section className="report-tab-tile">
      <p className="report-tab-tile__title">ATS-friendly resume draft</p>
      <p className="report-tab-tile__body">
        Generated from your uploaded resume, premium rewrites, and posting keyword gaps. Copy this into a plain-text or
        DOCX template for ATS submission.
      </p>
      <ul className="report-ats-notes">
        {atsResult.formattingNotes.map((note) => (
          <li key={note}>{note}</li>
        ))}
      </ul>
      {atsResult.keywordsAdded.length ? (
        <p className="report-ats-keywords">
          <strong>Keywords to surface explicitly:</strong> {atsResult.keywordsAdded.join(', ')}
        </p>
      ) : null}
      <pre className="report-ats-resume">{atsResult.atsResumeText}</pre>
    </section>
  );
}

const SAMPLE_REWRITE: RewriteEntry = {
  key: 'preview',
  before: 'Built dashboards and reports for stakeholders across multiple business units.',
  after:
    'Built SQL-backed dashboards in Looker for 4 business units, improving forecast accuracy by 18% and reducing manual reporting time by 6 hours/week.',
  why: 'Adds posting-aligned tools, scope, and measurable impact recruiters can scan quickly.',
};

export function RewriteTab({
  accessLevel,
  rewrites,
  workspaceContent,
  currentTier,
  resumeText,
  matchedKeywords,
  missingKeywords,
  primaryRole,
  fitLabel,
  isGenerating = false,
  onUpgrade,
  upgrading = false,
}: RewriteTabProps) {
  const unlockTier = nextTierForFeature(currentTier, 'rewrite');
  const previewRewrites = rewrites.length ? rewrites : [SAMPLE_REWRITE];

  if (accessLevel === 'teaser' || accessLevel === 'none') {
    return (
      <article className="report-card report-card--bold report-tab-panel">
        <p className="eyebrow report-card__label">Rewrite</p>
        <h2 className="report-card__title">Resume rewrite workspace</h2>
        <p className="report-card__body report-card__body--lede">
          Get before/after bullet rewrites, recruiter scoring, and an ATS-friendly resume draft grounded in your upload.
        </p>
        <LockedSection
          title="Quick-win rewrite tip"
          description="Unlock one actionable rewrite grounded in your resume text and the top missing keywords from your postings."
          unlockTier={unlockTier}
          creditCost={upgradeCreditDelta(currentTier, unlockTier)}
          onUpgrade={onUpgrade}
          upgrading={upgrading}
        />
      </article>
    );
  }

  if (!previewRewrites.length) {
    return (
      <article className="report-card report-card--bold report-tab-panel">
        <p className="eyebrow report-card__label">Rewrite</p>
        <h2 className="report-card__title">No rewrite suggestions yet</h2>
        <p className="report-card__body">
          {isGenerating ? 'Generating your rewrite guidance...' : 'We could not generate rewrite pairs for this report.'}
        </p>
      </article>
    );
  }

  const visibleRewrites = accessLevel === 'one_tip' ? previewRewrites.slice(0, 1) : previewRewrites;
  const isFull = accessLevel === 'full';

  return (
    <article className="report-card report-card--bold report-tab-panel">
      <p className="eyebrow report-card__label">Rewrite</p>
      <h2 className="report-card__title">
        {accessLevel === 'one_tip' ? 'Quick-win rewrite tip' : 'Full rewrite workspace'}
      </h2>
      {isGenerating ? (
        <p className="report-card__body report-card__body--lede">Generating premium rewrite content for this tier...</p>
      ) : null}
      <p className="report-card__body report-card__body--lede">
        {accessLevel === 'one_tip'
          ? 'One grounded rewrite to strengthen alignment fast. Upgrade to Premium for resume scoring, every rewrite, and an ATS draft.'
          : 'Start with a quick scan of how your resume reads at a glance, then apply rewrites and export an ATS-friendly draft.'}
      </p>

      <div className="report-tab-body">
        {isFull ? (
          <RecruiterGlanceSection
            resumeText={resumeText}
            rewrites={visibleRewrites}
            matchedKeywords={matchedKeywords}
            missingKeywords={missingKeywords}
            primaryRole={primaryRole}
            fitLabel={fitLabel}
            workspaceContent={workspaceContent}
          />
        ) : null}

        <section className="report-tab-tile">
          <p className="report-tab-tile__title">Rewrite suggestions</p>
          <RewriteWorkspace rewrites={visibleRewrites} />
        </section>

        {isFull ? (
          <AtsResumeSection
            resumeText={resumeText}
            rewrites={visibleRewrites}
            matchedKeywords={matchedKeywords}
            missingKeywords={missingKeywords}
            primaryRole={primaryRole}
            fitLabel={fitLabel}
            workspaceContent={workspaceContent}
          />
        ) : null}
      </div>

      {accessLevel === 'one_tip' ? (
        <div className="report-tab-panel__inline-upgrade">
          <p>Want resume scoring, every rewrite, and an ATS-friendly resume draft?</p>
          <button
            type="button"
            className="button button--secondary"
            disabled={upgrading}
            onClick={() => onUpgrade('premium')}
          >
            Upgrade to Premium · +{upgradeCreditDelta(currentTier, 'premium')} credits
          </button>
        </div>
      ) : null}
    </article>
  );
}
