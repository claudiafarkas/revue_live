import { LockedSection } from '../LockedSection';
import type { PaidReportTier, ReportTier } from '../../types/credits';
import type { TabAccessLevel } from '../../types/report';
import type { TargetRoleDeepDiveContent, TargetRoleSnapshotContent } from '../../types/premiumSections';
import { nextTierForFeature, upgradeCreditDelta } from '../../utils/reportUpgrade';

export type RoleGuidance = {
  primaryRole: string | null;
  currentResumeRead: string;
  betterFitRoles: string[];
  pivotSummary: string;
  pivotTips: string[];
};

type TargetRoleTabProps = {
  accessLevel: TabAccessLevel;
  roleGuidance: RoleGuidance | null;
  snapshotContent?: TargetRoleSnapshotContent | null;
  deepDiveContent?: TargetRoleDeepDiveContent | null;
  currentTier: ReportTier;
  missingKeywords: string[];
  fitLabel: string;
  isGenerating?: boolean;
  onUpgrade: (tier: PaidReportTier) => void;
  upgrading?: boolean;
};

function RoleSnapshot({
  roleGuidance,
  snapshotContent,
}: {
  roleGuidance: RoleGuidance;
  snapshotContent?: TargetRoleSnapshotContent | null;
}) {
  const topStrengths = snapshotContent?.top_strengths || [];
  const topGaps = snapshotContent?.top_gaps || [];
  const postingSimilarities = snapshotContent?.posting_similarities || [];

  return (
    <section className="report-role-guidance">
      <p className="report-role-guidance__eyebrow">Role snapshot</p>
      {roleGuidance.primaryRole ? (
        <>
          <p className="report-role-guidance__label">Identified role family</p>
          <p className="report-role-guidance__primary">
            <strong>{roleGuidance.primaryRole}</strong>
          </p>
        </>
      ) : null}
      {snapshotContent?.target_posting_label ? (
        <p className="report-role-guidance__label">
          Target posting: <strong>{snapshotContent.target_posting_label}</strong>
          {typeof snapshotContent.target_posting_fit_score === 'number'
            ? ` · ${Math.round(snapshotContent.target_posting_fit_score * 100)}% similarity`
            : null}
        </p>
      ) : null}
      <p className="report-role-guidance__lead">{roleGuidance.currentResumeRead}</p>
      {snapshotContent?.snapshot_summary ? (
        <p className="report-role-guidance__lead">{snapshotContent.snapshot_summary}</p>
      ) : null}
      {roleGuidance.betterFitRoles.length ? (
        <>
          <p className="report-role-guidance__label">Top adjacent roles right now</p>
          <div className="report-role-guidance__roles">
            {roleGuidance.betterFitRoles.map((role) => (
              <span key={role} className="report-role-guidance__role">
                {role}
              </span>
            ))}
          </div>
        </>
      ) : null}
      {topStrengths.length || topGaps.length ? (
        <div className="report-role-guidance__signals">
          {topStrengths.length ? (
            <div>
              <p className="report-role-guidance__label">Top strengths</p>
              <div className="report-role-guidance__roles">
                {topStrengths.map((item) => (
                  <span key={item} className="report-role-guidance__role">
                    {item}
                  </span>
                ))}
              </div>
            </div>
          ) : null}
          {topGaps.length ? (
            <div>
              <p className="report-role-guidance__label">Top gaps</p>
              <div className="report-role-guidance__roles">
                {topGaps.map((item) => (
                  <span key={item} className="report-role-guidance__role">
                    {item}
                  </span>
                ))}
              </div>
            </div>
          ) : null}
        </div>
      ) : null}
      {postingSimilarities.length ? (
        <div className="report-posting-similarities">
          <p className="report-role-guidance__label">Posting similarity scores</p>
          <ul className="report-posting-similarities__list">
            {postingSimilarities.map((score, index) => (
              <li key={`posting-sim-${index}`}>
                Posting {index + 1}: {Math.round(score * 100)}%
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </section>
  );
}

function PremiumTargetRoleDeepDive({
  roleGuidance,
  deepDiveContent,
  snapshotContent,
}: {
  roleGuidance: RoleGuidance;
  deepDiveContent: TargetRoleDeepDiveContent;
  snapshotContent?: TargetRoleSnapshotContent | null;
}) {
  const pivotPlan = deepDiveContent.pivot_plan || [];
  const tailoredTips = deepDiveContent.tailored_tips || [];
  const positioningStatement =
    deepDiveContent.positioning_statement ||
    'Premium positioning guidance will appear here once generation completes.';

  return (
    <div className="report-tab-body report-premium-target-role">
      <section className="report-tab-section report-tab-section--first">
        <RoleSnapshot roleGuidance={roleGuidance} snapshotContent={snapshotContent} />
      </section>

      <section className="report-tab-section">
        <h3 className="report-tab-section__title">Positioning narrative</h3>
        <p className="report-tab-section__body">{positioningStatement}</p>
      </section>

      {pivotPlan.length ? (
        <section className="report-tab-section">
          <h3 className="report-tab-section__title">4-week pivot plan</h3>
          <div className="report-pivot-plan">
            {pivotPlan.map((milestone) => (
              <article key={milestone.phase} className="report-pivot-plan__card">
                <div className="report-pivot-plan__header">
                  <strong>{milestone.phase}</strong>
                  <span>{milestone.timeframe}</span>
                </div>
                <p className="report-pivot-plan__focus">{milestone.focus}</p>
                <ul>
                  {milestone.actions.map((action) => (
                    <li key={action}>{action}</li>
                  ))}
                </ul>
              </article>
            ))}
          </div>
        </section>
      ) : null}

      {tailoredTips.length ? (
        <section className="report-tab-section">
          <h3 className="report-tab-section__title">Tailored tips</h3>
          <div className="report-tailored-tips">
            {tailoredTips.map((item) => (
              <article key={`${item.area}-${item.tip}`} className="report-tailored-tips__card">
                <p className="report-tailored-tips__area">{item.area}</p>
                <p className="report-tailored-tips__tip">{item.tip}</p>
                <p className="report-tailored-tips__prompt">
                  <strong>Proof prompt:</strong> {item.evidence_prompt}
                </p>
              </article>
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}

function TargetRolePreview({ roleGuidance }: { roleGuidance: RoleGuidance | null }) {
  const previewGuidance: RoleGuidance = roleGuidance || {
    primaryRole: 'Data Analyst',
    currentResumeRead:
      'Your resume currently reads most clearly as a data-focused profile with strong analytics and stakeholder communication signals.',
    betterFitRoles: ['Analytics Engineer', 'Business Intelligence Analyst', 'Product Analyst'],
    pivotSummary: 'Deep-dive guidance maps your experience to target role families with tailored pivot steps.',
    pivotTips: [
      'Reframe your summary around the role family you want and the business outcomes you drive.',
      'Add one evidence-backed bullet per missing requirement with tool, scope, and measurable impact.',
    ],
  };

  return (
    <PremiumTargetRoleDeepDive
      roleGuidance={previewGuidance}
      deepDiveContent={{
        positioning_statement:
          'Your resume already signals a data-focused profile. Premium deep-dive guidance maps experience to target role families with a sequenced pivot plan.',
        pivot_plan: [
          {
            phase: 'Reposition',
            timeframe: 'Week 1',
            focus: 'Make your target role legible in a quick recruiter scan.',
            actions: previewGuidance.pivotTips,
          },
        ],
        tailored_tips: previewGuidance.pivotTips.map((tip, index) => ({
          area: `Pivot move ${index + 1}`,
          tip,
          evidence_prompt: 'Add a bullet that proves this change with a metric or scope detail.',
        })),
      }}
      snapshotContent={{
        target_posting_label: 'Posting 1',
        top_gaps: ['SQL', 'stakeholder reporting', 'dashboards'],
      }}
    />
  );
}

export function TargetRoleTab({
  accessLevel,
  roleGuidance,
  snapshotContent,
  deepDiveContent,
  currentTier,
  missingKeywords,
  fitLabel,
  isGenerating = false,
  onUpgrade,
  upgrading = false,
}: TargetRoleTabProps) {
  const unlockTier = nextTierForFeature(currentTier, 'target_role');

  if (accessLevel === 'teaser' || accessLevel === 'none') {
    return (
      <article className="report-card report-card--bold report-tab-panel">
        <p className="eyebrow report-card__label">Target Role</p>
        <h2 className="report-card__title">Where this resume fits today</h2>
        <p className="report-card__body report-card__body--lede">
          See how recruiters read your profile, which adjacent roles match now, and how to pivot toward your target family.
        </p>
        <LockedSection
          title="Target role deep-dive"
          description="Unlock a 4-week pivot plan, tailored tips, and premium positioning guidance beyond the Overview conclusion."
          unlockTier={unlockTier}
          creditCost={upgradeCreditDelta(currentTier, unlockTier)}
          onUpgrade={onUpgrade}
          upgrading={upgrading}
        >
          <TargetRolePreview roleGuidance={roleGuidance} />
        </LockedSection>
      </article>
    );
  }

  if (!roleGuidance) {
    return (
      <article className="report-card report-card--bold report-tab-panel">
        <p className="eyebrow report-card__label">Target Role</p>
        <h2 className="report-card__title">Role positioning unavailable</h2>
        <p className="report-card__body">
          {isGenerating
            ? 'Generating your target role snapshot...'
            : 'We could not infer role guidance for this report yet.'}
        </p>
      </article>
    );
  }

  return (
    <article className="report-card report-card--bold report-tab-panel">
      <p className="eyebrow report-card__label">Target Role</p>
      <h2 className="report-card__title">
        {accessLevel === 'snapshot' ? 'Target role snapshot' : 'Target role deep-dive'}
      </h2>
      {isGenerating ? (
        <p className="report-card__body report-card__body--lede">Generating premium guidance for this tier...</p>
      ) : null}
      {accessLevel === 'snapshot' ? (
        <>
          <p className="report-card__body report-card__body--lede">
            A quick read on your current role family and adjacent matches. Upgrade to Premium for the full pivot plan and tailored tips.
          </p>
          <div className="report-tab-body">
            <section className="report-tab-section report-tab-section--first">
              <RoleSnapshot roleGuidance={roleGuidance} snapshotContent={snapshotContent} />
            </section>
          </div>
          <div className="report-tab-panel__inline-upgrade">
            <p>Want the 4-week pivot plan and tailored tips?</p>
            <button
              type="button"
              className="button button--secondary"
              disabled={upgrading}
              onClick={() => onUpgrade('premium')}
            >
              Upgrade to Premium · +{upgradeCreditDelta(currentTier, 'premium')} credits
            </button>
          </div>
        </>
      ) : (
        <>
          <p className="report-card__body report-card__body--lede">
            Premium positioning goes beyond the Overview conclusion with a sequenced pivot plan and tailored proof prompts.
          </p>
          <PremiumTargetRoleDeepDive
            roleGuidance={roleGuidance}
            deepDiveContent={
              deepDiveContent || {
                positioning_statement: roleGuidance.pivotSummary,
              }
            }
            snapshotContent={snapshotContent}
          />
        </>
      )}
    </article>
  );
}
