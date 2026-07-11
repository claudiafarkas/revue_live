import { useMemo, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/router';
import { StepShell } from '../components/StepShell';
import { useRevue } from '../context/RevueContext';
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

export function JobPostingsPage() {
  const router = useRouter();
  const { postings, setPosting, addPosting, setJobId, setResumeFile } = useRevue();
  const [hasSubmitted, setHasSubmitted] = useState(false);
  const [submitError, setSubmitError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const messages = useMemo(() => postings.map((posting) => getValidationMessage(posting)), [postings]);

  const canContinue = postings.slice(0, 3).every((posting) => posting.trim()) && messages.every((message) => !message);

  async function handleContinue() {
    setHasSubmitted(true);

    if (!canContinue) {
      return;
    }

    setIsSubmitting(true);
    setSubmitError('');

    try {
      const cleanedPostings = postings.map((posting) => posting.trim()).filter((posting) => posting.length > 0);
      workflowLog.info('postings', 'Submitting job postings', { postingCount: cleanedPostings.length });

      const response = await authenticatedApiFetch('/job-postings', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ postings: cleanedPostings }),
      });

      const body = (await readJsonResponse(response)) as { job_id?: string; detail?: string } | null;
      if (!response.ok || !body?.job_id) {
        const detail = body?.detail || 'Unable to save job postings.';
        throw new Error(detail);
      }

      // A new job id means a new workflow run; do not carry the previous resume file.
      setResumeFile(null);
      setJobId(body.job_id);
      workflowLog.info('postings', 'Job postings saved', { jobId: body.job_id });
      await router.push(`/resume?job_id=${encodeURIComponent(body.job_id)}`);
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Unable to save job postings.';
      workflowLog.error('postings', 'Failed to save job postings', { error: message });
      setSubmitError(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <StepShell
      stepIndex={0}
      eyebrow="Step 1"
      title="Collect the job postings"
      description="Paste three full role descriptions. Revue will use them to identify repeated requirements and themes."
    >
      <div className="form-panel">
        {postings.map((posting, index) => {
          const message = hasSubmitted ? messages[index] : '';

          return (
            <label key={`posting-${index}`} className="field-group">
              <span className="field-group__label">Job Posting {index + 1}</span>
              <textarea
                rows={index < 3 ? 6 : 4}
                value={posting}
                onChange={(event) => setPosting(index, event.target.value)}
                placeholder="Paste the full job posting text"
                className={message ? 'field field--error' : 'field'}
              />
              <span className={message ? 'field-group__message field-group__message--error' : 'field-group__message'}>
                {message || 'Pasted posting text is required for analysis.'}
              </span>
            </label>
          );
        })}

        <div className="form-actions form-actions--split">
          <button type="button" className="button button--secondary" onClick={addPosting}>
            Add another posting
          </button>
          <div className="form-actions__inline">
            <Link href="/" className="button button--ghost">
              Back
            </Link>
            <button type="button" className="button button--primary" onClick={handleContinue} disabled={isSubmitting}>
              {isSubmitting ? 'Saving postings...' : 'Continue to Resume'}
            </button>
          </div>
        </div>
        {submitError ? <p className="field-group__message field-group__message--error">{submitError}</p> : null}
      </div>
    </StepShell>
  );
}