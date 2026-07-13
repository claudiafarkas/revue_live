import { useMemo, useState } from 'react';
import { LockedSection } from '../LockedSection';
import type { PaidReportTier, ReportTier } from '../../types/credits';
import type { TabAccessLevel } from '../../types/report';
import { buildAtsResumeResult } from '../../utils/atsResume';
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
  currentTier: ReportTier;
  resumeText: string;
  matchedKeywords: string[];
  missingKeywords: string[];
  primaryRole: string | null;
  fitLabel: string;
  onUpgrade: (tier: PaidReportTier) => void;
  upgrading?: boolean;
};

function RewriteWorkspace({ rewrites }: { rewrites: RewriteEntry[] }) {
  return (
    <div className="report-recommendation__group">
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

function RecruiterReviewPanel({
  resumeText,
  rewrites,
  matchedKeywords,
  missingKeywords,
  primaryRole,
  fitLabel,
}: {
  resumeText: string;
  rewrites: RewriteEntry[];
  matchedKeywords: string[];
  missingKeywords: string[];
  primaryRole: string | null;
  fitLabel: string;
}) {
  const [showDeepDive, setShowDeepDive] = useState(false);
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

  if (!atsResult) {
    return (
      <section className="report-premium-block">
        <p className="report-premium-block__eyebrow">ATS-friendly resume</p>
        <p className="report-premium-block__body">Upload resume text is required to generate an ATS-friendly draft.</p>
      </section>
    );
  }

  return (
    <div className="report-premium-rewrite">
      <section className="report-premium-block">
        <p className="report-premium-block__eyebrow">Recruiter glance review</p>
        <div className="report-recruiter-glance">
          <div className="report-recruiter-glance__score">
            <strong>{atsResult.glance.overall}</strong>
            <span>{atsResult.glance.label}</span>
          </div>
          <p className="report-recruiter-glance__headline">{atsResult.glance.headline}</p>
          <div className="report-recruiter-glance__signals">
            {atsResult.glance.signals.map((signal) => (
              <article key={signal.label} className="report-recruiter-glance__signal">
                <div className="report-recruiter-glance__signal-top">
                  <span>{signal.label}</span>
                  <strong>{signal.score}</strong>
                </div>
                <p>{signal.note}</p>
              </article>
            ))}
          </div>
        </div>
        <button
          type="button"
          className="button button--ghost report-recruiter-glance__toggle"
          onClick={() => setShowDeepDive((value) => !value)}
        >
          {showDeepDive ? 'Hide deeper recruiter read' : 'Show deeper recruiter read'}
        </button>
        {showDeepDive ? (
          <div className="report-recruiter-deep-dive">
            <p>{atsResult.deepDive.summary}</p>
            {atsResult.deepDive.sections.map((section) => (
              <article key={section.title} className="report-recruiter-deep-dive__section">
                <h3>{section.title}</h3>
                <p>
                  <strong>Assessment:</strong> {section.assessment}
                </p>
                <p>
                  <strong>Fix:</strong> {section.fix}
                </p>
              </article>
            ))}
          </div>
        ) : null}
      </section>

      <section className="report-premium-block">
        <p className="report-premium-block__eyebrow">ATS-friendly resume draft</p>
        <p className="report-premium-block__body">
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
    </div>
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
  currentTier,
  resumeText,
  matchedKeywords,
  missingKeywords,
  primaryRole,
  fitLabel,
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
        >
          <RewriteWorkspace rewrites={previewRewrites.slice(0, 2)} />
        </LockedSection>
      </article>
    );
  }

  if (!previewRewrites.length) {
    return (
      <article className="report-card report-card--bold report-tab-panel">
        <p className="eyebrow report-card__label">Rewrite</p>
        <h2 className="report-card__title">No rewrite suggestions yet</h2>
        <p className="report-card__body">We could not generate rewrite pairs for this report.</p>
      </article>
    );
  }

  const visibleRewrites = accessLevel === 'one_tip' ? previewRewrites.slice(0, 1) : previewRewrites;

  return (
    <article className="report-card report-card--bold report-tab-panel">
      <p className="eyebrow report-card__label">Rewrite</p>
      <h2 className="report-card__title">
        {accessLevel === 'one_tip' ? 'Quick-win rewrite tip' : 'Full rewrite workspace'}
      </h2>
      <p className="report-card__body report-card__body--lede">
        {accessLevel === 'one_tip'
          ? 'One grounded rewrite to strengthen alignment fast. Upgrade to Premium for every rewrite, recruiter scoring, and an ATS draft.'
          : 'Every rewrite suggestion in one workspace, plus recruiter review and an ATS-friendly resume draft.'}
      </p>
      <RewriteWorkspace rewrites={visibleRewrites} />
      {accessLevel === 'full' ? (
        <RecruiterReviewPanel
          resumeText={resumeText}
          rewrites={visibleRewrites}
          matchedKeywords={matchedKeywords}
          missingKeywords={missingKeywords}
          primaryRole={primaryRole}
          fitLabel={fitLabel}
        />
      ) : null}
      {accessLevel === 'one_tip' ? (
        <div className="report-tab-panel__inline-upgrade">
          <p>Want every rewrite, recruiter scoring, and an ATS-friendly resume draft?</p>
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
