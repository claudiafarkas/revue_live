import Link from 'next/link';
import { useRouter } from 'next/router';
import { useEffect, useMemo, useState } from 'react';
import { buildPreviewHtml, type ReportContent } from './ReportPage';
import { AdminTierSwitcher } from '../components/AdminTierSwitcher';
import { BuyCreditsModal } from '../components/BuyCreditsModal';
import { CreditActivityPanel } from '../components/CreditActivityPanel';
import { CreditBreakdown } from '../components/CreditBreakdown';
import { PricingPlansPanel } from '../components/PricingPlansPanel';
import { UsageCounter } from '../components/UsageCounter';
import { useAuth } from '../context/AuthContext';
import { useCredits } from '../context/CreditsContext';
import { useAdminReportTierPreview } from '../hooks/useAdminReportTierPreview';
import type { ReportTier } from '../types/credits';
import { formatAverageFitScore } from '../utils/fitMetrics';
import { readBlobAsDataUrl } from '../utils/pdfFile';
import { authenticatedApiFetch, readJsonResponse } from '../utils/api';
import { formatAuthError, getPasswordResetSentMessage, isNetworkFetchError, isResetRateLimitError } from '../utils/supabaseAuth';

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
  const { user, loading, deleteAccount, sendPasswordResetEmail } = useAuth();
  const { credits, loading: creditsLoading, refreshCredits } = useCredits();
  const { previewTier: adminPreviewTier } = useAdminReportTierPreview();
  const [activeTab, setActiveTab] = useState<'profile' | 'history' | 'plans'>('profile');
  const [buyCreditsOpen, setBuyCreditsOpen] = useState(false);
  const [purchaseNotice, setPurchaseNotice] = useState('');
  const [passwordResetMessage, setPasswordResetMessage] = useState('');
  const [passwordResetError, setPasswordResetError] = useState('');
  const [showPasswordResetHint, setShowPasswordResetHint] = useState(false);
  const [isSendingPasswordReset, setIsSendingPasswordReset] = useState(false);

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
  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false);
  const [isDeletingAccount, setIsDeletingAccount] = useState(false);
  const [deleteAccountError, setDeleteAccountError] = useState('');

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
        if (isNetworkFetchError(message)) {
          setHistoryItems([]);
          setHistoryError('');
        } else {
          setHistoryError(message);
        }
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
        if (isNetworkFetchError(message)) {
          setTransactions([]);
          setTransactionsError('');
        } else {
          setTransactionsError(message);
        }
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
      <section className="account-page account-page--loading">
        <p className="field-group__message">Loading account...</p>
      </section>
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

      let resumePdfDataUrl: string | undefined;
      try {
        const resumeResponse = await authenticatedApiFetch(`/report/${encodeURIComponent(jobId)}/resume-file`);
        if (resumeResponse.ok) {
          const blob = await resumeResponse.blob();
          if (blob.size > 0) {
            resumePdfDataUrl = await readBlobAsDataUrl(blob);
          }
        }
      } catch {
        // Keep preview functional even if resume file retrieval fails.
      }

      const html = buildPreviewHtml(body as ReportContent, resumePdfDataUrl);
      const previewBlob = new Blob([html], { type: 'text/html;charset=utf-8' });
      const previewUrl = URL.createObjectURL(previewBlob);
      win.location.replace(previewUrl);

      win.addEventListener('beforeunload', () => {
        URL.revokeObjectURL(previewUrl);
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

  async function handleDeleteAccount() {
    setDeleteAccountError('');
    setIsDeletingAccount(true);

    try {
      await deleteAccount();
      await router.replace('/');
    } catch (deleteError) {
      const message = deleteError instanceof Error ? deleteError.message : 'Unable to delete account.';
      setDeleteAccountError(message);
    } finally {
      setIsDeletingAccount(false);
    }
  }

  async function handleSendPasswordResetEmail() {
    if (!user?.email) {
      return;
    }

    setPasswordResetError('');
    setPasswordResetMessage('');
    setShowPasswordResetHint(false);
    setIsSendingPasswordReset(true);

    try {
      await sendPasswordResetEmail(user.email);
      setPasswordResetMessage(getPasswordResetSentMessage());
      setShowPasswordResetHint(true);
    } catch (resetError) {
      setShowPasswordResetHint(isResetRateLimitError(resetError));
      setPasswordResetError(formatAuthError(resetError, 'reset'));
    } finally {
      setIsSendingPasswordReset(false);
    }
  }

  const onTrial = credits?.is_admin || (credits?.free_reports_remaining ?? 0) > 0;
  const accountDisplayName = user.email?.split('@')[0] || 'Your';

  const tabTitles = {
    profile: 'Account Settings',
    history: 'Workflow History',
    plans: 'Plans & Credits',
  } as const;

  return (
    <section className="account-page">
      <BuyCreditsModal isOpen={buyCreditsOpen} credits={credits} onClose={() => setBuyCreditsOpen(false)} />

      <div className="account-layout">
        <aside className="account-sidebar" aria-label="Account navigation">
          <h2 className="account-sidebar__title">{accountDisplayName}&apos;s Account</h2>
          <nav className="account-sidebar__nav" role="tablist" aria-label="Account sections">
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === 'profile'}
              className={`account-sidebar__link${activeTab === 'profile' ? ' account-sidebar__link--active' : ''}`}
              onClick={() => setActiveTab('profile')}
            >
              Account Settings
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === 'history'}
              className={`account-sidebar__link${activeTab === 'history' ? ' account-sidebar__link--active' : ''}`}
              onClick={() => setActiveTab('history')}
            >
              Workflow History
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === 'plans'}
              className={`account-sidebar__link${activeTab === 'plans' ? ' account-sidebar__link--active' : ''}`}
              onClick={() => setActiveTab('plans')}
            >
              Plans & Credits
            </button>
          </nav>
        </aside>

        <div className="account-layout__content">
          <h1 className="account-layout__title">{tabTitles[activeTab]}</h1>

        {activeTab === 'profile' ? (
          <section className="account-view account-view--settings" aria-label="Profile details">
            <section className="account-settings-section">
              <h2 className="account-settings-section__title">Credits</h2>
              <div className="account-settings-box">
                <div className="account-settings-row">
                  <span>Balance</span>
                  <span>
                    {onTrial && !credits?.is_admin
                      ? `${credits?.free_reports_remaining ?? 0} free report${(credits?.free_reports_remaining ?? 0) === 1 ? '' : 's'} left`
                      : `${credits?.credit_balance ?? 0} credit${(credits?.credit_balance ?? 0) === 1 ? '' : 's'} available`}
                  </span>
                </div>
                <div className="account-settings-row">
                  <span>Plan status</span>
                  <span>{formatPlanStatus(credits)}</span>
                </div>
              </div>
              <button type="button" className="button button--primary account-settings-section__action" onClick={() => setBuyCreditsOpen(true)}>
                Buy credits
              </button>
            </section>

            <section className="account-settings-section">
              <h2 className="account-settings-section__title">Contact Information</h2>
              <div className="account-settings-box">
                <div className="account-settings-row">
                  <span>Email</span>
                  <span>{user.email || 'No email available'}</span>
                </div>
              </div>
            </section>

            <section className="account-settings-section">
              <h2 className="account-settings-section__title">Account Details</h2>
              <div className="account-settings-box">
                <div className="account-settings-row">
                  <span>User ID</span>
                  <span>{user.user_id}</span>
                </div>
                <div className="account-settings-row">
                  <span>Authentication</span>
                  <span>Email + password</span>
                </div>
                <div className="account-settings-row">
                  <span>Session status</span>
                  <span>Signed in</span>
                </div>
              </div>
            </section>

            <section className="account-settings-section">
              <h2 className="account-settings-section__title">Password</h2>
              <div className="account-settings-box">
                <div className="account-settings-row">
                  <span>Password</span>
                  <span>••••••••</span>
                </div>
              </div>
              <button
                type="button"
                className="account-settings-section__text-link"
                onClick={() => void handleSendPasswordResetEmail()}
                disabled={isSendingPasswordReset}
              >
                {isSendingPasswordReset ? 'Sending reset link...' : 'Send password reset email'}
              </button>
              {passwordResetMessage ? (
                <p className="field-group__message">{passwordResetMessage}</p>
              ) : null}
              {showPasswordResetHint ? (
                <p className="field-group__message">
                  Click the link in the newest Revue.ai email from this browser. Gmail may stack messages in one
                  thread — older links will not work.
                </p>
              ) : null}
              {passwordResetError ? (
                <p className="field-group__message field-group__message--error">{passwordResetError}</p>
              ) : null}
            </section>

            <AdminTierSwitcher />

            {!credits?.is_admin ? (
              <section className="account-danger-zone" aria-label="Delete account">
                <div className="account-danger-zone__rule" aria-hidden="true" />
                <div className="account-danger-zone__panel">
                  <h2 className="account-danger-zone__title">Delete account</h2>
                  <p className="account-danger-zone__copy">
                    Permanently delete your Revue account, reports, uploaded resumes, and credit history. This cannot
                    be undone.
                  </p>

                  {deleteAccountError ? (
                    <p className="field-group__message field-group__message--error">{deleteAccountError}</p>
                  ) : null}

                  {deleteConfirmOpen ? (
                    <div className="account-danger-zone__confirm">
                      <p className="account-danger-zone__confirm-text">
                        Are you sure? All stored reports and account data will be removed permanently.
                      </p>
                      <div className="account-danger-zone__actions">
                        <button
                          type="button"
                          className="button button--danger"
                          disabled={isDeletingAccount}
                          onClick={() => void handleDeleteAccount()}
                        >
                          {isDeletingAccount ? 'Deleting account...' : 'Yes, delete my account'}
                        </button>
                        <button
                          type="button"
                          className="button button--ghost"
                          disabled={isDeletingAccount}
                          onClick={() => {
                            setDeleteConfirmOpen(false);
                            setDeleteAccountError('');
                          }}
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  ) : (
                    <button
                      type="button"
                      className="button button--danger"
                      onClick={() => {
                        setDeleteConfirmOpen(true);
                        setDeleteAccountError('');
                      }}
                    >
                      Delete account
                    </button>
                  )}
                </div>
                <div className="account-danger-zone__rule" aria-hidden="true" />
              </section>
            ) : null}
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

            <CreditActivityPanel
              transactions={transactions}
              loading={transactionsLoading}
              error={transactionsError}
              formatDate={formatDate}
              formatTransactionType={formatTransactionType}
              formatTransactionAmount={formatTransactionAmount}
            />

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

            <CreditBreakdown variant="panel" className="account-plans__credit-table" />

            <PricingPlansPanel showSectionIntro={false} onBuyCredits={() => setBuyCreditsOpen(true)} />
          </section>
        )}
        </div>
      </div>
    </section>
  );
}
