import Link from 'next/link';
import { useRouter } from 'next/router';
import { useEffect, useMemo, useState } from 'react';
import { StepShell } from '../components/StepShell';
import type { SharedReportResponse } from '../types/share';
import { publicApiFetch, readJsonResponse } from '../utils/publicApi';
import { formatPipelineStatus } from '../utils/status';
import {
  FIT_METRIC_SUBTITLES,
  FIT_SCORE_GUIDE_BODY,
  FIT_SCORE_GUIDE_TITLE,
  formatAverageFitScore,
} from '../utils/fitMetrics';

function toPercent(value: number | undefined): string {
  if (typeof value !== 'number' || Number.isNaN(value)) {
    return 'n/a';
  }
  return `${Math.round(value * 100)}%`;
}

type OverviewSection = {
  title: string;
  body?: string;
  items?: string[];
};

function buildSharedSections(overview: SharedReportResponse['overview']): OverviewSection[] {
  const summary = overview.summary || {};
  const highlights = overview.highlights || {};
  const narrative = overview.narrative || {};
  const recommendations = overview.recommendations || [];

  const strengths = (highlights.section_three_strengths || []).slice(0, 8);
  const missing = (highlights.missing_keywords || []).slice(0, 12);
  const tools = (highlights.tool_keywords || highlights.common_tools || []).slice(0, 10);

  const overviewText =
    narrative.overview ||
    `Overall fit currently reads as ${summary.fit_label || 'n/a'}, with a match score of ${toPercent(summary.match_score)} and an alignment similarity of ${toPercent(summary.embedding_similarity)}.`;

  const strengthsBody =
    narrative.strengths_summary ||
    (strengths.length
      ? `Your resume clearly addresses the following requirements from the postings: ${strengths.slice(0, 6).join(', ')}.`
      : 'No dominant strengths were detected in the current pass.');

  const gapsBody =
    narrative.gaps_summary ||
    (missing.length
      ? 'These signals appear more often in the postings than in your current resume language.'
      : 'No major missing or under-emphasized signals were detected.');

  return [
    { title: 'Overall Assessment', body: overviewText },
    {
      title: 'Most Common Tools and Requirements',
      items: tools,
      body: tools.length ? undefined : 'No recurring tools or terms were detected in the postings.',
    },
    {
      title: 'Where Your Resume Is Strongest',
      items: strengths,
      body: strengthsBody,
    },
    {
      title: 'What’s Missing or Under-Emphasized',
      items: missing,
      body: gapsBody,
    },
    {
      title: 'Recommended Next Steps',
      items: recommendations,
      body: recommendations.length ? undefined : 'No recommendations were generated.',
    },
  ];
}

function extractPrimaryRole(currentResumeRead?: string): string | null {
  if (!currentResumeRead?.trim()) {
    return null;
  }

  const match = currentResumeRead.match(
    /\b(?:reads(?:\s+most\s+clearly)?\s+as|as)\s+(?:an?|the)\s+([a-z][a-z0-9/\-\s]+?)(?:\s+profile\b|\s+role\b|\s+because\b|[.,;]|$)/i,
  );
  return match?.[1]?.trim() || null;
}

export function ShareReportPage() {
  const router = useRouter();
  const [sharedReport, setSharedReport] = useState<SharedReportResponse | null>(null);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(true);

  const shareToken = useMemo(() => {
    if (typeof router.query.token === 'string' && router.query.token) {
      return router.query.token;
    }
    return '';
  }, [router.query.token]);

  useEffect(() => {
    if (!shareToken) {
      return;
    }

    let cancelled = false;

    async function loadSharedReport() {
      setIsLoading(true);
      try {
        const response = await publicApiFetch(`/share/${encodeURIComponent(shareToken)}`);
        const body = (await readJsonResponse(response)) as SharedReportResponse | { detail?: string } | null;

        if (!response.ok) {
          const detail =
            body && 'detail' in body && typeof body.detail === 'string'
              ? body.detail
              : 'Unable to load shared report.';
          throw new Error(detail);
        }

        if (cancelled) {
          return;
        }

        setSharedReport(body as SharedReportResponse);
        setError('');
      } catch (loadError) {
        if (cancelled) {
          return;
        }
        const message = loadError instanceof Error ? loadError.message : 'Unable to load shared report.';
        setError(message);
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }

    loadSharedReport();

    return () => {
      cancelled = true;
    };
  }, [shareToken]);

  const sections = sharedReport ? buildSharedSections(sharedReport.overview) : [];
  const coreSections = sections.filter((section) => section.title !== 'Recommended Next Steps');
  const recommendationSection = sections.find((section) => section.title === 'Recommended Next Steps');
  const summary = sharedReport?.overview.summary || {};
  const combinedFitScore =
    typeof summary.match_score === 'number' && typeof summary.embedding_similarity === 'number'
      ? formatAverageFitScore(summary.match_score, summary.embedding_similarity)
      : 'n/a';
  const rolePositioning = sharedReport?.overview.narrative?.role_positioning;
  const primaryRole = extractPrimaryRole(rolePositioning?.current_resume_read);

  return (
    <StepShell
      className="step-layout--report step-layout--share"
      stepIndex={2}
      eyebrow="Shared report"
      title="Revue Report"
      description="A read-only overview shared from Revue.ai. Premium tabs and source documents are not included."
    >
      <div className="report-container share-report">
        <section className="report-meta share-report__meta">
          <div className="report-meta__identity">
            <p className="eyebrow">Shared overview</p>
            <p className="report-meta__id">Shared read-only overview</p>
            <p className="report-meta__status">
              {sharedReport
                ? formatPipelineStatus(sharedReport.status, sharedReport.stage)
                : isLoading
                  ? 'Loading shared report...'
                  : 'No report available.'}
            </p>
          </div>
        </section>

        {error ? <p className="field-group__message field-group__message--error">{error}</p> : null}

        {sharedReport ? (
          <>
            <section className="report-fit-overview">
              <p className="eyebrow report-fit-overview__label">Fit Overview</p>
              <div className="report-fit-formula">
                <article className="report-metric-card report-metric-card--score">
                  <p>1. Match Score</p>
                  <strong>{toPercent(summary.match_score)}</strong>
                  <span>{FIT_METRIC_SUBTITLES.matchScore}</span>
                </article>
                <span className="report-fit-formula__operator" aria-hidden="true">
                  +
                </span>
                <article className="report-metric-card report-metric-card--feature">
                  <p>2. Alignment Similarity</p>
                  <strong>{toPercent(summary.embedding_similarity)}</strong>
                  <span>{FIT_METRIC_SUBTITLES.alignmentSimilarity}</span>
                </article>
                <span className="report-fit-formula__operator" aria-hidden="true">
                  =
                </span>
                <article className="report-metric-card report-metric-card--fit report-metric-card--emphasis">
                  <p>3. Fit Level</p>
                  <strong>{summary.fit_label ? summary.fit_label.toUpperCase() : 'N/A'}</strong>
                  <span className="report-metric-card__combined">{combinedFitScore}</span>
                  <span>{FIT_METRIC_SUBTITLES.fitLevelCombined}</span>
                </article>
              </div>
              <div className="report-fit-overview__guide">
                <p className="report-fit-overview__guide-title">{FIT_SCORE_GUIDE_TITLE}</p>
                <p className="report-fit-overview__guide-body">{FIT_SCORE_GUIDE_BODY}</p>
              </div>
            </section>

            <section className="report-content">
              <div className="report-grid report-grid--single">
                {coreSections.map((section, index) => (
                  <article key={section.title} className="report-card report-card--bold">
                    <p className="eyebrow report-card__label">Section {String(index + 1).padStart(2, '0')}</p>
                    <h2 className="report-card__title">{section.title}</h2>
                    {section.items?.length ? (
                      <div className="report-tags">
                        {section.items.map((item) => (
                          <span key={`${section.title}-${item}`} className="report-tag">
                            {item}
                          </span>
                        ))}
                      </div>
                    ) : null}
                    {section.body
                      ? section.body.split('\n\n').map((paragraph, paragraphIndex) => (
                          <p
                            key={paragraphIndex}
                            className={
                              paragraphIndex === 0 ? 'report-card__body report-card__body--lede' : 'report-card__body'
                            }
                          >
                            {paragraph}
                          </p>
                        ))
                      : null}
                  </article>
                ))}
              </div>

              {recommendationSection ? (
                <article className="report-conclusion">
                  <p className="eyebrow report-card__label">Conclusion</p>
                  <h2 className="report-card__title report-card__title--conclusion">{recommendationSection.title}</h2>
                  {primaryRole || rolePositioning?.current_resume_read ? (
                    <section className="report-conclusion__snapshot">
                      <p className="report-role-guidance__eyebrow">At a glance</p>
                      {primaryRole ? (
                        <p className="report-conclusion__role-line">
                          Current read: <strong>{primaryRole}</strong>
                        </p>
                      ) : null}
                      {rolePositioning?.current_resume_read ? (
                        <p className="report-card__body">{rolePositioning.current_resume_read}</p>
                      ) : null}
                    </section>
                  ) : null}
                  {recommendationSection.items?.length ? (
                    <ul className="report-recommendations">
                      {recommendationSection.items.map((item) => (
                        <li key={item} className="report-recommendation">
                          {item}
                        </li>
                      ))}
                    </ul>
                  ) : recommendationSection.body ? (
                    <p className="report-card__body">{recommendationSection.body}</p>
                  ) : null}
                </article>
              ) : null}
            </section>
          </>
        ) : null}

        <section className="share-report__cta">
          <p className="share-report__cta-eyebrow">Want your own fit analysis?</p>
          <h2>Create your own Revue report — 1 free</h2>
          <p className="share-report__cta-copy">
            Upload your resume, paste job postings, and get a structured strengths-and-gaps report with a shareable link on
            every tier.
          </p>
          <div className="form-actions">
            <Link href="/signup" className="button button--primary">
              Start free
            </Link>
            <Link href="/login" className="button button--secondary">
              Sign in
            </Link>
          </div>
        </section>
      </div>
    </StepShell>
  );
}
