export type PremiumSectionStatus = 'pending' | 'ready' | 'failed' | 'skipped' | 'locked';

export type PremiumSectionRecord<TContent = Record<string, unknown>> = {
  status: PremiumSectionStatus;
  generated_at?: string;
  source?: string;
  content?: TContent;
  error?: string;
};

export type TargetRoleSnapshotContent = {
  primary_role?: string | null;
  current_resume_read?: string;
  better_fit_roles?: string[];
  target_posting_index?: number;
  target_posting_label?: string;
  target_posting_fit_score?: number | null;
  top_strengths?: string[];
  top_gaps?: string[];
  posting_similarities?: number[];
  snapshot_summary?: string;
};

export type PivotActionContent = {
  text: string;
  sub_points?: string[];
};

export type PivotMilestoneContent = {
  phase: string;
  timeframe: string;
  focus: string;
  actions: Array<string | PivotActionContent>;
};

export type TailoredTipContent = {
  area: string;
  tip: string;
  evidence_prompt: string;
};

export type TargetRoleDeepDiveContent = {
  positioning_statement?: string;
  pivot_plan?: PivotMilestoneContent[];
  tailored_tips?: TailoredTipContent[];
  side_by_side?: {
    resume_signals?: string[];
    posting_requirements?: string[];
    alignment_notes?: string;
  };
  action_plan?: string[];
};

export type RewriteTipContent = {
  before: string;
  after: string;
  why: string;
};

export type RewriteWorkspaceContent = {
  rewrites?: Array<RewriteTipContent & { section?: string }>;
  recruiter_glance?: {
    overall?: string;
    label?: string;
    headline?: string;
    signals?: Array<{ label: string; score: string; note: string }>;
  };
  ats_resume_text?: string;
  formatting_notes?: string[];
  keywords_added?: string[];
};

export type InterviewPrepContent = {
  field_track?: string;
  field_track_label?: string;
  chosen_jd?: {
    index?: number;
    preview?: string;
    role_title?: string | null;
    explicitly_chosen?: boolean;
    posting_label?: string;
  };
  paths?: {
    primary_label?: string;
    primary_questions?: string[];
    secondary_label?: string;
    secondary_questions?: string[];
  };
  personalized?: {
    strengths?: string[];
    gap_questions?: string[];
    jd_specific_questions?: string[];
    talking_points?: string[];
  };
  star_prompts?: Array<{ question: string; situation_prompt: string; gap_area: string }>;
  tool_prep?: Array<{
    tool?: string;
    status?: 'ready' | 'brush_up' | 'learn';
    status_label?: string;
    practice_ideas?: string[];
  }>;
  questions_to_ask?: {
    jd_specific?: string[];
    general?: string[];
  };
};

export type PremiumSections = {
  target_role_snapshot?: PremiumSectionRecord<TargetRoleSnapshotContent>;
  target_role_deep_dive?: PremiumSectionRecord<TargetRoleDeepDiveContent>;
  rewrite_tip?: PremiumSectionRecord<RewriteTipContent>;
  rewrite_workspace?: PremiumSectionRecord<RewriteWorkspaceContent>;
  interview_prep?: PremiumSectionRecord<InterviewPrepContent>;
};

export type PremiumSectionGenerateResponse = {
  job_id: string;
  section: string;
  status: string;
  generated_at?: string | null;
  source?: string | null;
  content?: Record<string, unknown> | null;
  error?: string | null;
};

export type PremiumSectionsGenerateResponse = {
  job_id: string;
  report_tier: string;
  sections: Record<string, PremiumSectionRecord>;
};
