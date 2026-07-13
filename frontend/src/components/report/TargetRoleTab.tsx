import { LockedSection } from '../LockedSection';
import type { PaidReportTier, ReportTier } from '../../types/credits';
import type { TabAccessLevel } from '../../types/report';
import { buildPremiumTargetRoleContent } from '../../utils/premiumTargetRole';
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
  missingKeywords: string[];
  fitLabel: string;
  onUpgrade: (tier: PaidReportTier) => void;
  upgrading?: boolean;
};

function RoleSnapshot({ roleGuidance }: { roleGuidance: RoleGuidance }) {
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
      <p className="report-role-guidance__lead">{roleGuidance.currentResumeRead}</p>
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
    </section>
  );
}

function PremiumTargetRoleDeepDive({
  roleGuidance,
  missingKeywords,
  fitLabel,
}: {
  roleGuidance: RoleGuidance;
  missingKeywords: string[];
  fitLabel: string;
}) {
  const premium = buildPremiumTargetRoleContent({ roleGuidance, missingKeywords, fitLabel });

  return (
    <div className="report-tab-body report-premium-target-role">
      <section className="report-tab-section report-tab-section--first">
        <RoleSnapshot roleGuidance={roleGuidance} />
      </section>

      <section className="report-tab-section">
        <h3 className="report-tab-section__title">Positioning narrative</h3>
        <p className="report-tab-section__body">{premium.positioningStatement}</p>
      </section>

      <section className="report-tab-section">
        <h3 className="report-tab-section__title">4-week pivot plan</h3>
        <div className="report-pivot-plan">
          {premium.pivotPlan.map((milestone) => (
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

      <section className="report-tab-section">
        <h3 className="report-tab-section__title">Tailored tips</h3>
        <div className="report-tailored-tips">
          {premium.tailoredTips.map((item) => (
            <article key={`${item.area}-${item.tip}`} className="report-tailored-tips__card">
              <p className="report-tailored-tips__area">{item.area}</p>
              <p className="report-tailored-tips__tip">{item.tip}</p>
              <p className="report-tailored-tips__prompt">
                <strong>Proof prompt:</strong> {item.evidencePrompt}
              </p>
            </article>
          ))}
        </div>
      </section>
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
      missingKeywords={['SQL', 'stakeholder reporting', 'dashboards']}
      fitLabel="MODERATE"
    />
  );
}

export function TargetRoleTab({
  accessLevel,
  roleGuidance,
  currentTier,
  missingKeywords,
  fitLabel,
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
        <>
          <p className="report-card__body report-card__body--lede">
            A quick read on your current role family and adjacent matches. Upgrade to Premium for the full pivot plan and tailored tips.
          </p>
          <div className="report-tab-body">
            <section className="report-tab-section report-tab-section--first">
              <RoleSnapshot roleGuidance={roleGuidance} />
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
            missingKeywords={missingKeywords}
            fitLabel={fitLabel}
          />
        </>
      )}
    </article>
  );
}
