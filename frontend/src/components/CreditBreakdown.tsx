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
  return (
    <div
      className={`credit-breakdown credit-breakdown--${variant}${className ? ` ${className}` : ''}`}
      aria-label="Credit pricing breakdown"
    >
      {variant === 'panel' ? (
        <p className="credit-breakdown__heading">Credits per report</p>
      ) : null}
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
