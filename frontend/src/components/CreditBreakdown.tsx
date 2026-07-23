import { TIER_CREDIT_COST } from '../types/credits';
import { TIER_PRICES } from '../data/pricing';

type CreditBreakdownProps = {
  variant?: 'inline' | 'panel';
  className?: string;
};

const BREAKDOWN_ROWS = [
  { tier: 'Basic' as const, credits: TIER_CREDIT_COST.basic, price: TIER_PRICES.basic },
  { tier: 'Mid' as const, credits: TIER_CREDIT_COST.mid, price: TIER_PRICES.mid },
  { tier: 'Premium' as const, credits: TIER_CREDIT_COST.premium, price: TIER_PRICES.premium },
];

export function CreditBreakdown({ variant = 'inline', className = '' }: CreditBreakdownProps) {
  if (variant === 'panel') {
    return (
      <div
        className={`credit-breakdown credit-breakdown--panel${className ? ` ${className}` : ''}`}
        aria-label="Credit pricing breakdown"
      >
        <p className="credit-breakdown__heading">Credits per report</p>
        <div className="credit-breakdown__table-wrap">
          <table className="credit-breakdown__table">
            <thead>
              <tr>
                <th scope="col">Tier</th>
                <th scope="col">Credits</th>
                <th scope="col">Price</th>
              </tr>
            </thead>
            <tbody>
              {BREAKDOWN_ROWS.map((row) => (
                <tr key={row.tier}>
                  <td>{row.tier}</td>
                  <td>
                    {row.credits} credit{row.credits === 1 ? '' : 's'}
                  </td>
                  <td>{row.price}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  return (
    <div
      className={`credit-breakdown credit-breakdown--inline${className ? ` ${className}` : ''}`}
      aria-label="Credit pricing breakdown"
    >
      <ul className="credit-breakdown__list">
        {BREAKDOWN_ROWS.map((row) => (
          <li key={row.tier} className="credit-breakdown__item">
            <span className="credit-breakdown__credits">
              {row.credits} credit{row.credits === 1 ? '' : 's'}
            </span>
            <span className="credit-breakdown__tier">{row.tier}</span>
            <span className="credit-breakdown__price">{row.price}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
