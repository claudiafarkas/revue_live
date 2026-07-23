import { pricingPlans } from '../data/pricing';
import type { ReportTier } from '../types/credits';
import type { PaidReportTier } from '../types/credits';
import { upgradeCreditDelta } from '../utils/reportUpgrade';
import { ReportUpgradeButton } from './ReportUpgradeButton';

type ReportUpsellCardsProps = {
  currentTier: ReportTier;
  onUpgrade: (tier: PaidReportTier) => void;
  upgrading?: boolean;
};

export function ReportUpsellCards({ currentTier, onUpgrade, upgrading = false }: ReportUpsellCardsProps) {
  const showMid = currentTier === 'trial' || currentTier === 'basic';
  const showPremium = currentTier !== 'premium';

  if (!showMid && !showPremium) {
    return null;
  }

  const midPlan = pricingPlans.find((plan) => plan.name === 'Mid');
  const premiumPlan = pricingPlans.find((plan) => plan.name === 'Premium');

  return (
    <section className="report-upsell" aria-label="Upgrade options">
      <p className="eyebrow">Go deeper on this report</p>
      <h2 className="report-upsell__title">Unlock more from this Revue</h2>
      <p className="report-upsell__intro">
        Upgrade this report in place — pay only the credit difference and keep the same analysis.
      </p>
      <div className="report-upsell__grid">
        {showMid && midPlan ? (
          <article className={`report-upsell__card ${midPlan.cardClass}`}>
            <div className="account-plan-card__header">
              <p className="account-plan-card__badge account-plan-card__badge--full">{midPlan.badge}</p>
              <h3>{midPlan.name}</h3>
              <p className="account-plan-card__price">
                {midPlan.price}
                <span>{midPlan.cadence}</span>
              </p>
            </div>
            <ul className="account-plan-card__features">
              {midPlan.features.slice(0, 4).map((feature) => (
                <li key={feature}>{feature}</li>
              ))}
            </ul>
            <ReportUpgradeButton
              label={`Upgrade to ${midPlan.name}`}
              creditCost={upgradeCreditDelta(currentTier, 'mid')}
              targetTier="mid"
              onUpgrade={onUpgrade}
              disabled={upgrading}
              variant="primary"
            />
          </article>
        ) : null}
        {showPremium && premiumPlan ? (
          <article className={`report-upsell__card ${premiumPlan.cardClass}`}>
            <div className="account-plan-card__header">
              <p className="account-plan-card__badge account-plan-card__badge--full">{premiumPlan.badge}</p>
              <h3>{premiumPlan.name}</h3>
              <p className="account-plan-card__price">
                {premiumPlan.price}
                <span>{premiumPlan.cadence}</span>
              </p>
            </div>
            <ul className="account-plan-card__features">
              {premiumPlan.features.slice(0, 4).map((feature) => (
                <li key={feature}>{feature}</li>
              ))}
            </ul>
            <ReportUpgradeButton
              label={`Upgrade to ${premiumPlan.name}`}
              creditCost={upgradeCreditDelta(currentTier, 'premium')}
              targetTier="premium"
              onUpgrade={onUpgrade}
              disabled={upgrading}
              variant="primary"
            />
          </article>
        ) : null}
      </div>
    </section>
  );
}
