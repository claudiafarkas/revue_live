import { useEffect, useState } from 'react';
import type { ReportTier } from '../types/credits';
import {
  ADMIN_REPORT_PREVIEW_EVENT,
  clearAdminReportPreviewTier,
  getAdminReportPreviewTier,
  setAdminReportPreviewTier,
} from '../utils/adminReportPreview';

export function useAdminReportTierPreview() {
  const [previewTier, setPreviewTierState] = useState<ReportTier | null>(null);

  useEffect(() => {
    setPreviewTierState(getAdminReportPreviewTier());

    function syncPreviewTier() {
      setPreviewTierState(getAdminReportPreviewTier());
    }

    window.addEventListener(ADMIN_REPORT_PREVIEW_EVENT, syncPreviewTier);
    window.addEventListener('storage', syncPreviewTier);

    return () => {
      window.removeEventListener(ADMIN_REPORT_PREVIEW_EVENT, syncPreviewTier);
      window.removeEventListener('storage', syncPreviewTier);
    };
  }, []);

  function setPreviewTier(tier: ReportTier) {
    setAdminReportPreviewTier(tier);
    setPreviewTierState(tier);
  }

  function resetPreviewTier() {
    clearAdminReportPreviewTier();
    setPreviewTierState(null);
  }

  return {
    previewTier,
    setPreviewTier,
    resetPreviewTier,
  };
}
