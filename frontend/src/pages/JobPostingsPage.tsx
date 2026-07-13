import { useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/router';
import { StepShell } from '../components/StepShell';
import { TierPickerModal } from '../components/TierPickerModal';
import { UsageCounter } from '../components/UsageCounter';
import { useCredits } from '../context/CreditsContext';
import { useRevue } from '../context/RevueContext';
import type { PaidReportTier, ReportTier } from '../types/credits';
import { authenticatedApiFetch, readJsonResponse } from '../utils/api';
import { workflowLog } from '../utils/workflowLogger';

function getValidationMessage(value: string) {
  if (!value.trim()) {
    return 'Please paste the full job posting text.';
  }

  const trimmed = value.trim();

  if (trimmed.startsWith('http://') || trimmed.startsWith('https://')) {
    return 'Please paste the job posting text. URLs are not accepted here.';
  }

  if (trimmed.length < 80) {
    return 'Please include more detail from the posting text.';
  }

  return '';
}

function formatTierLabel(tier: ReportTier) {
  if (tier === 'trial') {
    return 'Free trial';
  }
  return tier.charAt(0).toUpperCase() + tier.slice(1);
}

export function JobPostingsPage() {
  const router = useRouter();
  const { credits, loading: creditsLoading, startWorkflow } = useCredits();
  const {
    postings,
    setPosting,
    addPosting,
    setJobId,
    setResumeFile,
    workflowTier,
    postingMin,
    postingMax,
    workflowValidated,
    setWorkflowStart,
  } = useRevue();
  const [hasSubmitted, setHasSubmitted] = useState(false);
  const [submitError, setSubmitError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [tierModalOpen, setTierModalOpen] = useState(false);
  const [tierModalRequired, setTierModalRequired] = useState(false);

  const messages = useMemo(() => postings.map((posting) => getValidationMessage(posting)), [postings]);

  const filledPostings = useMemo(
    () => postings.map((posting) => posting.trim()).filter((posting) => posting.length > 0),
    [postings],
  );

  const canContinue =
    filledPostings.length >= postingMin &&
    postings.slice(0, postingMin).every((posting) => posting.trim()) &&
    messages.slice(0, postingMin).every((message) => !message);

  const trialExhausted = !credits?.is_admin && (credits?.free_reports_remaining ?? 0) === 0;
  const hasTrialCredits = Boolean(credits?.is_admin) || (credits?.free_reports_remaining ?? 0) > 0;

  useEffect(() => {
    if (creditsLoading || !credits) {
      return;
    }

    if (trialExhausted && workflowTier === 'trial' && !workflowValidated) {
      setTierModalRequired(true);
      setTierModalOpen(true);
    }
  }, [credits, creditsLoading, trialExhausted, workflowTier, workflowValidated]);

  async function ensureWorkflowReady(): Promise<boolean> {
    if (trialExhausted && workflowTier === 'trial') {
      setTierModalRequired(true);
      setTierModalOpen(true);
      return false;
    }

    if (workflowValidated && workflowTier !== 'trial') {
      return true;
    }

    if (hasTrialCredits && workflowTier === 'trial') {
      try {
        const response = await startWorkflow('trial');
        setWorkflowStart(response);
        return true;
      } catch (error) {
        const message = error instanceof Error ? error.message : 'Unable to validate trial workflow.';
        setSubmitError(message);
        return false;
      }
    }

    return workflowValidated;
  }

  async function handleTierConfirm(tier: PaidReportTier) {
    const response = await startWorkflow(tier);
    setWorkflowStart(response);
    setTierModalRequired(false);
    setTierModalOpen(false);
  }

  async function handleContinue() {
    setHasSubmitted(true);

    if (!canContinue) {
      return;
    }

    const ready = await ensureWorkflowReady();
    if (!ready) {
      return;
    }

    setIsSubmitting(true);
    setSubmitError('');

    try {
      const cleanedPostings = postings.map((posting) => posting.trim()).filter((posting) => posting.length > 0);
      workflowLog.info('postings', 'Submitting job postings', {
        postingCount: cleanedPostings.length,
        workflowTier,
      });

      const response = await authenticatedApiFetch('/job-postings', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ postings: cleanedPostings, workflow_tier: workflowTier }),
      });

      const body = (await readJsonResponse(response)) as { job_id?: string; detail?: string } | null;
      if (!response.ok || !body?.job_id) {
        const detail = body?.detail || 'Unable to save job postings.';
        throw new Error(detail);
      }

      setResumeFile(null);
      setJobId(body.job_id);
      workflowLog.info('postings', 'Job postings saved', { jobId: body.job_id, workflowTier });
      await router.push(`/resume?job_id=${encodeURIComponent(body.job_id)}`);
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Unable to save job postings.';
      workflowLog.error('postings', 'Failed to save job postings', { error: message });
      setSubmitError(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  const description =
    postingMin === postingMax
      ? `Paste ${postingMin} full role descriptions. Revue will use them to identify repeated requirements and themes.`
      : `Paste ${postingMin} to ${postingMax} full role descriptions. Revue will use them to identify repeated requirements and themes.`;

  return (
    <>
      <StepShell
        stepIndex={0}
        eyebrow="Step 1"
        title="Collect the job postings"
        description={description}
      >
        <div className="form-panel">
          <div className="postings-usage">
            <UsageCounter
              credits={credits}
              loading={creditsLoading}
              showUpgradeLink
              variant="inline"
            />
            {workflowValidated ? (
              <p className="postings-usage__tier">
                Selected tier: <strong>{formatTierLabel(workflowTier)}</strong>
                {workflowTier !== 'trial' ? (
                  <button
                    type="button"
                    className="postings-usage__change-tier"
                    onClick={() => {
                      setTierModalRequired(false);
                      setTierModalOpen(true);
                    }}
                  >
                    Change tier
                  </button>
                ) : null}
              </p>
            ) : hasTrialCredits ? (
              <button
                type="button"
                className="postings-usage__change-tier"
                onClick={() => {
                  setTierModalRequired(false);
                  setTierModalOpen(true);
                }}
              >
                Choose a paid tier instead
              </button>
            ) : null}
          </div>

          {postings.map((posting, index) => {
            const message = hasSubmitted ? messages[index] : '';
            const isRequired = index < postingMin;

            return (
              <label key={`posting-${index}`} className="field-group">
                <span className="field-group__label">
                  Job Posting {index + 1}
                  {isRequired ? '' : ' (optional)'}
                </span>
                <textarea
                  rows={index < postingMin ? 6 : 4}
                  value={posting}
                  onChange={(event) => setPosting(index, event.target.value)}
                  placeholder="Paste the full job posting text"
                  className={message ? 'field field--error' : 'field'}
                />
                <span className={message ? 'field-group__message field-group__message--error' : 'field-group__message'}>
                  {message || (isRequired ? 'Pasted posting text is required for analysis.' : 'Optional additional posting.')}
                </span>
              </label>
            );
          })}

          <div className="form-actions form-actions--split">
            <button
              type="button"
              className="button button--secondary"
              onClick={addPosting}
              disabled={postings.length >= postingMax}
            >
              {postings.length >= postingMax ? `Maximum ${postingMax} postings` : 'Add another posting'}
            </button>
            <div className="form-actions__inline">
              <Link href="/" className="button button--ghost">
                Back
              </Link>
              <button type="button" className="button button--primary" onClick={() => void handleContinue()} disabled={isSubmitting}>
                {isSubmitting ? 'Saving postings...' : 'Continue to Resume'}
              </button>
            </div>
          </div>
          {submitError ? <p className="field-group__message field-group__message--error">{submitError}</p> : null}
        </div>
      </StepShell>

      <TierPickerModal
        isOpen={tierModalOpen}
        credits={credits}
        allowDismiss={!tierModalRequired}
        mode={tierModalRequired ? 'required' : 'optional'}
        onClose={() => setTierModalOpen(false)}
        onConfirm={handleTierConfirm}
      />
    </>
  );
}
