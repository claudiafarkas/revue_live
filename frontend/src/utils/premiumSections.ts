import type { RewriteEntry } from '../components/report/RewriteTab';
import type { RoleGuidance } from '../components/report/TargetRoleTab';
import type { ExpandedInterviewPrep } from './interviewPrep';
import type {
  InterviewPrepContent,
  PremiumSectionRecord,
  PremiumSections,
  RewriteTipContent,
  RewriteWorkspaceContent,
  TargetRoleDeepDiveContent,
  TargetRoleSnapshotContent,
} from '../types/premiumSections';
import type { ReportTier } from '../types/credits';
import type { TabAccessLevel } from '../types/report';

function readyContent<T>(record: PremiumSectionRecord<T> | undefined): T | null {
  if (!record || record.status !== 'ready' || !record.content) {
    return null;
  }
  return record.content;
}

function sectionContent<T>(record: PremiumSectionRecord<T> | undefined): T | null {
  if (!record?.content) {
    return null;
  }
  return record.content;
}

export function getPremiumSections(reportJson: { premium_sections?: PremiumSections } | undefined): PremiumSections {
  return reportJson?.premium_sections || {};
}

export function isPremiumSectionLoading(
  sections: PremiumSections,
  keys: Array<keyof PremiumSections>,
): boolean {
  return keys.some((key) => {
    const record = sections[key];
    return !record || record.status === 'pending';
  });
}

export function buildRoleGuidanceFromSnapshot(
  snapshot: TargetRoleSnapshotContent | null,
  fallback: RoleGuidance | null,
): RoleGuidance | null {
  if (!snapshot && !fallback) {
    return null;
  }

  return {
    primaryRole: snapshot?.primary_role ?? fallback?.primaryRole ?? null,
    currentResumeRead: snapshot?.current_resume_read || fallback?.currentResumeRead || '',
    betterFitRoles: snapshot?.better_fit_roles?.length
      ? snapshot.better_fit_roles
      : fallback?.betterFitRoles || [],
    pivotSummary: snapshot?.snapshot_summary || fallback?.pivotSummary || '',
    pivotTips: fallback?.pivotTips || [],
  };
}

export function buildRewriteEntriesFromPremium(input: {
  sections: PremiumSections;
  accessLevel: TabAccessLevel;
  fallbackRewrites: RewriteEntry[];
}): RewriteEntry[] {
  const { sections, accessLevel, fallbackRewrites } = input;

  if (accessLevel === 'one_tip') {
    const tip = sectionContent(sections.rewrite_tip) ?? readyContent(sections.rewrite_tip);
    if (tip) {
      return [{ key: 'premium-rewrite-tip', ...tip }];
    }
  }

  if (accessLevel === 'full') {
    const workspace =
      sectionContent<RewriteWorkspaceContent>(sections.rewrite_workspace) ??
      readyContent<RewriteWorkspaceContent>(sections.rewrite_workspace);
    if (workspace?.rewrites?.length) {
      return workspace.rewrites.map((rewrite, index) => ({
        key: `premium-rewrite-${index}`,
        before: rewrite.before,
        after: rewrite.after,
        why: rewrite.why,
      }));
    }
  }

  return fallbackRewrites;
}

export function buildInterviewPrepFromPremium(
  content: InterviewPrepContent | null,
  fallback: ExpandedInterviewPrep,
): ExpandedInterviewPrep {
  if (!content?.paths || !content.chosen_jd) {
    return fallback;
  }

  return {
    fieldTrack: (content.field_track as ExpandedInterviewPrep['fieldTrack']) || fallback.fieldTrack,
    fieldTrackLabel: content.field_track_label || fallback.fieldTrackLabel,
    chosenJd: {
      index: content.chosen_jd.index ?? fallback.chosenJd.index,
      preview: content.chosen_jd.preview || fallback.chosenJd.preview,
      roleTitle: content.chosen_jd.role_title ?? fallback.chosenJd.roleTitle,
      explicitlyChosen: Boolean(content.chosen_jd.explicitly_chosen),
      postingLabel: content.chosen_jd.posting_label || fallback.chosenJd.postingLabel,
    },
    paths: {
      primaryLabel: content.paths.primary_label || fallback.paths.primaryLabel,
      primaryQuestions: content.paths.primary_questions?.length
        ? content.paths.primary_questions
        : fallback.paths.primaryQuestions,
      secondaryLabel: content.paths.secondary_label || fallback.paths.secondaryLabel,
      secondaryQuestions: content.paths.secondary_questions?.length
        ? content.paths.secondary_questions
        : fallback.paths.secondaryQuestions,
    },
    personalized: {
      strengths: content.personalized?.strengths?.length
        ? content.personalized.strengths
        : fallback.personalized.strengths,
      gapQuestions: content.personalized?.gap_questions?.length
        ? content.personalized.gap_questions
        : fallback.personalized.gapQuestions,
      jdSpecificQuestions: content.personalized?.jd_specific_questions?.length
        ? content.personalized.jd_specific_questions
        : fallback.personalized.jdSpecificQuestions,
      talkingPoints: content.personalized?.talking_points?.length
        ? content.personalized.talking_points
        : fallback.personalized.talkingPoints,
    },
    toolPrep: content.tool_prep?.length
      ? content.tool_prep
          .map((item) => ({
            tool: item.tool || '',
            status: item.status || 'brush_up',
            statusLabel: item.status_label || 'Brush up before interviewing',
            practiceIdeas: item.practice_ideas || [],
          }))
          .filter((item) => item.tool)
      : fallback.toolPrep,
    questionsToAsk: {
      jdSpecific: content.questions_to_ask?.jd_specific?.length
        ? content.questions_to_ask.jd_specific
        : fallback.questionsToAsk.jdSpecific,
      general: content.questions_to_ask?.general?.length
        ? content.questions_to_ask.general
        : fallback.questionsToAsk.general,
    },
  };
}

export function premiumSectionsNeededForAccess(
  reportTier: ReportTier,
  access: {
    target_role_tab: TabAccessLevel;
    rewrite_tab: TabAccessLevel;
    interview_tab: TabAccessLevel;
  },
): Array<keyof PremiumSections> {
  const keys: Array<keyof PremiumSections> = [];
  if (access.target_role_tab === 'snapshot') {
    keys.push('target_role_snapshot');
  }
  if (access.target_role_tab === 'full') {
    keys.push('target_role_snapshot', 'target_role_deep_dive');
  }
  if (access.rewrite_tab === 'one_tip') {
    keys.push('rewrite_tip');
  }
  if (access.rewrite_tab === 'full') {
    keys.push('rewrite_tip', 'rewrite_workspace');
  }
  if (access.interview_tab === 'full') {
    keys.push('interview_prep');
  }
  if (reportTier === 'premium') {
    return [...new Set(keys)];
  }
  return [...new Set(keys)];
}

export type PremiumTargetRoleView = {
  roleGuidance: RoleGuidance | null;
  snapshot: TargetRoleSnapshotContent | null;
  deepDive: TargetRoleDeepDiveContent | null;
};

export function buildPremiumTargetRoleView(input: {
  sections: PremiumSections;
  fallbackGuidance: RoleGuidance | null;
  accessLevel: TabAccessLevel;
}): PremiumTargetRoleView {
  const snapshot = readyContent<TargetRoleSnapshotContent>(input.sections.target_role_snapshot);
  const deepDive = readyContent<TargetRoleDeepDiveContent>(input.sections.target_role_deep_dive);
  const roleGuidance = buildRoleGuidanceFromSnapshot(snapshot, input.fallbackGuidance);

  if (input.accessLevel === 'full' && deepDive && roleGuidance) {
    return {
      roleGuidance,
      snapshot,
      deepDive,
    };
  }

  return {
    roleGuidance,
    snapshot,
    deepDive: input.accessLevel === 'full' ? deepDive : null,
  };
}

export function rewriteTipToEntry(tip: RewriteTipContent | null | undefined, key: string): RewriteEntry | null {
  if (!tip) {
    return null;
  }
  return { key, before: tip.before, after: tip.after, why: tip.why };
}
