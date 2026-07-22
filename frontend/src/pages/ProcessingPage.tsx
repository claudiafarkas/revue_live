import { useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/router';
import { StepShell } from '../components/StepShell';
import { useRequireAuth } from '../hooks/useRequireAuth';
import { useRevue } from '../context/RevueContext';
import { authenticatedApiFetch, readJsonResponse } from '../utils/api';
import { formatPipelineStage, formatPipelineStatus } from '../utils/status';
import { workflowLog } from '../utils/workflowLogger';

type ReportStatus = {
  job_id: string;
  status: string;
  stage: string;
  report_available: boolean;
  poll_after_seconds: number;
};

const stagedUpdates = [
  'Collecting the uploaded materials',
  'Extracting and normalizing resume signals',
  'Comparing recurring job requirements',
  'Evaluating resume alignment and gaps',
  'Composing the Revue report',
];

function getStageIndex(stage: string) {
  if (stage === 'resume_stored' || stage === 'extracting_resume_text' || stage === 'loading_postings') {
    return 0;
  }
  if (stage === 'cleaning_text' || stage === 'extracting_resume_features') {
    return 1;
  }
  if (stage === 'comparing_requirements') {
    return 2;
  }
  if (stage === 'analyzing_with_llm' || stage === 'generating_embeddings') {
    return 3;
  }
  if (stage === 'generating_report' || stage === 'report_ready') {
    return 4;
  }
  return 0;
}

export function ProcessingPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useRequireAuth();
  const { jobId } = useRevue();
  const [statusSnapshot, setStatusSnapshot] = useState<ReportStatus | null>(null);
  const [error, setError] = useState('');

  const activeJobId = useMemo(() => {
    if (typeof router.query.job_id === 'string' && router.query.job_id) {
      return router.query.job_id;
    }
    return jobId;
  }, [jobId, router.query.job_id]);

  useEffect(() => {
    if (authLoading || !user || !activeJobId) {
      return;
    }

    workflowLog.info('processing', 'Started polling pipeline status', { jobId: activeJobId });

    let cancelled = false;
    let timeoutId: number | undefined;
    let pollCount = 0;

    async function pollStatus() {
      pollCount += 1;
      try {
        const response = await authenticatedApiFetch(`/report/${encodeURIComponent(activeJobId)}`);
        const body = (await readJsonResponse(response)) as ReportStatus | { detail?: string } | null;

        if (!response.ok) {
          const detail = body && 'detail' in body && typeof body.detail === 'string' ? body.detail : 'Unable to read report status.';
          throw new Error(detail);
        }

        const snapshot = body as ReportStatus;
        if (cancelled) {
          return;
        }

        setStatusSnapshot(snapshot);
        setError('');

        workflowLog.info('processing', 'Pipeline status update', {
          jobId: activeJobId,
          pollCount,
          status: snapshot.status,
          stage: snapshot.stage,
          reportAvailable: snapshot.report_available,
          nextPollSeconds: snapshot.poll_after_seconds,
          geminiStage: snapshot.stage === 'analyzing_with_llm',
        });

        if (snapshot.report_available) {
          workflowLog.info('processing', 'Report ready; redirecting to report page', {
            jobId: activeJobId,
            status: snapshot.status,
            stage: snapshot.stage,
          });
          await router.push(`/report?job_id=${encodeURIComponent(activeJobId)}`);
          return;
        }

        if (snapshot.status === 'completed' && !snapshot.report_available) {
          workflowLog.warn('processing', 'Status completed but report_json not available yet', {
            jobId: activeJobId,
            stage: snapshot.stage,
          });
        }

        if (snapshot.status === 'failed') {
          workflowLog.error('processing', 'Pipeline failed', { jobId: activeJobId, stage: snapshot.stage });
          setError('Pipeline failed while processing this job. Please retry from resume upload.');
          return;
        }

        const pollAfterMs = Math.max(snapshot.poll_after_seconds, 2) * 1000;
        timeoutId = window.setTimeout(pollStatus, pollAfterMs);
      } catch (pollError) {
        if (cancelled) {
          return;
        }

        const message = pollError instanceof Error ? pollError.message : 'Unable to read report status.';
        workflowLog.warn('processing', 'Status poll error; will retry', { jobId: activeJobId, pollCount, error: message });
        setError(message);
        timeoutId = window.setTimeout(pollStatus, 5000);
      }
    }

    pollStatus();

    return () => {
      cancelled = true;
      if (timeoutId) {
        window.clearTimeout(timeoutId);
      }
    };
  }, [activeJobId, authLoading, router, user]);

  const currentStage = statusSnapshot ? getStageIndex(statusSnapshot.stage) : 0;
  const percent = Math.round(((currentStage + 1) / stagedUpdates.length) * 100);
  const humanStatus = statusSnapshot ? formatPipelineStatus(statusSnapshot.status, statusSnapshot.stage) : '';

  if (authLoading || !user) {
    return null;
  }

  return (
    <StepShell
      stepIndex={2}
      eyebrow="Step 3"
      title="We’re analyzing your resume and job postings..."
      description="This page polls live status updates while your report is being prepared."
    >
      <div className="processing-panel">
        <div className="progress-meter" aria-hidden="true">
          <div className="progress-meter__fill" style={{ width: `${percent}%` }} />
        </div>
        <div className="processing-panel__header">
          <strong>{percent}% complete</strong>
          <span>
            {activeJobId ? `Tracking ${activeJobId}` : 'Waiting for job id'}
            {statusSnapshot ? ` | ${humanStatus}` : ''}
          </span>
        </div>

        <ol className="status-list">
          {stagedUpdates.map((stage, index) => {
            const state = index < currentStage ? 'done' : index === currentStage ? 'active' : 'queued';

            return (
              <li key={stage} className={`status-list__item status-list__item--${state}`}>
                <span className="status-list__dot" aria-hidden="true" />
                <div>
                  <strong>{stage}</strong>
                  <p>
                    {state === 'done' && 'Complete'}
                    {state === 'active' && (statusSnapshot ? formatPipelineStage(statusSnapshot.stage) : 'In progress')}
                    {state === 'queued' && 'Queued'}
                  </p>
                </div>
              </li>
            );
          })}
        </ol>

        {error ? <p className="field-group__message field-group__message--error">{error}</p> : null}

        <div className="form-actions form-actions--split">
          <Link href="/resume" className="button button--ghost">
            Back
          </Link>
          {statusSnapshot?.report_available ? (
            <Link href={`/report?job_id=${encodeURIComponent(activeJobId)}`} className="button button--primary">
              View Revue Report
            </Link>
          ) : null}
        </div>
      </div>
    </StepShell>
  );
}
