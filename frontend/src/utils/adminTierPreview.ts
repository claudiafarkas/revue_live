import type { ReportTier } from '../types/credits';

const STORAGE_KEY = 'revue_admin_preview_tier';

const VALID_TIERS: ReportTier[] = ['trial', 'basic', 'mid', 'premium'];

export function getAdminPreviewTier(): ReportTier | null {
  if (typeof window === 'undefined') {
    return null;
  }

  const saved = window.localStorage.getItem(STORAGE_KEY);
  return VALID_TIERS.includes(saved as ReportTier) ? (saved as ReportTier) : null;
}

export function setAdminPreviewTier(tier: ReportTier) {
  if (typeof window === 'undefined') {
    return;
  }

  window.localStorage.setItem(STORAGE_KEY, tier);
}

export function clearAdminPreviewTier() {
  if (typeof window === 'undefined') {
    return;
  }

  window.localStorage.removeItem(STORAGE_KEY);
}
