import { creditBundles, pricingComparisonRows, pricingPlans, SEQUENTIAL_UPGRADE_NOTE } from '../data/pricing';
import { CreditBreakdown } from './CreditBreakdown';

type PricingPlansPanelProps = {
  showSectionIntro?: boolean;
  showBundles?: boolean;
  className?: string;
  onBuyCredits?: () => void;
};

export function PricingPlansPanel({
  showSectionIntro = true,
  showBundles = true,
  className = '',
  onBuyCredits,
}: PricingPlansPanelProps) {
  return (
    <div className={className}>
      {showSectionIntro ? (
        <div className="section-intro">
          <p className="eyebrow">Pricing</p>
          <h2>Pay only when you need it</h2>
          <p className="lede">No subscriptions. Buy credits, spend them when you are ready.</p>
          <CreditBreakdown variant="panel" className="pricing-plans-panel__breakdown" />
        </div>
      ) : null}

      <div className="account-plan-grid">
        {pricingPlans.map((plan) => (
          <article key={plan.name} className={plan.cardClass} aria-label={`${plan.name} plan`}>
            <div className="account-plan-card__header">
              <p className="account-plan-card__badge account-plan-card__badge--full">{plan.badge}</p>
              <h3>{plan.name}</h3>
              <p className="account-plan-card__price">
                {plan.price}
                <span>{plan.cadence}</span>
              </p>
            </div>
            <ul className="account-plan-card__features">
              {plan.features.map((feature) => (
                <li key={`${plan.name}-${feature}`}>{feature}</li>
              ))}
            </ul>
            <p className="account-plan-card__note">{plan.note}</p>
            {onBuyCredits ? (
              <button type="button" className="button button--secondary account-plan-card__buy" onClick={onBuyCredits}>
                Buy credits
              </button>
            ) : null}
          </article>
        ))}
      </div>

      {showBundles ? (
        <div className="pricing-bundles-offer">
          <p className="pricing-bundles-offer__divider" aria-hidden="true">
            <span>or</span>
          </p>

          <div className="section-intro pricing-bundles-offer__intro">
            <p className="eyebrow">Credit bundles</p>
            <h2>Save when you are searching actively</h2>
            <p className="lede lede--full-span">
              Premium report packs with a clean discount curve — 3 reports at ~13% off, 5 reports at ~24% off the $9.99
              solo rate.
            </p>
          </div>

          <div className="bundle-grid bundle-grid--pricing">
            {creditBundles.map((bundle) => (
              <article key={bundle.name} className={bundle.cardClass} aria-label={`${bundle.name} bundle`}>
                <div className="account-plan-card__header account-plan-card__header--bundle">
                  <p className="account-plan-card__badge account-plan-card__badge--full">{bundle.badge}</p>
                  <h3>{bundle.name}</h3>
                  <p className="account-plan-card__price">{bundle.price}</p>
                </div>
                <p className="bundle-card__credits">{bundle.credits}</p>
                <p className="bundle-card__savings">{bundle.savings}</p>
                <p className="account-plan-card__note">{bundle.description}</p>
                {onBuyCredits ? (
                  <button type="button" className="button button--secondary account-plan-card__buy" onClick={onBuyCredits}>
                    Buy bundle
                  </button>
                ) : null}
              </article>
            ))}
          </div>
        </div>
      ) : null}

      <div className="pdf-download-callout" aria-label="PDF download benefit">
        <h3>Why PDF download beats browser print</h3>
        <p>
          Browser print breaks layout and cuts off sections. Mid and Premium include a formatted PDF — built for mentors,
          coaches, and your job search folder.
        </p>
      </div>

      <div className="pricing-table-wrap" aria-label="plan comparison">
        <table className="pricing-table">
          <thead>
            <tr>
              <th>Feature</th>
              <th>Trial</th>
              <th>Basic</th>
              <th>Mid</th>
              <th>Premium</th>
            </tr>
          </thead>
          <tbody>
            {pricingComparisonRows.map((row) => (
              <tr key={row.feature}>
                <td>{row.feature}</td>
                <td>{row.trial}</td>
                <td>{row.basic}</td>
                <td>{row.mid}</td>
                <td>{row.premium}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="premium-unlock-note">{SEQUENTIAL_UPGRADE_NOTE}</p>
    </div>
  );
};
