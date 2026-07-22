import { useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/router';
import { StepShell } from '../components/StepShell';
import { TierPickerModal } from '../components/TierPickerModal';
import { UsageCounter } from '../components/UsageCounter';
import { useCredits } from '../context/CreditsContext';
import { useRevue } from '../context/RevueContext';
import { useAdminTierPreview } from '../hooks/useAdminTierPreview';
import { useRequireAuth } from '../hooks/useRequireAuth';
import type { PaidReportTier, ReportTier } from '../types/credits';
import { TIER_CREDIT_COST } from '../types/credits';
import { authenticatedApiFetch, readJsonResponse } from '../utils/api';
import { inferTargetPostingIndex } from '../utils/postingSimilarity';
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

function formatTierBadge(tier: ReportTier) {
  if (tier === 'trial') {
    return 'Trial';
  }

  const creditCost = TIER_CREDIT_COST[tier];
  const label = tier.charAt(0).toUpperCase() + tier.slice(1);
  const creditLabel = creditCost === 1 ? '1 credit' : `${creditCost} credits`;
  return `${label} — ${creditLabel}`;
}

export function JobPostingsPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useRequireAuth();
  const { credits, loading: creditsLoading, startWorkflow } = useCredits();
  const {
    postings,
    setPosting,
    addPosting,
    removePosting,
    targetPostingIndex,
    setTargetPostingIndex,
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
  const [showUpgradeNote, setShowUpgradeNote] = useState(false);
  const [targetPostingManual, setTargetPostingManual] = useState(false);

  useAdminTierPreview();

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
  const atPostingMax = postings.length >= postingMax;
  const isPremium = workflowTier === 'premium';

  const inferredTargetIndex = useMemo(() => inferTargetPostingIndex(postings), [postings]);

  useEffect(() => {
    if (!isPremium || targetPostingManual) {
      return;
    }

    setTargetPostingIndex(inferredTargetIndex);
  }, [inferredTargetIndex, isPremium, targetPostingManual, setTargetPostingIndex]);

  useEffect(() => {
    if (targetPostingIndex >= postings.length) {
      setTargetPostingIndex(Math.max(0, postings.length - 1));
    }
  }, [postings.length, targetPostingIndex, setTargetPostingIndex]);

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
    if (tier !== 'premium') {
      setTargetPostingManual(false);
    }
  }

  function handleAddPosting() {
    if (atPostingMax) {
      setShowUpgradeNote(true);
      return;
    }

    setShowUpgradeNote(false);
    addPosting();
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
        targetPostingIndex: isPremium ? targetPostingIndex : null,
      });

      const payload: {
        postings: string[];
        workflow_tier: ReportTier;
        target_posting_index?: number;
      } = {
        postings: cleanedPostings,
        workflow_tier: workflowTier,
      };

      if (isPremium) {
        payload.target_posting_index = Math.min(targetPostingIndex, cleanedPostings.length - 1);
      }

      const response = await authenticatedApiFetch('/job-postings', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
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

  const descriptionNote =
    'For best results, paste only position-related content from each posting — skip company perks, benefits, salary, and other non-role details.';

  if (authLoading || !user) {
    return null;
  }

  return (
    <>
      <StepShell
        stepIndex={0}
        eyebrow="Step 1"
        title="Collect the job postings"
        description={description}
        descriptionNote={descriptionNote}
      >
        <div className="form-panel">
          <div className="postings-usage">
            <UsageCounter
              credits={credits}
              loading={creditsLoading}
              showUpgradeLink
              variant="inline"
            />
            <div className="postings-usage__meta">
              <span className="postings-tier-badge">{formatTierBadge(workflowTier)}</span>
              <span className="postings-count">
                {postings.length} of {postingMax} postings
              </span>
            </div>
            {workflowValidated ? (
              workflowTier !== 'trial' ? (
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
              ) : null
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
            const canDelete = index >= postingMin;

            return (
              <div key={`posting-${index}`} className="field-group">
                <div className="field-group__header">
                  <span className="field-group__label">
                    Job Posting {index + 1}
                    {isRequired ? '' : ' (optional)'}
                  </span>
                  {canDelete ? (
                    <button
                      type="button"
                      className="field-group__remove"
                      onClick={() => removePosting(index)}
                      aria-label={`Remove job posting ${index + 1}`}
                    >
                      Remove
                    </button>
                  ) : null}
                </div>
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
              </div>
            );
          })}

          {isPremium ? (
            <fieldset className="target-role-picker">
              <legend className="target-role-picker__legend">Which role are you targeting most?</legend>
              <p className="target-role-picker__hint">
                Revue pre-selects the posting that best matches your other roles. You can change it below.
              </p>
              <div className="target-role-picker__options">
                {postings.map((posting, index) => {
                  const hasContent = posting.trim().length > 0;

                  return (
                    <label
                      key={`target-${index}`}
                      className={
                        hasContent
                          ? 'target-role-picker__option'
                          : 'target-role-picker__option target-role-picker__option--disabled'
                      }
                    >
                      <input
                        type="radio"
                        name="target-posting"
                        value={index}
                        checked={targetPostingIndex === index}
                        disabled={!hasContent}
                        onChange={() => {
                          setTargetPostingManual(true);
                          setTargetPostingIndex(index);
                        }}
                      />
                      <span>Job Posting {index + 1}</span>
                    </label>
                  );
                })}
              </div>
            </fieldset>
          ) : null}

          <div className="form-actions form-actions--split">
            <div className="form-actions__add">
              <button
                type="button"
                className={atPostingMax ? 'button button--secondary button--disabled' : 'button button--secondary'}
                onClick={handleAddPosting}
                aria-disabled={atPostingMax}
              >
                {atPostingMax ? `Maximum ${postingMax} postings` : 'Add another posting'}
              </button>
              {showUpgradeNote && atPostingMax ? (
                <p className="postings-upgrade-note">
                  To add more postings, upgrade to a higher tier.{' '}
                  <Link href="/account?tab=plans">View plans</Link>
                </p>
              ) : null}
            </div>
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
