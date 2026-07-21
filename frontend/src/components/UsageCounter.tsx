import Link from 'next/link';
import type { UserCreditsResponse } from '../types/credits';

type UsageCounterProps = {
  credits: UserCreditsResponse | null;
  loading?: boolean;
  showUpgradeLink?: boolean;
  variant?: 'compact' | 'inline';
};

function formatUsageLabel(credits: UserCreditsResponse) {
  if (credits.is_admin) {
    return 'Admin · unlimited trial reports';
  }

  if (credits.free_reports_remaining > 0) {
    return `${credits.trial_reports_used}/${credits.trial_reports_included} free reports used`;
  }

  const balance = credits.credit_balance;
  return `${balance} credit${balance === 1 ? '' : 's'} available`;
}

export function UsageCounter({
  credits,
  loading = false,
  showUpgradeLink = false,
  variant = 'compact',
}: UsageCounterProps) {
  if (loading && !credits) {
    return <span className={`usage-counter usage-counter--${variant}`}>Loading usage...</span>;
  }

  if (!credits) {
    return null;
  }

  const onTrial = credits.is_admin || credits.free_reports_remaining > 0;
  const lowTrialCredits = !credits.is_admin && credits.free_reports_remaining <= 1;

  return (
    <div className={`usage-counter usage-counter--${variant}${lowTrialCredits ? ' usage-counter--warning' : ''}${credits.is_admin ? ' usage-counter--admin' : ''}`}>
      <span className="usage-counter__label">{formatUsageLabel(credits)}</span>
      {showUpgradeLink && onTrial && !credits.is_admin ? (
        <Link href="/account?tab=plans" className="usage-counter__upgrade">
          Upgrade
        </Link>
      ) : null}
      {showUpgradeLink && !onTrial && credits.credit_balance === 0 ? (
        <Link href="/account?tab=plans&buy=1" className="usage-counter__upgrade">
          Buy credits
        </Link>
      ) : null}
    </div>
  );
}
