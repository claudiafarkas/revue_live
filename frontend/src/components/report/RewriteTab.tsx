import { LockedSection } from '../LockedSection';
import type { PaidReportTier, ReportTier } from '../../types/credits';
import type { TabAccessLevel } from '../../types/report';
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
          Get before/after bullet rewrites grounded in your uploaded resume and target posting gaps.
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
          ? 'One grounded rewrite to strengthen alignment fast. Upgrade to Premium for the full workspace.'
          : 'Before/after bullet rewrites grounded in your resume and posting gaps.'}
      </p>
      <RewriteWorkspace rewrites={visibleRewrites} />
      {accessLevel === 'one_tip' ? (
        <div className="report-tab-panel__inline-upgrade">
          <p>Want every rewrite suggestion in one workspace?</p>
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
