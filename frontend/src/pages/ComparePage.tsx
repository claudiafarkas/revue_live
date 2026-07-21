import Link from 'next/link';
import { useRouter } from 'next/router';
import { useEffect, useMemo, useState } from 'react';
import { CompareKeywordList, CompareLockedSection, formatDelta } from '../components/compare/CompareSections';
import { StepShell } from '../components/StepShell';
import { useAuth } from '../context/AuthContext';
import { useCredits } from '../context/CreditsContext';
import { useAdminReportTierPreview } from '../hooks/useAdminReportTierPreview';
import type { CompareAccess, ReportCompareResponse } from '../types/compare';
import { buildReportAccessFields } from '../utils/reportAccess';
import { authenticatedApiFetch, readJsonResponse } from '../utils/api';

function truncateJobId(jobId: string): string {
  if (jobId.length <= 18) {
    return jobId;
  }
  return `${jobId.slice(0, 10)}…${jobId.slice(-6)}`;
}

export function ComparePage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const { credits } = useCredits();
  const { previewTier: adminPreviewTier } = useAdminReportTierPreview();
  const [compare, setCompare] = useState<ReportCompareResponse | null>(null);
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

    async function loadCompare() {
      setIsLoading(true);
      setError('');

      try {
        const previewQuery =
          credits?.is_admin && adminPreviewTier
            ? `&preview_tier=${encodeURIComponent(adminPreviewTier)}`
            : '';
        const response = await authenticatedApiFetch(
          `/report/compare?a=${encodeURIComponent(jobA)}&b=${encodeURIComponent(jobB)}${previewQuery}`,
        );
        const body = (await readJsonResponse(response)) as ReportCompareResponse | { detail?: string } | null;

        if (!response.ok || !body || !('compare_access' in body)) {
          const detail = body && 'detail' in body && typeof body.detail === 'string' ? body.detail : 'Unable to load compare data.';
          throw new Error(detail);
        }

        if (!cancelled) {
          setCompare(body);
        }
      } catch (compareError) {
        if (!cancelled) {
          const message = compareError instanceof Error ? compareError.message : 'Unable to load compare data.';
          setError(message);
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }

    void loadCompare();

    return () => {
      cancelled = true;
    };
  }, [user, jobA, jobB, loading, credits?.is_admin, adminPreviewTier]);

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

  const access = useMemo((): CompareAccess => {
    if (credits?.is_admin && adminPreviewTier) {
      return buildReportAccessFields(adminPreviewTier).version_compare as CompareAccess;
    }
    return compare?.compare_access ?? 'none';
  }, [compare?.compare_access, credits?.is_admin, adminPreviewTier]);
  const scoreDelta = compare?.score_delta;
  const keywordDiff = compare?.keyword_diff;
  const gapDiff = compare?.gap_diff;
  const narrative = compare?.narrative;

  return (
    <StepShell
      stepIndex={0}
      eyebrow="Compare"
      title="Report version compare"
      description="See how your resume read changed between two reports — score movement, keywords, and gaps."
    >
      <section className="compare-page">
        {isLoading ? <p className="field-group__message">Loading compare data...</p> : null}
        {error ? <p className="field-group__message field-group__message--error">{error}</p> : null}

        {!isLoading && !error && compare ? (
          <>
            <div className="compare-page__meta-bar">
              <p>
                Comparing <code>{truncateJobId(compare.job_a)}</code> → <code>{truncateJobId(compare.job_b)}</code>
              </p>
              <p className="compare-page__tiers">
                {compare.report_tier_a} → {compare.report_tier_b}
                {credits?.is_admin && adminPreviewTier ? ` · Admin preview: ${adminPreviewTier}` : null}
                {access === 'full' ? ' · Premium narrative unlocked' : access === 'score_delta' ? ' · Score & diff view' : ' · Preview only'}
              </p>
            </div>

            {access === 'none' ? (
              <CompareLockedSection
                title="Unlock compare insights"
                description="Upgrade to Basic or above on your next report to see score movement, keyword diffs, and gap changes between versions."
                unlockLabel="Trial compare locked"
              >
                <div className="compare-page__grid compare-page__grid--teaser">
                  <article className="compare-page__card">
                    <p className="eyebrow">Score delta</p>
                    <p className="compare-page__score">+??%</p>
                  </article>
                  <article className="compare-page__card">
                    <p className="eyebrow">Keywords gained</p>
                    <p className="compare-page__score">{keywordDiff?.keywords_gained_count ?? '?'}</p>
                  </article>
                  <article className="compare-page__card">
                    <p className="eyebrow">Gaps resolved</p>
                    <p className="compare-page__score">{keywordDiff?.gaps_resolved_count ?? gapDiff?.gaps_resolved_count ?? '?'}</p>
                  </article>
                </div>
              </CompareLockedSection>
            ) : (
              <>
                <section className="compare-page__section" aria-label="Score delta">
                  <div className="section-intro compare-page__section-intro">
                    <p className="eyebrow">Score delta</p>
                    <h2>Fit movement from A to B</h2>
                  </div>
                  <div className="compare-page__grid">
                    <article className="compare-page__card">
                      <p className="eyebrow">Report A</p>
                      <code className="compare-page__job-id">{compare.job_a}</code>
                      <p className="compare-page__score">{scoreDelta?.combined_a_pct ?? 'n/a'}%</p>
                      <p className="compare-page__label">{scoreDelta?.fit_label_a ?? 'N/A'}</p>
                      <Link href={`/report?job_id=${encodeURIComponent(compare.job_a)}`} className="button button--ghost">
                        Open report
                      </Link>
                    </article>

                    <article className="compare-page__card compare-page__card--delta">
                      <p className="eyebrow">Combined delta</p>
                      <p className="compare-page__delta">{formatDelta(scoreDelta?.combined_delta_pct ?? null)}</p>
                      <p className="compare-page__meta">Match {formatDelta(scoreDelta?.match_delta_pct ?? null)}</p>
                      <p className="compare-page__meta">Alignment {formatDelta(scoreDelta?.alignment_delta_pct ?? null)}</p>
                    </article>

                    <article className="compare-page__card">
                      <p className="eyebrow">Report B</p>
                      <code className="compare-page__job-id">{compare.job_b}</code>
                      <p className="compare-page__score">{scoreDelta?.combined_b_pct ?? 'n/a'}%</p>
                      <p className="compare-page__label">{scoreDelta?.fit_label_b ?? 'N/A'}</p>
                      <Link href={`/report?job_id=${encodeURIComponent(compare.job_b)}`} className="button button--ghost">
                        Open report
                      </Link>
                    </article>
                  </div>
                </section>

                <section className="compare-page__section" aria-label="Keyword diff">
                  <div className="section-intro compare-page__section-intro">
                    <p className="eyebrow">Keyword diff</p>
                    <h2>Matched keyword movement</h2>
                  </div>
                  <div className="compare-page__diff-grid">
                    <CompareKeywordList title="Keywords gained in B" items={keywordDiff?.keywords_gained ?? []} tone="gain" />
                    <CompareKeywordList title="Keywords lost in B" items={keywordDiff?.keywords_lost ?? []} tone="loss" />
                  </div>
                </section>

                <section className="compare-page__section" aria-label="Gap diff">
                  <div className="section-intro compare-page__section-intro">
                    <p className="eyebrow">Gap diff</p>
                    <h2>Requirement gap movement</h2>
                  </div>
                  <div className="compare-page__diff-grid">
                    <CompareKeywordList title="Gaps resolved in B" items={gapDiff?.gaps_resolved ?? []} tone="gain" />
                    <CompareKeywordList title="New gaps in B" items={gapDiff?.gaps_new ?? []} tone="loss" />
                  </div>
                </section>
              </>
            )}

            <section className="compare-page__section" aria-label="Why v2 is better">
              <div className="section-intro compare-page__section-intro">
                <p className="eyebrow">Narrative compare</p>
                <h2>Why Report B reads differently</h2>
              </div>

              {access === 'full' && narrative?.status === 'ready' && narrative.content ? (
                <article className="compare-page__narrative">
                  <p>{narrative.content.narrative}</p>
                  {narrative.content.summary_points?.length ? (
                    <ul className="compare-page__summary-points">
                      {narrative.content.summary_points.map((point) => (
                        <li key={point}>{point}</li>
                      ))}
                    </ul>
                  ) : null}
                  {narrative.source ? <p className="compare-page__meta">Source: {narrative.source}</p> : null}
                </article>
              ) : (
                <CompareLockedSection
                  title="Full “why v2 is better” narrative"
                  description="Premium reports unlock a Gemini-written narrative explaining score, keyword, and gap movement between versions."
                  unlockLabel={access === 'none' ? 'Compare locked' : 'Premium narrative locked'}
                >
                  <article className="compare-page__narrative compare-page__narrative--teaser">
                    <p>{narrative?.teaser?.narrative ?? narrative?.content?.narrative ?? 'Upgrade to Premium on a report to unlock the full compare narrative.'}</p>
                    {(narrative?.teaser?.summary_points ?? narrative?.content?.summary_points)?.length ? (
                      <ul className="compare-page__summary-points">
                        {(narrative?.teaser?.summary_points ?? narrative?.content?.summary_points)?.map((point) => (
                          <li key={point}>{point}</li>
                        ))}
                      </ul>
                    ) : null}
                  </article>
                </CompareLockedSection>
              )}
            </section>

            <p className="compare-page__note">
              Compare pricing for standalone purchases may change — for now, full narrative compare ships with Premium reports.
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
