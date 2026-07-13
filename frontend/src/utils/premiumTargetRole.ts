import type { RoleGuidance } from '../components/report/TargetRoleTab';

export type PivotMilestone = {
  phase: string;
  timeframe: string;
  focus: string;
  actions: string[];
};

export type TailoredTip = {
  area: string;
  tip: string;
  evidencePrompt: string;
};

export type PremiumTargetRoleContent = {
  pivotPlan: PivotMilestone[];
  tailoredTips: TailoredTip[];
  positioningStatement: string;
};

export function buildPremiumTargetRoleContent(input: {
  roleGuidance: RoleGuidance;
  missingKeywords: string[];
  fitLabel: string;
  primaryRoleTarget?: string | null;
}): PremiumTargetRoleContent {
  const { roleGuidance, missingKeywords, fitLabel } = input;
  const targetRole = roleGuidance.primaryRole || roleGuidance.betterFitRoles[0] || 'your target role';
  const gapFocus = missingKeywords.slice(0, 4);
  const gapLabel = gapFocus.length ? gapFocus.join(', ') : 'core posting requirements';

  const pivotPlan: PivotMilestone[] = [
    {
      phase: 'Reposition',
      timeframe: 'Week 1',
      focus: 'Make your role story legible in a 6-second recruiter scan.',
      actions: [
        `Rewrite your summary to name ${targetRole} and the business outcomes you own.`,
        'Move your strongest posting-aligned bullets into the top third of page one.',
        `Mirror recurring requirement language around ${gapLabel}.`,
      ],
    },
    {
      phase: 'Strengthen proof',
      timeframe: 'Weeks 2–3',
      focus: 'Close the highest-impact evidence gaps from this report.',
      actions: gapFocus.length
        ? gapFocus.map(
            (gap) =>
              `Add one bullet that shows ${gap} with scope, stakeholder context, and a measurable result.`,
          )
        : [
            'Add one quantified bullet per major job block.',
            'Tie each bullet to a business metric, not just task completion.',
          ],
    },
    {
      phase: 'Target and iterate',
      timeframe: 'Week 4+',
      focus: `Move from ${fitLabel.toLowerCase()} fit toward a competitive ${targetRole} narrative.`,
      actions: [
        `Tailor a version of this resume for each adjacent role family: ${roleGuidance.betterFitRoles.slice(0, 3).join(', ') || targetRole}.`,
        'Run a second Revue after edits to measure score movement.',
        'Use Interview Prep to rehearse stories for the gaps recruiters will probe first.',
      ],
    },
  ];

  const tailoredTips: TailoredTip[] = [
    ...roleGuidance.pivotTips.map((tip, index) => ({
      area: `Pivot move ${index + 1}`,
      tip,
      evidencePrompt: 'Add a bullet that proves this change with a metric or scope detail.',
    })),
    ...gapFocus.map((gap) => ({
      area: `Gap: ${gap}`,
      tip: `Lead with ${gap} in at least one recent-role bullet so ATS and recruiters see direct overlap.`,
      evidencePrompt: `Describe a project where ${gap} changed a team decision, workflow, or KPI.`,
    })),
  ].slice(0, 6);

  const positioningStatement = roleGuidance.pivotSummary
    ? `${roleGuidance.pivotSummary} This premium pivot plan sequences those changes across four weeks so you can improve fit without rewriting blindly.`
    : `Your fastest path to ${targetRole} is to make requirement overlap obvious above the fold, then deepen proof for ${gapLabel} over the next month.`;

  return {
    pivotPlan,
    tailoredTips,
    positioningStatement,
  };
}
