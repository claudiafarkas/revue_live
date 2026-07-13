import type { ReportTier } from '../types/credits';

const STORAGE_KEY = 'revue_admin_report_preview_tier';
const ACTUAL_TIER_KEY = 'revue_admin_report_actual_tier';

const VALID_TIERS: ReportTier[] = ['trial', 'basic', 'mid', 'premium'];

export function getAdminReportPreviewTier(): ReportTier | null {
  if (typeof window === 'undefined') {
    return null;
  }

  const saved = window.localStorage.getItem(STORAGE_KEY);
  return VALID_TIERS.includes(saved as ReportTier) ? (saved as ReportTier) : null;
}

export function setAdminReportPreviewTier(tier: ReportTier) {
  if (typeof window === 'undefined') {
    return;
  }

  window.localStorage.setItem(STORAGE_KEY, tier);
  window.dispatchEvent(new CustomEvent('revue-admin-report-preview-tier'));
}

export function setAdminReportActualTier(tier: ReportTier) {
  if (typeof window === 'undefined') {
    return;
  }

  window.sessionStorage.setItem(ACTUAL_TIER_KEY, tier);
  window.dispatchEvent(new CustomEvent(ADMIN_REPORT_PREVIEW_EVENT));
}

export function getAdminReportActualTier(): ReportTier | null {
  if (typeof window === 'undefined') {
    return null;
  }

  const saved = window.sessionStorage.getItem(ACTUAL_TIER_KEY);
  return VALID_TIERS.includes(saved as ReportTier) ? (saved as ReportTier) : null;
}

export function clearAdminReportPreviewTier() {
  if (typeof window === 'undefined') {
    return;
  }

  window.localStorage.removeItem(STORAGE_KEY);
  window.dispatchEvent(new CustomEvent('revue-admin-report-preview-tier'));
}

export const ADMIN_REPORT_PREVIEW_EVENT = 'revue-admin-report-preview-tier';
