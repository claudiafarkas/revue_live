import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type PropsWithChildren,
} from 'react';
import type { ReportTier, UserCreditsResponse, WorkflowStartResponse } from '../types/credits';
import { authenticatedApiFetch, readJsonResponse } from '../utils/api';
import { useAuth } from './AuthContext';

type CreditsContextValue = {
  credits: UserCreditsResponse | null;
  loading: boolean;
  error: string;
  refreshCredits: () => Promise<UserCreditsResponse | null>;
  startWorkflow: (tier: ReportTier) => Promise<WorkflowStartResponse>;
};

const CreditsContext = createContext<CreditsContextValue | undefined>(undefined);

export function CreditsProvider({ children }: PropsWithChildren) {
  const { user } = useAuth();
  const [credits, setCredits] = useState<UserCreditsResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const refreshCredits = useCallback(async () => {
    if (!user) {
      setCredits(null);
      setError('');
      return null;
    }

    setLoading(true);
    setError('');

    try {
      const response = await authenticatedApiFetch('/user/credits');
      const body = (await readJsonResponse(response)) as UserCreditsResponse | { detail?: string } | null;

      if (!response.ok || !body || !('free_reports_remaining' in body)) {
        const detail =
          body && 'detail' in body && typeof body.detail === 'string'
            ? body.detail
            : 'Unable to load credits.';
        throw new Error(detail);
      }

      setCredits(body);
      return body;
    } catch (creditsError) {
      const message = creditsError instanceof Error ? creditsError.message : 'Unable to load credits.';
      setError(message);
      return null;
    } finally {
      setLoading(false);
    }
  }, [user]);

  const startWorkflow = useCallback(async (tier: ReportTier) => {
    const response = await authenticatedApiFetch('/user/workflow/start', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ workflow_tier: tier }),
    });

    const body = (await readJsonResponse(response)) as WorkflowStartResponse | { detail?: string } | null;

    if (!response.ok || !body || !('workflow_tier' in body)) {
      const detail =
        body && 'detail' in body && typeof body.detail === 'string'
          ? body.detail
          : 'Unable to start workflow.';
      throw new Error(detail);
    }

    setCredits((current) => ({
      free_reports_remaining: body.free_reports_remaining,
      credit_balance: body.credit_balance,
      trial_reports_included: body.trial_reports_included,
      trial_reports_used: current?.is_admin
        ? 0
        : Math.max(0, body.trial_reports_included - body.free_reports_remaining),
      is_admin: current?.is_admin,
    }));

    return body;
  }, []);

  useEffect(() => {
    void refreshCredits();
  }, [refreshCredits]);

  const value = useMemo<CreditsContextValue>(
    () => ({
      credits,
      loading,
      error,
      refreshCredits,
      startWorkflow,
    }),
    [credits, loading, error, refreshCredits, startWorkflow],
  );

  return <CreditsContext.Provider value={value}>{children}</CreditsContext.Provider>;
}

export function useCredits() {
  const context = useContext(CreditsContext);

  if (!context) {
    throw new Error('useCredits must be used within a CreditsProvider');
  }

  return context;
}
