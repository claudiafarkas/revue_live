import { LockedSection } from '../LockedSection';
import type { PaidReportTier } from '../../types/credits';
import type { ReportTier } from '../../types/credits';
import type { TabAccessLevel } from '../../types/report';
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
  currentTier: ReportTier;
  onUpgrade: (tier: PaidReportTier) => void;
  upgrading?: boolean;
};

function RoleGuidanceContent({
  roleGuidance,
  variant,
}: {
  roleGuidance: RoleGuidance;
  variant: 'snapshot' | 'full';
}) {
  return (
    <section className="report-role-guidance">
      <p className="report-role-guidance__eyebrow">Role Positioning</p>
      {roleGuidance.primaryRole ? (
        <>
          <p className="report-role-guidance__label">Identified role family</p>
          <p className="report-role-guidance__primary">
            <strong>{roleGuidance.primaryRole}</strong>
          </p>
        </>
      ) : null}
      <p className="report-role-guidance__lead">{roleGuidance.currentResumeRead}</p>
      {roleGuidance.betterFitRoles.length ? (
        <>
          <p className="report-role-guidance__label">Top 3 adjacent roles right now</p>
          <div className="report-role-guidance__roles">
            {roleGuidance.betterFitRoles.map((role) => (
              <span key={role} className="report-role-guidance__role">
                {role}
              </span>
            ))}
          </div>
        </>
      ) : null}
      {variant === 'full' ? (
        <>
          <p className="report-role-guidance__summary">{roleGuidance.pivotSummary}</p>
          {roleGuidance.pivotTips.length ? (
            <ul className="report-role-guidance__tips">
              {roleGuidance.pivotTips.map((tip) => (
                <li key={tip}>{tip}</li>
              ))}
            </ul>
          ) : null}
        </>
      ) : null}
    </section>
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
      'Mirror posting language in your top three bullets to improve recruiter scan speed.',
    ],
  };

  return <RoleGuidanceContent roleGuidance={previewGuidance} variant="full" />;
}

export function TargetRoleTab({
  accessLevel,
  roleGuidance,
  currentTier,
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
          description="Unlock role family analysis, adjacent role matches, and a step-by-step pivot plan tailored to your resume."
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
        <p className="report-card__body">We could not infer role guidance for this report yet.</p>
      </article>
    );
  }

  return (
    <article className="report-card report-card--bold report-tab-panel">
      <p className="eyebrow report-card__label">Target Role</p>
      <h2 className="report-card__title">
        {accessLevel === 'snapshot' ? 'Target role snapshot' : 'Target role deep-dive'}
      </h2>
      {accessLevel === 'snapshot' ? (
        <p className="report-card__body report-card__body--lede">
          A quick read on your current role family and adjacent matches. Upgrade to Premium for the full pivot plan.
        </p>
      ) : (
        <p className="report-card__body report-card__body--lede">
          Full role positioning analysis based on your resume and selected postings.
        </p>
      )}
      <RoleGuidanceContent roleGuidance={roleGuidance} variant={accessLevel === 'full' ? 'full' : 'snapshot'} />
      {accessLevel === 'snapshot' ? (
        <div className="report-tab-panel__inline-upgrade">
          <p>Want the full pivot plan and tailored tips?</p>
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
