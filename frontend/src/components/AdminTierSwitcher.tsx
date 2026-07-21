import Link from 'next/link';
import { useState } from 'react';
import { useCredits } from '../context/CreditsContext';
import { useRevue } from '../context/RevueContext';
import type { ReportTier } from '../types/credits';
import { PAID_TIER_OPTIONS, TIER_CREDIT_COST } from '../types/credits';
import { setAdminPreviewTier } from '../utils/adminTierPreview';

const TIER_OPTIONS: Array<{ tier: ReportTier; label: string; detail: string }> = [
  { tier: 'trial', label: 'Trial', detail: '3 postings max' },
  ...PAID_TIER_OPTIONS.map((option) => ({
    tier: option.tier,
    label: option.name,
    detail: `Up to ${option.postingMax} postings · ${option.creditCost} credit${option.creditCost === 1 ? '' : 's'}`,
  })),
];

function formatActiveTier(tier: ReportTier) {
  if (tier === 'trial') {
    return 'Trial';
  }

  const creditCost = TIER_CREDIT_COST[tier];
  const label = tier.charAt(0).toUpperCase() + tier.slice(1);
  const creditLabel = creditCost === 1 ? '1 credit' : `${creditCost} credits`;
  return `${label} — ${creditLabel}`;
}

export function AdminTierSwitcher() {
  const { credits, startWorkflow } = useCredits();
  const { workflowTier, workflowValidated, postingMax, setWorkflowStart } = useRevue();
  const [loadingTier, setLoadingTier] = useState<ReportTier | null>(null);
  const [error, setError] = useState('');

  if (!credits?.is_admin) {
    return null;
  }

  async function handleSelectTier(tier: ReportTier) {
    setLoadingTier(tier);
    setError('');

    try {
      const response = await startWorkflow(tier);
      setWorkflowStart(response);
      setAdminPreviewTier(tier);
    } catch (tierError) {
      const message = tierError instanceof Error ? tierError.message : 'Unable to switch preview tier.';
      setError(message);
    } finally {
      setLoadingTier(null);
    }
  }

  return (
    <section className="admin-tier-switcher" aria-label="Admin tier preview">
      <div className="admin-tier-switcher__header">
        <p className="eyebrow">Admin tools</p>
        <h3>Preview workflow tier</h3>
        <p className="admin-tier-switcher__intro">
          Switch tiers to validate postings limits, badges, and Premium-only UI. Credits are not consumed for admin accounts.
        </p>
      </div>

      <div className="admin-tier-switcher__options" role="group" aria-label="Select preview tier">
        {TIER_OPTIONS.map((option) => {
          const isActive = workflowValidated && workflowTier === option.tier;
          const isLoading = loadingTier === option.tier;

          return (
            <button
              key={option.tier}
              type="button"
              className={
                isActive
                  ? 'admin-tier-switcher__option admin-tier-switcher__option--active'
                  : 'admin-tier-switcher__option'
              }
              disabled={Boolean(loadingTier)}
              aria-pressed={isActive}
              onClick={() => {
                void handleSelectTier(option.tier);
              }}
            >
              <span className="admin-tier-switcher__option-label">{option.label}</span>
              <span className="admin-tier-switcher__option-detail">{option.detail}</span>
              {isLoading ? <span className="admin-tier-switcher__option-status">Switching...</span> : null}
            </button>
          );
        })}
      </div>

      {workflowValidated ? (
        <p className="admin-tier-switcher__active">
          Active preview: <strong>{formatActiveTier(workflowTier)}</strong> · {postingMax} posting slots
        </p>
      ) : (
        <p className="admin-tier-switcher__active">Select a tier to activate the preview workflow.</p>
      )}

      {error ? <p className="field-group__message field-group__message--error">{error}</p> : null}

      <div className="admin-tier-switcher__links">
        <Link href="/postings" className="admin-tier-switcher__link">
          Open postings page to test this tier
        </Link>
        <Link href="/admin" className="admin-tier-switcher__link">
          Open admin console (metrics, users, pipeline)
        </Link>
      </div>
    </section>
  );
}
