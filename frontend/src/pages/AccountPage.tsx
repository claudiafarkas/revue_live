import Link from 'next/link';
import { useRouter } from 'next/router';
import { useEffect, useMemo, useState } from 'react';
import { buildPreviewHtml, type ReportContent } from './ReportPage';
import { AdminTierSwitcher } from '../components/AdminTierSwitcher';
import { BuyCreditsModal } from '../components/BuyCreditsModal';
import { CreditBreakdown } from '../components/CreditBreakdown';
import { PricingPlansPanel } from '../components/PricingPlansPanel';
import { StepShell } from '../components/StepShell';
import { UsageCounter } from '../components/UsageCounter';
import { useAuth } from '../context/AuthContext';
import { useCredits } from '../context/CreditsContext';
import { useAdminReportTierPreview } from '../hooks/useAdminReportTierPreview';
import type { ReportTier } from '../types/credits';
import { formatAverageFitScore } from '../utils/fitMetrics';
import { authenticatedApiFetch, readJsonResponse } from '../utils/api';

type HistoryItem = {
  job_id: string;
  workflow_date: string | null;
  resume_name: string | null;
  job_family_name: string | null;
  report_tier: ReportTier;
  expires_at: string | null;
  fit_overview: {
    match_score: number | null;
    fit_level: string | null;
    alignment_similarity: number | null;
  };
  report_preview: {
    overview: string;
    strengths_summary: string;
    gaps_summary: string;
    recommendations: string[];
  };
};

type CreditTransaction = {
  id: number;
  amount: number;
  transaction_type: string;
  bundle_id: string | null;
  report_job_id: string | null;
  description: string | null;
  created_at: string;
};

function formatDate(value: string | null | undefined): string {
  if (!value) {
    return 'n/a';
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return 'n/a';
  }
  return date.toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
}

function formatPlanStatus(credits: {
  free_reports_remaining: number;
  credit_balance: number;
  trial_reports_included: number;
  is_admin?: boolean;
} | null) {
  if (!credits) {
    return 'Loading...';
  }

  if (credits.is_admin) {
    return 'Admin — unlimited trial reports';
  }

  if (credits.free_reports_remaining > 0) {
    return `Free trial (${credits.free_reports_remaining} of ${credits.trial_reports_included} reports remaining)`;
  }

  const balance = credits.credit_balance;
  return `${balance} credit${balance === 1 ? '' : 's'} available`;
}

function formatTierLabel(tier: ReportTier): string {
  if (tier === 'trial') {
    return 'Trial';
  }
  return tier.charAt(0).toUpperCase() + tier.slice(1);
}

function formatCombinedFitScore(item: HistoryItem): string {
  const match = item.fit_overview.match_score;
  const alignment = item.fit_overview.alignment_similarity;
  if (typeof match === 'number' && typeof alignment === 'number') {
    return formatAverageFitScore(match, alignment);
  }
  return 'n/a';
}

function formatExpiryStatus(item: HistoryItem): string | null {
  if (item.report_tier === 'premium') {
    return null;
  }
  if (item.report_tier === 'trial') {
    return 'Session only';
  }
  if (!item.expires_at) {
    return null;
  }

  const expiresAt = new Date(item.expires_at);
  if (Number.isNaN(expiresAt.getTime())) {
    return null;
  }

  const now = Date.now();
  const msRemaining = expiresAt.getTime() - now;
  if (msRemaining <= 0) {
    return 'Expired';
  }

  const daysRemaining = Math.ceil(msRemaining / (1000 * 60 * 60 * 24));
  if (daysRemaining <= 7) {
    return `Expires in ${daysRemaining} day${daysRemaining === 1 ? '' : 's'}`;
  }

  return `Expires ${formatDate(item.expires_at)}`;
}

function formatTransactionType(value: string): string {
  return value.replace(/_/g, ' ');
}

function formatTransactionAmount(amount: number): string {
  const prefix = amount > 0 ? '+' : '';
  return `${prefix}${amount} credit${Math.abs(amount) === 1 ? '' : 's'}`;
}

function compareSelectionLabel(item: HistoryItem): string {
  return item.job_family_name || item.resume_name || 'Premium report';
}

export function AccountPage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const { credits, loading: creditsLoading, refreshCredits } = useCredits();
  const { previewTier: adminPreviewTier } = useAdminReportTierPreview();
  const [activeTab, setActiveTab] = useState<'profile' | 'history' | 'plans'>('profile');
  const [buyCreditsOpen, setBuyCreditsOpen] = useState(false);
  const [purchaseNotice, setPurchaseNotice] = useState('');

  useEffect(() => {
    const tab = router.query.tab;
    if (tab === 'plans' || tab === 'history' || tab === 'profile') {
      setActiveTab(tab);
    }
    if (router.query.buy === '1') {
      setBuyCreditsOpen(true);
    }

    const purchase = router.query.purchase;
    if (purchase === 'success') {
      setActiveTab('plans');
      setPurchaseNotice('Payment received. Credits may take a few seconds to appear.');
      void refreshCredits();
      const retryTimer = window.setTimeout(() => {
        void refreshCredits();
      }, 4000);
      return () => {
        window.clearTimeout(retryTimer);
      };
    }
    if (purchase === 'cancelled') {
      setActiveTab('plans');
      setPurchaseNotice('Checkout was cancelled. No charges were made.');
    }
  }, [router.query.tab, router.query.buy, router.query.purchase, refreshCredits]);

  const [historyItems, setHistoryItems] = useState<HistoryItem[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState('');
  const [transactions, setTransactions] = useState<CreditTransaction[]>([]);
  const [transactionsLoading, setTransactionsLoading] = useState(false);
  const [transactionsError, setTransactionsError] = useState('');
  const [previewLoadingJobId, setPreviewLoadingJobId] = useState<string | null>(null);
  const [previewError, setPreviewError] = useState('');
  const [selectedCompareIds, setSelectedCompareIds] = useState<string[]>([]);

  const hasPremiumReports = useMemo(
    () => historyItems.some((item) => item.report_tier === 'premium'),
    [historyItems],
  );

  const canUseCompare = useMemo(() => {
    if (!hasPremiumReports) {
      return false;
    }
    if (credits?.is_admin) {
      return adminPreviewTier === 'premium';
    }
    return true;
  }, [hasPremiumReports, credits?.is_admin, adminPreviewTier]);

  useEffect(() => {
    if (!canUseCompare) {
      setSelectedCompareIds([]);
    }
  }, [canUseCompare]);

  useEffect(() => {
    if (loading) {
      return;
    }

    if (!user) {
      void router.replace('/login?next=account');
    }
  }, [loading, user, router]);

  useEffect(() => {
    if (!user) {
      return;
    }

    let cancelled = false;

    async function loadHistory() {
      setHistoryLoading(true);
      try {
        const response = await authenticatedApiFetch('/report/history');
        const body = (await readJsonResponse(response)) as { items?: HistoryItem[]; detail?: string } | null;
        if (!response.ok) {
          const detail = body && typeof body.detail === 'string' ? body.detail : 'Unable to load workflow history.';
          throw new Error(detail);
        }

        if (cancelled) {
          return;
        }

        setHistoryItems(Array.isArray(body?.items) ? body.items : []);
        setHistoryError('');
      } catch (historyLoadError) {
        if (cancelled) {
          return;
        }
        const message = historyLoadError instanceof Error ? historyLoadError.message : 'Unable to load workflow history.';
        setHistoryError(message);
      } finally {
        if (!cancelled) {
          setHistoryLoading(false);
        }
      }
    }

    loadHistory();

    return () => {
      cancelled = true;
    };
  }, [user]);

  useEffect(() => {
    if (!user || activeTab !== 'plans') {
      return;
    }

    let cancelled = false;

    async function loadTransactions() {
      setTransactionsLoading(true);
      try {
        const response = await authenticatedApiFetch('/user/transactions');
        const body = (await readJsonResponse(response)) as { items?: CreditTransaction[]; detail?: string } | null;
        if (!response.ok) {
          const detail = body && typeof body.detail === 'string' ? body.detail : 'Unable to load transaction history.';
          throw new Error(detail);
        }

        if (cancelled) {
          return;
        }

        setTransactions(Array.isArray(body?.items) ? body.items : []);
        setTransactionsError('');
      } catch (transactionLoadError) {
        if (cancelled) {
          return;
        }
        const message =
          transactionLoadError instanceof Error ? transactionLoadError.message : 'Unable to load transaction history.';
        setTransactionsError(message);
      } finally {
        if (!cancelled) {
          setTransactionsLoading(false);
        }
      }
    }

    loadTransactions();

    return () => {
      cancelled = true;
    };
  }, [user, activeTab]);

  if (loading || !user) {
    return (
      <StepShell
        stepIndex={0}
        eyebrow="Account"
        title="Loading account"
        description="Checking your secure session."
      >
        <section className="form-panel auth-panel">
          <p className="field-group__message">Please wait...</p>
        </section>
      </StepShell>
    );
  }

  async function openWorkflowPreview(jobId: string) {
    const win = window.open('', '_blank', 'width=1100,height=820');
    if (!win) {
      setPreviewError('Unable to open preview window. Please allow popups and retry.');
      return;
    }

    setPreviewError('');
    setPreviewLoadingJobId(jobId);

    try {
      const response = await authenticatedApiFetch(`/report/${encodeURIComponent(jobId)}/content`);
      const body = (await readJsonResponse(response)) as ReportContent | { detail?: string } | null;
      if (!response.ok) {
        const detail = body && 'detail' in body && typeof body.detail === 'string' ? body.detail : 'Unable to load report preview.';
        throw new Error(detail);
      }

      let resumePdfObjectUrl: string | undefined;
      try {
        const resumeResponse = await authenticatedApiFetch(`/report/${encodeURIComponent(jobId)}/resume-file`);
        if (resumeResponse.ok) {
          const blob = await resumeResponse.blob();
          if (blob.size > 0) {
            resumePdfObjectUrl = URL.createObjectURL(blob);
          }
        }
      } catch {
        // Keep preview functional even if resume file retrieval fails.
      }

      const html = buildPreviewHtml(body as ReportContent, resumePdfObjectUrl);
      const previewBlob = new Blob([html], { type: 'text/html;charset=utf-8' });
      const previewUrl = URL.createObjectURL(previewBlob);
      win.location.replace(previewUrl);

      win.addEventListener('beforeunload', () => {
        URL.revokeObjectURL(previewUrl);
        if (resumePdfObjectUrl) {
          URL.revokeObjectURL(resumePdfObjectUrl);
        }
      });
    } catch (previewLoadError) {
      win.close();
      const message = previewLoadError instanceof Error ? previewLoadError.message : 'Unable to load report preview.';
      setPreviewError(message);
    } finally {
      setPreviewLoadingJobId(null);
    }
  }

  function toggleCompareSelection(jobId: string) {
    setSelectedCompareIds((current) => {
      if (current.includes(jobId)) {
        return current.filter((id) => id !== jobId);
      }
      if (current.length >= 2) {
        return [current[1], jobId];
      }
      return [...current, jobId];
    });
  }

  function handleCompareSelected() {
    if (selectedCompareIds.length !== 2) {
      return;
    }
    const [a, b] = selectedCompareIds;
    void router.push(`/compare?a=${encodeURIComponent(a)}&b=${encodeURIComponent(b)}`);
  }

  const onTrial = credits?.is_admin || (credits?.free_reports_remaining ?? 0) > 0;

  return (
    <StepShell
      className="step-layout--account"
      stepIndex={0}
      eyebrow="Account"
      title="Your account"
      description="Manage your profile details and review your past workflow reports."
    >
      <BuyCreditsModal isOpen={buyCreditsOpen} credits={credits} onClose={() => setBuyCreditsOpen(false)} />

      <section className="account-main">
        <div className="account-tabbar" role="tablist" aria-label="Account sections">
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'profile'}
            className={`account-tab${activeTab === 'profile' ? ' account-tab--active' : ''}`}
            onClick={() => setActiveTab('profile')}
          >
            Profile
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'history'}
            className={`account-tab${activeTab === 'history' ? ' account-tab--active' : ''}`}
            onClick={() => setActiveTab('history')}
          >
            Workflow History
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'plans'}
            className={`account-tab${activeTab === 'plans' ? ' account-tab--active' : ''}`}
            onClick={() => setActiveTab('plans')}
          >
            Plans
          </button>
        </div>

        {activeTab === 'profile' ? (
          <section className="account-view" aria-label="Profile details">
            <div className="account-credit-card">
              <div>
                <p className="eyebrow">Credits</p>
                <p className="account-credit-card__balance">
                  {onTrial && !credits?.is_admin
                    ? `${credits?.free_reports_remaining ?? 0} free report${(credits?.free_reports_remaining ?? 0) === 1 ? '' : 's'} left`
                    : `${credits?.credit_balance ?? 0} credit${(credits?.credit_balance ?? 0) === 1 ? '' : 's'} available`}
                </p>
                <CreditBreakdown variant="inline" className="account-credit-card__breakdown" />
              </div>
              <button type="button" className="button button--primary" onClick={() => setBuyCreditsOpen(true)}>
                Buy credits
              </button>
            </div>

            <div className="account-kv">
              <span className="account-kv__label">Email</span>
              <p>{user.email || 'No email available'}</p>
            </div>

            <div className="account-kv">
              <span className="account-kv__label">User ID</span>
              <p>{user.user_id}</p>
            </div>

            <div className="account-kv">
              <span className="account-kv__label">Plan</span>
              <p>{formatPlanStatus(credits)}</p>
            </div>

            <div className="account-kv">
              <span className="account-kv__label">Authentication</span>
              <p>Email + password (local account)</p>
            </div>

            <div className="account-kv">
              <span className="account-kv__label">Session Status</span>
              <p>Signed in</p>
            </div>

            <AdminTierSwitcher />
          </section>
        ) : activeTab === 'history' ? (
          <section className="account-view account-history" aria-label="Workflow history">
            <p className="account-history__intro">
              Review past reports, open a preview, or compare two Premium reports side by side.
            </p>

            {canUseCompare ? (
              <div className="account-history__compare-bar">
                <p>Select two Premium reports to compare scores, keywords, gaps, and the full narrative.</p>
                <button
                  type="button"
                  className="button button--primary"
                  disabled={selectedCompareIds.length !== 2}
                  onClick={handleCompareSelected}
                >
                  Compare selected
                </button>
              </div>
            ) : null}

            {historyError ? <p className="field-group__message field-group__message--error">{historyError}</p> : null}
            {previewError ? <p className="field-group__message field-group__message--error">{previewError}</p> : null}
            {historyLoading ? <p className="field-group__message">Loading workflow history...</p> : null}
            {!historyLoading && !historyItems.length ? (
              <p className="field-group__message">No completed workflows yet.</p>
            ) : null}

            {historyItems.length ? (
              <div className="account-history__table-wrap">
                <table className="account-history__table">
                  <thead>
                    <tr>
                      {canUseCompare ? <th scope="col" className="account-history__col-compare">Compare</th> : null}
                      <th scope="col" className="account-history__col-date">Date</th>
                      <th scope="col" className="account-history__col-tier">Tier</th>
                      <th scope="col" className="account-history__col-resume">Resume</th>
                      <th scope="col" className="account-history__col-job-family">Job Family</th>
                      <th scope="col" className="account-history__col-fit">Fit Overview</th>
                      <th scope="col" className="account-history__col-storage">Storage</th>
                      <th scope="col" className="account-history__col-actions">Report</th>
                    </tr>
                  </thead>
                  <tbody>
                    {historyItems.map((item) => {
                      const expiryStatus = formatExpiryStatus(item);
                      const isPremium = item.report_tier === 'premium';

                      return (
                        <tr key={item.job_id}>
                          {canUseCompare ? (
                            <td className="account-history__col-compare">
                              {isPremium ? (
                                <input
                                  type="checkbox"
                                  className="account-history__compare-check"
                                  checked={selectedCompareIds.includes(item.job_id)}
                                  aria-label={`Select ${compareSelectionLabel(item)} for compare`}
                                  onChange={() => toggleCompareSelection(item.job_id)}
                                />
                              ) : (
                                <span className="account-history__compare-na" aria-hidden="true">
                                  —
                                </span>
                              )}
                            </td>
                          ) : null}
                          <td className="account-history__col-date">{formatDate(item.workflow_date)}</td>
                          <td className="account-history__col-tier">
                            <span className={`account-history__tier account-history__tier--${item.report_tier}`}>
                              {formatTierLabel(item.report_tier)}
                            </span>
                          </td>
                          <td className="account-history__col-resume">{item.resume_name || 'n/a'}</td>
                          <td className="account-history__col-job-family">{item.job_family_name || 'n/a'}</td>
                          <td className="account-history__col-fit">
                            <div className="account-history__fit">
                              <strong className="account-history__fit-score">{formatCombinedFitScore(item)}</strong>
                              <span className="account-history__fit-level">
                                {item.fit_overview.fit_level ? item.fit_overview.fit_level.toUpperCase() : 'N/A'}
                              </span>
                            </div>
                          </td>
                          <td className="account-history__col-storage">
                            {isPremium ? (
                              <span className="account-history__badge account-history__badge--permanent">Permanent</span>
                            ) : expiryStatus ? (
                              <span
                                className={`account-history__badge account-history__badge--expiry${
                                  expiryStatus.startsWith('Expires in') ? ' account-history__badge--expiry-warning' : ''
                                }${expiryStatus === 'Expired' ? ' account-history__badge--expired' : ''}`}
                              >
                                {expiryStatus}
                              </span>
                            ) : (
                              '—'
                            )}
                          </td>
                          <td className="account-history__col-actions">
                            <div className="account-history__actions">
                              <Link href={`/report?job_id=${encodeURIComponent(item.job_id)}`} className="button button--ghost account-history__open">
                                Open
                              </Link>
                              <button
                                type="button"
                                className="button button--ghost account-history__preview"
                                disabled={previewLoadingJobId === item.job_id}
                                onClick={() => {
                                  void openWorkflowPreview(item.job_id);
                                }}
                              >
                                {previewLoadingJobId === item.job_id ? 'Opening...' : 'Preview'}
                              </button>
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : null}
          </section>
        ) : (
          <section className="account-view account-plans" aria-label="Available plans">
            {purchaseNotice ? (
              <p className="field-group__message account-plans__purchase-notice">{purchaseNotice}</p>
            ) : null}

            <div className="account-credit-card account-credit-card--plans">
              <div>
                <p className="eyebrow">Your balance</p>
                <p className="account-credit-card__balance">
                  {onTrial && !credits?.is_admin
                    ? `${credits?.free_reports_remaining ?? 0} free report${(credits?.free_reports_remaining ?? 0) === 1 ? '' : 's'} left`
                    : `${credits?.credit_balance ?? 0} credit${(credits?.credit_balance ?? 0) === 1 ? '' : 's'} available`}
                </p>
                <UsageCounter credits={credits} loading={creditsLoading} variant="inline" />
              </div>
              <button type="button" className="button button--primary" onClick={() => setBuyCreditsOpen(true)}>
                Buy credits
              </button>
            </div>

            <CreditBreakdown variant="panel" />

            <div className="pricing-trial-banner account-plans__trial-banner" aria-label="Free trial status">
              <div>
                <p className="eyebrow">Free trial</p>
                <h2>
                  {credits?.is_admin
                    ? 'Admin access — unlimited trial reports'
                    : credits && credits.free_reports_remaining > 0
                    ? `${credits.free_reports_remaining} free report${credits.free_reports_remaining === 1 ? '' : 's'} left`
                    : 'Trial complete — buy credits to continue'}
                </h2>
                <p className="lede">
                  {credits?.is_admin
                    ? 'Your account is on the dev admin allowlist. Trial usage is not decremented while you build and test the site.'
                    : credits && credits.free_reports_remaining > 0
                    ? 'Every trial report includes the full Revue Report experience — same content as Basic — with up to 3 job postings per report.'
                    : 'You have used all free trial reports. Choose Basic, Mid, or Premium when you start your next workflow, or buy a credit bundle below.'}
                </p>
              </div>
            </div>

            <PricingPlansPanel showSectionIntro={false} onBuyCredits={() => setBuyCreditsOpen(true)} />

            <div className="account-transactions" aria-label="Transaction history">
              <div className="section-intro account-transactions__intro">
                <p className="eyebrow">Transaction history</p>
                <h2>Credit activity</h2>
                <p className="lede lede--full-span">
                  Purchases, spends, and upgrades recorded in your account ledger.
                </p>
              </div>

              {transactionsError ? (
                <p className="field-group__message field-group__message--error">{transactionsError}</p>
              ) : null}
              {transactionsLoading ? <p className="field-group__message">Loading transactions...</p> : null}
              {!transactionsLoading && !transactions.length ? (
                <p className="field-group__message">No credit transactions yet.</p>
              ) : null}

              {transactions.length ? (
                <div className="account-transactions__table-wrap">
                  <table className="account-transactions__table">
                    <thead>
                      <tr>
                        <th scope="col">Date</th>
                        <th scope="col">Type</th>
                        <th scope="col">Amount</th>
                        <th scope="col">Details</th>
                      </tr>
                    </thead>
                    <tbody>
                      {transactions.map((transaction) => (
                        <tr key={transaction.id}>
                          <td>{formatDate(transaction.created_at)}</td>
                          <td>{formatTransactionType(transaction.transaction_type)}</td>
                          <td>{formatTransactionAmount(transaction.amount)}</td>
                          <td>
                            {transaction.description ||
                              transaction.report_job_id ||
                              transaction.bundle_id ||
                              '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : null}
            </div>
          </section>
        )}
      </section>
    </StepShell>
  );
}
