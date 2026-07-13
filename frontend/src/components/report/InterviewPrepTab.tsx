import { LockedSection } from '../LockedSection';
import type { PaidReportTier, ReportTier } from '../../types/credits';
import type { TabAccessLevel } from '../../types/report';
import { nextTierForFeature, upgradeCreditDelta } from '../../utils/reportUpgrade';

export type InterviewPrep = {
  strengths: string[];
  gapQuestions: string[];
  behavioralPrompts: string[];
  talkingPoints: string[];
};

type InterviewPrepTabProps = {
  accessLevel: TabAccessLevel;
  interviewPrep: InterviewPrep;
  currentTier: ReportTier;
  onUpgrade: (tier: PaidReportTier) => void;
  upgrading?: boolean;
};

function InterviewPrepContent({ interviewPrep, variant }: { interviewPrep: InterviewPrep; variant: 'teaser' | 'full' }) {
  const strengths = variant === 'full' ? interviewPrep.strengths : interviewPrep.strengths.slice(0, 2);
  const gapQuestions = variant === 'full' ? interviewPrep.gapQuestions : interviewPrep.gapQuestions.slice(0, 2);
  const behavioralPrompts =
    variant === 'full' ? interviewPrep.behavioralPrompts : interviewPrep.behavioralPrompts.slice(0, 2);

  return (
    <div className="report-interview-prep">
      <section className="report-interview-prep__section">
        <h3>Lead with these strengths</h3>
        <ul>
          {strengths.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>
      <section className="report-interview-prep__section">
        <h3>Prepare for gap-focused questions</h3>
        <ul>
          {gapQuestions.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>
      <section className="report-interview-prep__section">
        <h3>Behavioral prompts to rehearse</h3>
        <ul>
          {behavioralPrompts.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>
      {variant === 'full' && interviewPrep.talkingPoints.length ? (
        <section className="report-interview-prep__section">
          <h3>Talking points for your target role</h3>
          <ul>
            {interviewPrep.talkingPoints.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}

export function buildInterviewPrep(input: {
  strengths?: string[];
  missingKeywords?: string[];
  primaryRole?: string | null;
  recommendations?: string[];
}): InterviewPrep {
  const strengths = (input.strengths || []).filter(Boolean).slice(0, 5);
  const gaps = (input.missingKeywords || []).filter(Boolean).slice(0, 5);
  const roleLabel = input.primaryRole || 'this role';

  const gapQuestions = gaps.map(
    (gap) => `Tell me about a time you used ${gap} in a production or stakeholder-facing context.`,
  );
  const behavioralPrompts = [
    `Describe a project where you improved a metric that matters for ${roleLabel}.`,
    'Walk me through how you prioritize competing requests from multiple stakeholders.',
    'Tell me about a time you had to learn a new tool quickly to deliver on a deadline.',
    'Describe a situation where your analysis changed a team decision.',
  ];
  const talkingPoints = (input.recommendations || []).slice(0, 4);

  if (!gapQuestions.length) {
    gapQuestions.push(
      'How do you translate ambiguous business questions into measurable analysis plans?',
      'Tell me about a time you improved a reporting or analytics workflow end to end.',
    );
  }

  if (!strengths.length) {
    strengths.push(
      'Clear evidence of cross-functional collaboration and stakeholder communication.',
      'Hands-on experience with the core tools repeated across your target postings.',
    );
  }

  return {
    strengths,
    gapQuestions,
    behavioralPrompts,
    talkingPoints,
  };
}

export function InterviewPrepTab({
  accessLevel,
  interviewPrep,
  currentTier,
  onUpgrade,
  upgrading = false,
}: InterviewPrepTabProps) {
  const unlockTier = nextTierForFeature(currentTier, 'interview');

  if (accessLevel === 'teaser' || accessLevel === 'none') {
    return (
      <article className="report-card report-card--bold report-tab-panel">
        <p className="eyebrow report-card__label">Interview Prep</p>
        <h2 className="report-card__title">Interview preparation</h2>
        <p className="report-card__body report-card__body--lede">
          Turn report gaps into rehearsed stories, likely questions, and role-specific talking points.
        </p>
        <LockedSection
          title="Full interview prep"
          description="Unlock strength-led talking points, gap-focused questions, and behavioral prompts tailored to this report."
          unlockTier={unlockTier}
          creditCost={upgradeCreditDelta(currentTier, unlockTier)}
          onUpgrade={onUpgrade}
          upgrading={upgrading}
        >
          <InterviewPrepContent interviewPrep={interviewPrep} variant="full" />
        </LockedSection>
      </article>
    );
  }

  return (
    <article className="report-card report-card--bold report-tab-panel">
      <p className="eyebrow report-card__label">Interview Prep</p>
      <h2 className="report-card__title">Interview preparation</h2>
      <p className="report-card__body report-card__body--lede">
        Rehearse likely questions and talking points based on your report strengths and gaps.
      </p>
      <InterviewPrepContent interviewPrep={interviewPrep} variant={accessLevel === 'full' ? 'full' : 'teaser'} />
      {accessLevel !== 'full' ? (
        <div className="report-tab-panel__inline-upgrade">
          <p>Want the complete interview prep pack?</p>
          <button
            type="button"
            className="button button--secondary"
            disabled={upgrading}
            onClick={() => onUpgrade('premium')}
          >
            Upgrade to Premium · +{upgradeCreditDelta(currentTier, 'premium')} credits
          </button>
        </div>
      ) : null}
    </article>
  );
}
