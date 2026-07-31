import type { PivotActionContent, PivotMilestoneContent } from '../types/premiumSections';

function inferSubPoints(text: string): string[] {
  const normalized = text.toLowerCase();

  if (normalized.includes('a/b test') || normalized.includes('experimental design')) {
    return [
      'Example project: simulate a pricing or feature rollout test in Python (statsmodels/scipy) and document lift, sample size, and significance.',
      'Keywords to use: experiment design, hypothesis testing, statistical significance, control group.',
    ];
  }

  if (normalized.includes('docker') || normalized.includes('ci/cd') || normalized.includes('production-ready')) {
    return [
      'Example project: containerize a notebook model, add a GitHub Actions test step, and deploy a read-only inference endpoint.',
      'Keywords to use: MLOps, deployment pipeline, reproducibility, monitoring.',
    ];
  }

  if (normalized.includes('dbt')) {
    return [
      'Example project: rebuild one reporting workflow as dbt models with tests and documentation.',
      'Keywords to use: ELT, data modeling, transformation layer, lineage.',
    ];
  }

  if (
    normalized.includes('rewrite resume') ||
    normalized.includes('opportunity sizing') ||
    normalized.includes('business value')
  ) {
    return [
      'Keywords to use: revenue impact, cost savings, forecast accuracy, stakeholder adoption, cycle time.',
      'Example rewrite: replace "Built dashboards" with "Sized a reporting gap affecting 12 stakeholders and cut prep time 30%."',
    ];
  }

  if (normalized.includes('blog post') || normalized.includes('case study')) {
    return [
      'Example outline: problem → approach → metric moved → lessons learned in 600–900 words.',
      'Keywords to use: product impact, technical depth, cross-functional outcome.',
    ];
  }

  if (normalized.includes('star')) {
    return [
      'Example prompt: Situation (team constraint), Task (your ownership), Action (tools + partners), Result (metric).',
      'Prepare one story each for collaboration, ambiguity, and a technical tradeoff.',
    ];
  }

  if (normalized.includes('hands-on project') || normalized.includes('implementing')) {
    return [
      'Keep scope small: one portfolio repo or work sample tied directly to the target posting language.',
      'Document tool stack, decision criteria, and one measurable outcome in the README.',
    ];
  }

  if (normalized.includes('summary') || normalized.includes('rewrite the summary')) {
    return [
      'Keywords to lead with: business impact, stakeholder outcomes, scope owned.',
      'Example opener: name the target role and the outcome metric you influence in the first sentence.',
    ];
  }

  if (normalized.includes('bullet') || normalized.includes('quantified')) {
    return [
      'Include tool, scope, stakeholder, and one measurable result in the same bullet.',
      'Example: "Automated weekly reporting for 4 teams, reducing manual prep from 6h to 90m."',
    ];
  }

  if (normalized.includes('tailor') || normalized.includes('adjacent role')) {
    return [
      'Save one resume variant per role family with the top three bullets reordered.',
      'Mirror each posting’s highest-frequency requirement terms in the summary line.',
    ];
  }

  if (normalized.includes('interview prep') || normalized.includes('rehearse')) {
    return [
      'Prepare one STAR story per top gap before applying.',
      'Practice a 60-second version and a 3-minute version for each story.',
    ];
  }

  if (normalized.includes('second revue') || normalized.includes('re-run')) {
    return [
      'Compare match score and missing keywords against this report baseline.',
      'Note which gaps closed and which still need proof bullets.',
    ];
  }

  return [
    'Make this concrete: pick one tool, one stakeholder, and one metric you can cite in a bullet or project README.',
  ];
}

export function enrichPivotAction(action: string | PivotActionContent): PivotActionContent {
  if (typeof action === 'string') {
    return {
      text: action,
      sub_points: inferSubPoints(action),
    };
  }

  const subPoints = action.sub_points?.filter(Boolean) || [];
  return {
    text: action.text,
    sub_points: subPoints.length ? subPoints : inferSubPoints(action.text),
  };
}

export function enrichPivotPlan(milestones: PivotMilestoneContent[]): PivotMilestoneContent[] {
  return milestones.map((milestone) => ({
    ...milestone,
    actions: (milestone.actions || []).map((action) => enrichPivotAction(action)),
  }));
}
