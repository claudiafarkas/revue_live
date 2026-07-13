import type { PaidReportTier } from '../types/credits';

type ReportUpgradeButtonProps = {
  label: string;
  creditCost: number;
  targetTier: PaidReportTier;
  onUpgrade: (tier: PaidReportTier) => void;
  disabled?: boolean;
  variant?: 'primary' | 'secondary';
};

export function ReportUpgradeButton({
  label,
  creditCost,
  targetTier,
  onUpgrade,
  disabled = false,
  variant = 'secondary',
}: ReportUpgradeButtonProps) {
  return (
    <button
      type="button"
      className={`button button--${variant} report-upgrade-button`}
      disabled={disabled}
      onClick={() => onUpgrade(targetTier)}
    >
      {label}
      <span className="report-upgrade-button__cost">
        +{creditCost} credit{creditCost === 1 ? '' : 's'}
      </span>
    </button>
  );
}
