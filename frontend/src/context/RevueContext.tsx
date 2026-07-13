import {
  createContext,
  useContext,
  useMemo,
  useState,
  type PropsWithChildren,
} from 'react';
import type { ReportTier, WorkflowStartResponse } from '../types/credits';

const DEFAULT_POSTING_MIN = 3;
const DEFAULT_POSTING_MAX = 3;

type RevueContextValue = {
  postings: string[];
  setPosting: (index: number, value: string) => void;
  addPosting: () => void;
  removePosting: (index: number) => void;
  targetPostingIndex: number;
  setTargetPostingIndex: (index: number) => void;
  resumeFile: File | null;
  setResumeFile: (file: File | null) => void;
  jobId: string;
  setJobId: (jobId: string) => void;
  workflowTier: ReportTier;
  postingMin: number;
  postingMax: number;
  creditCost: number;
  workflowValidated: boolean;
  setWorkflowStart: (response: WorkflowStartResponse) => void;
  resetWorkflow: (options?: { preservePostings?: boolean }) => void;
};

const RevueContext = createContext<RevueContextValue | undefined>(undefined);

export function RevueProvider({ children }: PropsWithChildren) {
  const [postings, setPostings] = useState<string[]>(['', '', '']);
  const [targetPostingIndex, setTargetPostingIndexState] = useState(0);
  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [jobId, setJobId] = useState('');
  const [workflowTier, setWorkflowTier] = useState<ReportTier>('trial');
  const [postingMin, setPostingMin] = useState(DEFAULT_POSTING_MIN);
  const [postingMax, setPostingMax] = useState(DEFAULT_POSTING_MAX);
  const [creditCost, setCreditCost] = useState(0);
  const [workflowValidated, setWorkflowValidated] = useState(false);

  const value = useMemo<RevueContextValue>(
    () => ({
      postings,
      setPosting: (index, nextValue) => {
        setPostings((current) =>
          current.map((posting, currentIndex) =>
            currentIndex === index ? nextValue : posting,
          ),
        );
      },
      addPosting: () => {
        setPostings((current) => {
          if (current.length >= postingMax) {
            return current;
          }
          return [...current, ''];
        });
      },
      removePosting: (index) => {
        setPostings((current) => {
          if (index < DEFAULT_POSTING_MIN || current.length <= DEFAULT_POSTING_MIN) {
            return current;
          }
          return current.filter((_, currentIndex) => currentIndex !== index);
        });
        setTargetPostingIndexState((current) => {
          if (index < current) {
            return current - 1;
          }
          if (index === current) {
            return Math.max(0, current - 1);
          }
          return current;
        });
      },
      targetPostingIndex,
      setTargetPostingIndex: setTargetPostingIndexState,
      resumeFile,
      setResumeFile,
      jobId,
      setJobId,
      workflowTier,
      postingMin,
      postingMax,
      creditCost,
      workflowValidated,
      setWorkflowStart: (response) => {
        setWorkflowTier(response.workflow_tier);
        setPostingMin(response.posting_min);
        setPostingMax(response.posting_max);
        setCreditCost(response.credit_cost);
        setWorkflowValidated(true);
        setPostings((current) => {
          const next = [...current];
          while (next.length < response.posting_min) {
            next.push('');
          }
          return next.slice(0, response.posting_max);
        });
      },
      resetWorkflow: (options) => {
        setResumeFile(null);
        setJobId('');
        setWorkflowTier('trial');
        setPostingMin(DEFAULT_POSTING_MIN);
        setPostingMax(DEFAULT_POSTING_MAX);
        setCreditCost(0);
        setWorkflowValidated(false);
        if (!options?.preservePostings) {
          setPostings(['', '', '']);
        }
        setTargetPostingIndexState(0);
      },
    }),
    [postings, targetPostingIndex, resumeFile, jobId, workflowTier, postingMin, postingMax, creditCost, workflowValidated],
  );

  return <RevueContext.Provider value={value}>{children}</RevueContext.Provider>;
}

export function useRevue() {
  const context = useContext(RevueContext);

  if (!context) {
    throw new Error('useRevue must be used within a RevueProvider');
  }

  return context;
}
