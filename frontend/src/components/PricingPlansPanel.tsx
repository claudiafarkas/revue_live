import { creditBundles, pricingComparisonRows, pricingPlans } from '../data/pricing';

type PricingPlansPanelProps = {
  showSectionIntro?: boolean;
  showBundles?: boolean;
  className?: string;
};

export function PricingPlansPanel({
  showSectionIntro = true,
  showBundles = true,
  className = '',
}: PricingPlansPanelProps) {
  return (
    <div className={className}>
      {showSectionIntro ? (
        <div className="section-intro">
          <p className="eyebrow">Pricing</p>
          <h2>Pay only when you need it</h2>
          <p className="lede">No subscriptions. Buy credits, spend them when you are ready.</p>
        </div>
      ) : null}

      <div className="account-plan-grid">
        {pricingPlans.map((plan) => (
          <article key={plan.name} className={plan.cardClass} aria-label={`${plan.name} plan`}>
            <p className="account-plan-card__badge">{plan.badge}</p>
            <div className="account-plan-card__header">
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
          </article>
        ))}
      </div>

      <div className="pdf-download-callout" aria-label="PDF download benefit">
        <h3>Why PDF download beats browser print</h3>
        <p>
          Browser print breaks layout and cuts off sections. Basic and above include a formatted PDF — built for mentors,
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

      <p className="premium-unlock-note">
        <strong>Premium unlocks</strong> target role deep-dive, full rewrite workspace, and interview prep. Trial and
        Basic show blurred previews of those sections — upgrade when you are ready to apply, not before.
      </p>

      {showBundles ? (
        <>
          <div className="section-intro account-plans__bundles-intro">
            <p className="eyebrow">Credit bundles</p>
            <h2>Save when you are searching actively</h2>
            <p className="lede">Most job seekers need 5–10 reports during a search. Bundles lower the per-report cost.</p>
          </div>
          <div className="bundle-grid">
            {creditBundles.map((bundle) => (
              <article key={bundle.name} className="bundle-card">
                <h3>{bundle.name}</h3>
                <p className="bundle-card__credits">{bundle.credits}</p>
                <p className="bundle-card__price">{bundle.price}</p>
                <p className="bundle-card__description">{bundle.description}</p>
              </article>
            ))}
          </div>
        </>
      ) : null}
    </div>
  );
};
