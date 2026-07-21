import { useRouter } from 'next/router';
import { FormEvent, useCallback, useEffect, useState } from 'react';
import { StepShell } from '../components/StepShell';
import { useAuth } from '../context/AuthContext';
import { useCredits } from '../context/CreditsContext';
import { authenticatedApiFetch, readJsonResponse } from '../utils/api';

type AdminTab = 'dashboard' | 'users' | 'reports' | 'transactions' | 'pipeline' | 'audit';

type DashboardMetrics = {
  total_users: number;
  reports_today: number;
  reports_this_week: number;
  credits_purchased: number;
  credit_revenue_note: string;
  trial_users: number;
  paid_report_users: number;
  trial_to_paid_users: number;
  trial_to_paid_conversion_rate: number | null;
};

type AdminUser = {
  user_uid: string;
  email: string | null;
  free_reports_remaining: number;
  credit_balance: number;
  updated_at: string | null;
};

type AdminReport = {
  job_id: string;
  user_uid: string | null;
  email: string | null;
  report_tier: string | null;
  status: string | null;
  stage: string | null;
  llm_enhanced: boolean | null;
  llm_status: string | null;
  llm_model: string | null;
  match_score: number | null;
  expires_at: string | null;
  generated_at: string | null;
};

type AdminTransaction = {
  id: number;
  user_uid: string;
  email: string | null;
  amount: number;
  transaction_type: string;
  description: string | null;
  created_at: string;
};

type PipelineFailure = {
  job_id: string;
  user_uid: string | null;
  email: string | null;
  report_tier: string | null;
  status: string | null;
  stage: string | null;
  updated_at: string | null;
};

type PipelineStats = {
  failures: PipelineFailure[];
  avg_processing_seconds: number | null;
  completed_report_count: number;
};

type AuditEntry = {
  id: number;
  admin_uid: string;
  admin_email: string | null;
  action: string;
  target_user_uid: string | null;
  details: Record<string, unknown> | null;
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
  return date.toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function formatPercent(value: number | null | undefined): string {
  if (typeof value !== 'number' || Number.isNaN(value)) {
    return 'n/a';
  }
  return `${Math.round(value * 100)}%`;
}

function formatDuration(seconds: number | null | undefined): string {
  if (typeof seconds !== 'number' || Number.isNaN(seconds)) {
    return 'n/a';
  }
  if (seconds < 60) {
    return `${Math.round(seconds)}s`;
  }
  const minutes = Math.floor(seconds / 60);
  const remainder = Math.round(seconds % 60);
  return `${minutes}m ${remainder}s`;
}

function formatMatchScore(value: number | null | undefined): string {
  if (typeof value !== 'number' || Number.isNaN(value)) {
    return 'n/a';
  }
  return `${Math.round(value * 100)}%`;
}

function llmHealthLabel(report: AdminReport): string {
  if (report.llm_enhanced === true) {
    return report.llm_model ? `OK (${report.llm_model})` : 'OK';
  }
  if (report.llm_status) {
    return report.llm_status;
  }
  return 'heuristic';
}

async function loadAdminJson<T>(path: string): Promise<T> {
  const response = await authenticatedApiFetch(path);
  const body = (await readJsonResponse(response)) as T | { detail?: string } | null;
  if (!response.ok) {
    const detail = body && typeof body === 'object' && 'detail' in body && typeof body.detail === 'string'
      ? body.detail
      : 'Admin request failed.';
    throw new Error(detail);
  }
  return body as T;
}

export function AdminPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useAuth();
  const { credits, loading: creditsLoading } = useCredits();
  const [activeTab, setActiveTab] = useState<AdminTab>('dashboard');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const [dashboard, setDashboard] = useState<DashboardMetrics | null>(null);
  const [userQuery, setUserQuery] = useState('');
  const [userResults, setUserResults] = useState<AdminUser[]>([]);
  const [selectedUser, setSelectedUser] = useState<AdminUser | null>(null);
  const [grantAmount, setGrantAmount] = useState('5');
  const [grantDescription, setGrantDescription] = useState('');
  const [grantMessage, setGrantMessage] = useState('');
  const [reports, setReports] = useState<AdminReport[]>([]);
  const [transactions, setTransactions] = useState<AdminTransaction[]>([]);
  const [pipelineStats, setPipelineStats] = useState<PipelineStats | null>(null);
  const [auditLog, setAuditLog] = useState<AuditEntry[]>([]);

  const isAdmin = Boolean(credits?.is_admin);

  useEffect(() => {
    if (authLoading || creditsLoading) {
      return;
    }
    if (!user) {
      void router.replace('/login?next=admin');
      return;
    }
    if (!isAdmin) {
      void router.replace('/');
    }
  }, [authLoading, creditsLoading, user, isAdmin, router]);

  const refreshTab = useCallback(async (tab: AdminTab) => {
    setLoading(true);
    setError('');
    try {
      if (tab === 'dashboard') {
        const data = await loadAdminJson<DashboardMetrics>('/admin/dashboard');
        setDashboard(data);
      } else if (tab === 'reports') {
        const data = await loadAdminJson<{ items: AdminReport[] }>('/admin/reports');
        setReports(data.items);
      } else if (tab === 'transactions') {
        const data = await loadAdminJson<{ items: AdminTransaction[] }>('/admin/credit-transactions');
        setTransactions(data.items);
      } else if (tab === 'pipeline') {
        const data = await loadAdminJson<PipelineStats>('/admin/pipeline-stats');
        setPipelineStats(data);
      } else if (tab === 'audit') {
        const data = await loadAdminJson<{ items: AuditEntry[] }>('/admin/audit-log');
        setAuditLog(data.items);
      }
    } catch (loadError) {
      const message = loadError instanceof Error ? loadError.message : 'Unable to load admin data.';
      setError(message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!isAdmin) {
      return;
    }
    if (activeTab === 'users') {
      return;
    }
    void refreshTab(activeTab);
  }, [activeTab, isAdmin, refreshTab]);

  async function handleUserSearch(event: FormEvent) {
    event.preventDefault();
    const query = userQuery.trim();
    if (!query) {
      return;
    }

    setLoading(true);
    setError('');
    setGrantMessage('');
    try {
      const data = await loadAdminJson<{ items: AdminUser[] }>(
        `/admin/users/search?q=${encodeURIComponent(query)}`,
      );
      setUserResults(data.items);
      setSelectedUser(data.items[0] ?? null);
    } catch (searchError) {
      const message = searchError instanceof Error ? searchError.message : 'User search failed.';
      setError(message);
    } finally {
      setLoading(false);
    }
  }

  async function handleGrantCredits(event: FormEvent) {
    event.preventDefault();
    if (!selectedUser) {
      return;
    }

    const amount = Number.parseInt(grantAmount, 10);
    if (!Number.isFinite(amount) || amount <= 0) {
      setGrantMessage('Enter a positive credit amount.');
      return;
    }

    setLoading(true);
    setGrantMessage('');
    setError('');
    try {
      const response = await authenticatedApiFetch(
        `/admin/users/${encodeURIComponent(selectedUser.user_uid)}/grant-credits`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            amount,
            description: grantDescription.trim() || undefined,
          }),
        },
      );
      const body = (await readJsonResponse(response)) as { credit_balance?: number; detail?: string } | null;
      if (!response.ok) {
        throw new Error(body?.detail || 'Credit grant failed.');
      }

      const newBalance = body?.credit_balance ?? selectedUser.credit_balance + amount;
      setGrantMessage(`Granted ${amount} credit(s). New balance: ${newBalance}.`);
      setSelectedUser({ ...selectedUser, credit_balance: newBalance });
      setUserResults((items) =>
        items.map((item) =>
          item.user_uid === selectedUser.user_uid ? { ...item, credit_balance: newBalance } : item,
        ),
      );
      setGrantDescription('');
    } catch (grantError) {
      const message = grantError instanceof Error ? grantError.message : 'Credit grant failed.';
      setGrantMessage(message);
    } finally {
      setLoading(false);
    }
  }

  if (authLoading || creditsLoading || !user || !isAdmin) {
    return (
      <StepShell
        stepIndex={0}
        eyebrow="Admin"
        title="Loading"
        description="Verifying admin access."
      >
        <section className="form-panel auth-panel">
          <p className="field-group__message">Please wait...</p>
        </section>
      </StepShell>
    );
  }

  return (
    <StepShell
      stepIndex={0}
      eyebrow="Admin"
      title="Operations console"
      description="Platform metrics, user support, and pipeline health. Not linked in public navigation."
    >
      <div className="account-main admin-main">
        <nav className="account-tabbar" aria-label="Admin sections">
          {([
            ['dashboard', 'Dashboard'],
            ['users', 'Users'],
            ['reports', 'Reports'],
            ['transactions', 'Credits'],
            ['pipeline', 'Pipeline'],
            ['audit', 'Audit log'],
          ] as const).map(([tab, label]) => (
            <button
              key={tab}
              type="button"
              className={`account-tab${activeTab === tab ? ' account-tab--active' : ''}`}
              onClick={() => setActiveTab(tab)}
            >
              {label}
            </button>
          ))}
        </nav>

        {error ? <p className="field-group__message field-group__message--error">{error}</p> : null}
        {loading ? <p className="field-group__message">Loading...</p> : null}

        {activeTab === 'dashboard' && dashboard ? (
          <section className="account-view admin-dashboard">
            <div className="admin-metrics-grid">
              <article className="admin-metric-card">
                <p className="admin-metric-card__label">Total users</p>
                <p className="admin-metric-card__value">{dashboard.total_users}</p>
              </article>
              <article className="admin-metric-card">
                <p className="admin-metric-card__label">Reports today</p>
                <p className="admin-metric-card__value">{dashboard.reports_today}</p>
              </article>
              <article className="admin-metric-card">
                <p className="admin-metric-card__label">Reports this week</p>
                <p className="admin-metric-card__value">{dashboard.reports_this_week}</p>
              </article>
              <article className="admin-metric-card">
                <p className="admin-metric-card__label">Credits purchased</p>
                <p className="admin-metric-card__value">{dashboard.credits_purchased}</p>
              </article>
              <article className="admin-metric-card">
                <p className="admin-metric-card__label">Trial → paid users</p>
                <p className="admin-metric-card__value">
                  {dashboard.trial_to_paid_users}
                  <span className="admin-metric-card__sub">
                    {formatPercent(dashboard.trial_to_paid_conversion_rate)} conversion
                  </span>
                </p>
              </article>
            </div>
            <p className="admin-note">{dashboard.credit_revenue_note}</p>
            <p className="admin-note">
              Trial users: {dashboard.trial_users} · Paid report users: {dashboard.paid_report_users}
            </p>
          </section>
        ) : null}

        {activeTab === 'users' ? (
          <section className="account-view admin-users">
            <form className="admin-search-form" onSubmit={handleUserSearch}>
              <label className="field-group">
                <span className="field-group__label">Search by email or user id</span>
                <input
                  type="search"
                  value={userQuery}
                  onChange={(event) => setUserQuery(event.target.value)}
                  placeholder="you@example.com or uid fragment"
                />
              </label>
              <button type="submit" className="button button--secondary" disabled={loading}>
                Search
              </button>
            </form>

            {userResults.length > 0 ? (
              <div className="account-history__table-wrap">
                <table className="account-history__table admin-table">
                  <thead>
                    <tr>
                      <th>User</th>
                      <th>Email</th>
                      <th>Trial left</th>
                      <th>Credits</th>
                      <th>Updated</th>
                    </tr>
                  </thead>
                  <tbody>
                    {userResults.map((item) => (
                      <tr
                        key={item.user_uid}
                        className={selectedUser?.user_uid === item.user_uid ? 'admin-table__row--selected' : ''}
                        onClick={() => setSelectedUser(item)}
                      >
                        <td>{item.user_uid}</td>
                        <td>{item.email || 'n/a'}</td>
                        <td>{item.free_reports_remaining}</td>
                        <td>{item.credit_balance}</td>
                        <td>{formatDate(item.updated_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : null}

            {selectedUser ? (
              <form className="admin-grant-form form-panel" onSubmit={handleGrantCredits}>
                <h3>Grant credits to {selectedUser.email || selectedUser.user_uid}</h3>
                <label className="field-group">
                  <span className="field-group__label">Amount</span>
                  <input
                    type="number"
                    min={1}
                    max={1000}
                    value={grantAmount}
                    onChange={(event) => setGrantAmount(event.target.value)}
                  />
                </label>
                <label className="field-group">
                  <span className="field-group__label">Description (optional)</span>
                  <input
                    type="text"
                    value={grantDescription}
                    onChange={(event) => setGrantDescription(event.target.value)}
                    placeholder="Support grant, promo, etc."
                  />
                </label>
                <button type="submit" className="button button--secondary" disabled={loading}>
                  Grant credits
                </button>
                {grantMessage ? <p className="field-group__message">{grantMessage}</p> : null}
              </form>
            ) : null}
          </section>
        ) : null}

        {activeTab === 'reports' ? (
          <section className="account-view">
            <div className="account-history__table-wrap">
              <table className="account-history__table admin-table">
                <thead>
                  <tr>
                    <th>Job</th>
                    <th>User</th>
                    <th>Tier</th>
                    <th>Status</th>
                    <th>LLM</th>
                    <th>Match</th>
                    <th>Expires</th>
                  </tr>
                </thead>
                <tbody>
                  {reports.map((report) => (
                    <tr key={report.job_id}>
                      <td>{report.job_id}</td>
                      <td>{report.email || report.user_uid || 'n/a'}</td>
                      <td>{report.report_tier || 'n/a'}</td>
                      <td>{report.status || 'n/a'}{report.stage ? ` / ${report.stage}` : ''}</td>
                      <td>{llmHealthLabel(report)}</td>
                      <td>{formatMatchScore(report.match_score)}</td>
                      <td>{formatDate(report.expires_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        ) : null}

        {activeTab === 'transactions' ? (
          <section className="account-view">
            <div className="account-transactions__table-wrap">
              <table className="account-transactions__table admin-table">
                <thead>
                  <tr>
                    <th>When</th>
                    <th>User</th>
                    <th>Type</th>
                    <th>Amount</th>
                    <th>Description</th>
                  </tr>
                </thead>
                <tbody>
                  {transactions.map((tx) => (
                    <tr key={tx.id}>
                      <td>{formatDate(tx.created_at)}</td>
                      <td>{tx.email || tx.user_uid}</td>
                      <td>{tx.transaction_type.replace(/_/g, ' ')}</td>
                      <td>{tx.amount > 0 ? `+${tx.amount}` : tx.amount}</td>
                      <td>{tx.description || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        ) : null}

        {activeTab === 'pipeline' && pipelineStats ? (
          <section className="account-view admin-pipeline">
            <p className="admin-note">
              Avg processing time: {formatDuration(pipelineStats.avg_processing_seconds)} across{' '}
              {pipelineStats.completed_report_count} completed report(s).
            </p>
            <div className="account-history__table-wrap">
              <table className="account-history__table admin-table">
                <thead>
                  <tr>
                    <th>Job</th>
                    <th>User</th>
                    <th>Tier</th>
                    <th>Status</th>
                    <th>Updated</th>
                  </tr>
                </thead>
                <tbody>
                  {pipelineStats.failures.length === 0 ? (
                    <tr>
                      <td colSpan={5}>No pipeline failures recorded.</td>
                    </tr>
                  ) : (
                    pipelineStats.failures.map((failure) => (
                      <tr key={failure.job_id}>
                        <td>{failure.job_id}</td>
                        <td>{failure.email || failure.user_uid || 'n/a'}</td>
                        <td>{failure.report_tier || 'n/a'}</td>
                        <td>{failure.status || 'n/a'}{failure.stage ? ` / ${failure.stage}` : ''}</td>
                        <td>{formatDate(failure.updated_at)}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>
        ) : null}

        {activeTab === 'audit' ? (
          <section className="account-view">
            <div className="account-transactions__table-wrap">
              <table className="account-transactions__table admin-table">
                <thead>
                  <tr>
                    <th>When</th>
                    <th>Admin</th>
                    <th>Action</th>
                    <th>Target</th>
                    <th>Details</th>
                  </tr>
                </thead>
                <tbody>
                  {auditLog.length === 0 ? (
                    <tr>
                      <td colSpan={5}>No admin actions logged yet.</td>
                    </tr>
                  ) : (
                    auditLog.map((entry) => (
                      <tr key={entry.id}>
                        <td>{formatDate(entry.created_at)}</td>
                        <td>{entry.admin_email || entry.admin_uid}</td>
                        <td>{entry.action}</td>
                        <td>{entry.target_user_uid || '—'}</td>
                        <td>{entry.details ? JSON.stringify(entry.details) : '—'}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>
        ) : null}
      </div>
    </StepShell>
  );
}
