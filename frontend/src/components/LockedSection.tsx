import type { ReactNode } from 'react';
import type { PaidReportTier } from '../types/credits';
import { TIER_PRICES } from '../data/pricing';

type LockedSectionProps = {
  title: string;
  description: string;
  unlockTier: PaidReportTier;
  creditCost: number;
  onUpgrade: (tier: PaidReportTier) => void;
  upgrading?: boolean;
  children: ReactNode;
};

const TIER_LABELS: Record<PaidReportTier, string> = {
  basic: 'Basic',
  mid: 'Mid',
  premium: 'Premium',
};

export function LockedSection({
  title,
  description,
  unlockTier,
  creditCost,
  onUpgrade,
  upgrading = false,
  children,
}: LockedSectionProps) {
  return (
    <div className="locked-section">
      <div className="locked-section__preview" aria-hidden="true">
        {children}
      </div>
      <div className="locked-section__overlay">
        <div className="locked-section__cta">
          <p className="eyebrow">Unlock with {TIER_LABELS[unlockTier]}</p>
          <h3>{title}</h3>
          <p>{description}</p>
          <button
            type="button"
            className="button button--primary"
            disabled={upgrading}
            onClick={() => onUpgrade(unlockTier)}
          >
            {upgrading
              ? 'Upgrading...'
              : `Unlock for ${creditCost} credit${creditCost === 1 ? '' : 's'} · ${TIER_PRICES[unlockTier]}`}
          </button>
        </div>
      </div>
    </div>
  );
}
