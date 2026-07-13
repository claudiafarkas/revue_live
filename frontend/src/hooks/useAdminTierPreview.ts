import { useEffect } from 'react';
import { useCredits } from '../context/CreditsContext';
import { useRevue } from '../context/RevueContext';
import { clearAdminPreviewTier, getAdminPreviewTier } from '../utils/adminTierPreview';

/** Restore an admin's saved preview tier when entering the workflow. */
export function useAdminTierPreview() {
  const { credits, startWorkflow } = useCredits();
  const { workflowValidated, setWorkflowStart } = useRevue();

  useEffect(() => {
    if (!credits?.is_admin || workflowValidated) {
      return;
    }

    const savedTier = getAdminPreviewTier();
    if (!savedTier) {
      return;
    }

    let cancelled = false;

    startWorkflow(savedTier)
      .then((response) => {
        if (!cancelled) {
          setWorkflowStart(response);
        }
      })
      .catch(() => {
        if (!cancelled) {
          clearAdminPreviewTier();
        }
      });

    return () => {
      cancelled = true;
    };
  }, [credits?.is_admin, workflowValidated, setWorkflowStart, startWorkflow]);
}
