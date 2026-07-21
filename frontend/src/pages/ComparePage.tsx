import Link from 'next/link';
import { useRouter } from 'next/router';
import { useEffect, useState } from 'react';
import { StepShell } from '../components/StepShell';
import { useAuth } from '../context/AuthContext';
import { averageFitScore, formatAverageFitScore } from '../utils/fitMetrics';
import { authenticatedApiFetch, readJsonResponse } from '../utils/api';

type ReportSnapshot = {
  job_id: string;
  report_json: {
    summary?: {
      match_score?: number;
      embedding_similarity?: number;
      fit_label?: string;
    };
  };
};

function toPercent(value: number | undefined): string {
  if (typeof value !== 'number' || Number.isNaN(value)) {
    return 'n/a';
  }
  return `${Math.round(value * 100)}%`;
}

export function ComparePage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const [reportA, setReportA] = useState<ReportSnapshot | null>(null);
  const [reportB, setReportB] = useState<ReportSnapshot | null>(null);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(true);

  const jobA = typeof router.query.a === 'string' ? router.query.a : '';
  const jobB = typeof router.query.b === 'string' ? router.query.b : '';

  useEffect(() => {
    if (loading) {
      return;
    }

    if (!user) {
      void router.replace(`/login?next=${encodeURIComponent(router.asPath)}`);
    }
  }, [loading, user, router]);

  useEffect(() => {
    if (!user || !jobA || !jobB) {
      if (!loading) {
        setIsLoading(false);
      }
      return;
    }

    let cancelled = false;

    async function loadReports() {
      setIsLoading(true);
      setError('');

      try {
        const [responseA, responseB] = await Promise.all([
          authenticatedApiFetch(`/report/${encodeURIComponent(jobA)}/content`),
          authenticatedApiFetch(`/report/${encodeURIComponent(jobB)}/content`),
        ]);

        const bodyA = (await readJsonResponse(responseA)) as ReportSnapshot | { detail?: string } | null;
        const bodyB = (await readJsonResponse(responseB)) as ReportSnapshot | { detail?: string } | null;

        if (!responseA.ok || !bodyA || !('job_id' in bodyA)) {
          throw new Error('Unable to load the first report for comparison.');
        }
        if (!responseB.ok || !bodyB || !('job_id' in bodyB)) {
          throw new Error('Unable to load the second report for comparison.');
        }

        if (!cancelled) {
          setReportA(bodyA);
          setReportB(bodyB);
        }
      } catch (compareError) {
        if (!cancelled) {
          const message = compareError instanceof Error ? compareError.message : 'Unable to load reports for comparison.';
          setError(message);
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }

    void loadReports();

    return () => {
      cancelled = true;
    };
  }, [user, jobA, jobB, loading]);

  if (loading || !user) {
    return (
      <StepShell stepIndex={0} eyebrow="Compare" title="Loading compare view" description="Checking your session.">
        <section className="form-panel auth-panel">
          <p className="field-group__message">Please wait...</p>
        </section>
      </StepShell>
    );
  }

  if (!jobA || !jobB) {
    return (
      <StepShell stepIndex={0} eyebrow="Compare" title="Select two reports" description="Choose reports from your account history to compare.">
        <section className="compare-page">
          <p className="field-group__message">Missing report IDs. Select two reports on your account history page.</p>
          <Link href="/account?tab=history" className="button button--primary">
            Go to workflow history
          </Link>
        </section>
      </StepShell>
    );
  }

  const summaryA = reportA?.report_json.summary;
  const summaryB = reportB?.report_json.summary;

  const scoreA =
    typeof summaryA?.match_score === 'number' && typeof summaryA?.embedding_similarity === 'number'
      ? averageFitScore(summaryA.match_score, summaryA.embedding_similarity)
      : null;
  const scoreB =
    typeof summaryB?.match_score === 'number' && typeof summaryB?.embedding_similarity === 'number'
      ? averageFitScore(summaryB.match_score, summaryB.embedding_similarity)
      : null;

  const delta =
    typeof scoreA === 'number' && typeof scoreB === 'number' ? Math.round((scoreB - scoreA) * 100) : null;

  return (
    <StepShell
      stepIndex={0}
      eyebrow="Compare"
      title="Report version compare"
      description="Score delta between two reports — full narrative compare is a Premium feature."
    >
      <section className="compare-page">
        {isLoading ? <p className="field-group__message">Loading reports...</p> : null}
        {error ? <p className="field-group__message field-group__message--error">{error}</p> : null}

        {!isLoading && !error && reportA && reportB ? (
          <>
            <div className="compare-page__grid">
              <article className="compare-page__card">
                <p className="eyebrow">Report A</p>
                <code className="compare-page__job-id">{reportA.job_id}</code>
                <p className="compare-page__score">
                  {typeof summaryA?.match_score === 'number' && typeof summaryA?.embedding_similarity === 'number'
                    ? formatAverageFitScore(summaryA.match_score, summaryA.embedding_similarity)
                    : 'n/a'}
                </p>
                <p className="compare-page__label">{summaryA?.fit_label ? summaryA.fit_label.toUpperCase() : 'N/A'}</p>
                <p className="compare-page__meta">
                  Match {toPercent(summaryA?.match_score)} · Alignment {toPercent(summaryA?.embedding_similarity)}
                </p>
                <Link href={`/report?job_id=${encodeURIComponent(reportA.job_id)}`} className="button button--ghost">
                  Open report
                </Link>
              </article>

              <article className="compare-page__card compare-page__card--delta">
                <p className="eyebrow">Score delta</p>
                <p className="compare-page__delta">
                  {delta === null ? 'n/a' : `${delta >= 0 ? '+' : ''}${delta}%`}
                </p>
                <p className="compare-page__meta">Combined fit average (A → B)</p>
              </article>

              <article className="compare-page__card">
                <p className="eyebrow">Report B</p>
                <code className="compare-page__job-id">{reportB.job_id}</code>
                <p className="compare-page__score">
                  {typeof summaryB?.match_score === 'number' && typeof summaryB?.embedding_similarity === 'number'
                    ? formatAverageFitScore(summaryB.match_score, summaryB.embedding_similarity)
                    : 'n/a'}
                </p>
                <p className="compare-page__label">{summaryB?.fit_label ? summaryB.fit_label.toUpperCase() : 'N/A'}</p>
                <p className="compare-page__meta">
                  Match {toPercent(summaryB?.match_score)} · Alignment {toPercent(summaryB?.embedding_similarity)}
                </p>
                <Link href={`/report?job_id=${encodeURIComponent(reportB.job_id)}`} className="button button--ghost">
                  Open report
                </Link>
              </article>
            </div>

            <p className="compare-page__note">
              Keyword diff and full &ldquo;why v2 is better&rdquo; narrative compare are coming in a future update for Premium
              reports.
            </p>
          </>
        ) : null}

        <Link href="/account?tab=history" className="button button--secondary compare-page__back">
          Back to history
        </Link>
      </section>
    </StepShell>
  );
}
