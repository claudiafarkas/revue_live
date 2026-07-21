import { useCredits } from '../context/CreditsContext';
import { useAdminReportTierPreview } from '../hooks/useAdminReportTierPreview';
import type { ReportTier } from '../types/credits';
import { clearAdminPreviewTier, setAdminPreviewTier } from '../utils/adminTierPreview';
import { getAdminReportActualTier } from '../utils/adminReportPreview';

const TIER_OPTIONS: Array<{ tier: ReportTier; label: string }> = [
  { tier: 'trial', label: 'Trial' },
  { tier: 'basic', label: 'Basic' },
  { tier: 'mid', label: 'Mid' },
  { tier: 'premium', label: 'Premium' },
];

type AdminReportTierDropdownProps = {
  actualTier?: ReportTier | null;
};

export function AdminReportTierDropdown({ actualTier: actualTierProp }: AdminReportTierDropdownProps) {
  const { credits } = useCredits();
  const { previewTier, setPreviewTier, resetPreviewTier } = useAdminReportTierPreview();
  const actualTier = actualTierProp ?? getAdminReportActualTier();

  if (!credits?.is_admin) {
    return null;
  }

  const effectiveTier = previewTier || actualTier || 'trial';
  const isPreviewing = Boolean(previewTier);

  return (
    <div className="admin-report-tier-dropdown">
      <label className="admin-report-tier-dropdown__label" htmlFor="admin-report-tier-select">
        Preview tier
      </label>
      <select
        id="admin-report-tier-select"
        className="admin-report-tier-dropdown__select"
        value={effectiveTier}
        onChange={(event) => {
          const nextTier = event.target.value as ReportTier;
          if (actualTier && nextTier === actualTier) {
            resetPreviewTier();
            clearAdminPreviewTier();
            return;
          }
          setPreviewTier(nextTier);
          setAdminPreviewTier(nextTier);
        }}
      >
        {TIER_OPTIONS.map((option) => (
          <option key={option.tier} value={option.tier}>
            {option.label}
            {actualTier === option.tier ? ' (saved)' : ''}
          </option>
        ))}
      </select>
      {isPreviewing ? (
        <button
          type="button"
          className="admin-report-tier-dropdown__reset"
          onClick={() => {
            resetPreviewTier();
            clearAdminPreviewTier();
          }}
        >
          Reset
        </button>
      ) : (
        <span className="admin-report-tier-dropdown__badge">Admin</span>
      )}
    </div>
  );
}
