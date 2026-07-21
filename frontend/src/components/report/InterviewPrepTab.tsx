import { LockedSection } from '../LockedSection';
import type { PaidReportTier, ReportTier } from '../../types/credits';
import type { TabAccessLevel } from '../../types/report';
import type { ExpandedInterviewPrep } from '../../utils/interviewPrep';
import { nextTierForFeature, upgradeCreditDelta } from '../../utils/reportUpgrade';

type InterviewPrepTabProps = {
  accessLevel: TabAccessLevel;
  interviewPrep: ExpandedInterviewPrep;
  currentTier: ReportTier;
  isGenerating?: boolean;
  onUpgrade: (tier: PaidReportTier) => void;
  upgrading?: boolean;
};

function QuestionList({ title, items, limit }: { title: string; items: string[]; limit?: number }) {
  const visibleItems = typeof limit === 'number' ? items.slice(0, limit) : items;

  return (
    <div className="report-interview-prep__block">
      <h4 className="report-interview-prep__subtitle">{title}</h4>
      <ul>
        {visibleItems.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

function InterviewPrepContent({
  interviewPrep,
  variant,
}: {
  interviewPrep: ExpandedInterviewPrep;
  variant: 'teaser' | 'full';
}) {
  const limit = variant === 'full' ? undefined : 2;

  return (
    <div className="report-tab-body">
      <section className="report-tab-section report-tab-section--first report-interview-jd">
        <h3 className="report-tab-section__title">
          {interviewPrep.chosenJd.explicitlyChosen
            ? 'Based on your chosen JD from the postings page'
            : 'Based on your primary posting for this report'}
        </h3>
        <p className="report-interview-jd__label">
          {interviewPrep.chosenJd.roleTitle || interviewPrep.chosenJd.postingLabel}
        </p>
        <pre className="report-interview-jd__preview">{interviewPrep.chosenJd.preview}</pre>
        {!interviewPrep.chosenJd.explicitlyChosen ? (
          <p className="report-interview-jd__note">
            Premium lets you choose a target posting on the JD page for fully personalized interview prep.
          </p>
        ) : null}
      </section>

      <section className="report-tab-section">
        <h3 className="report-tab-section__title">Interview paths</h3>
        <p className="report-tab-section__body">
          Rehearse both domain-depth and behavioral questions tailored to this role and your resume.
        </p>
        <div className="report-interview-paths">
          <article className="report-interview-paths__card">
            <QuestionList
              title={interviewPrep.paths.primaryLabel}
              items={interviewPrep.paths.primaryQuestions}
              limit={limit}
            />
          </article>
          <article className="report-interview-paths__card">
            <QuestionList
              title={interviewPrep.paths.secondaryLabel}
              items={interviewPrep.paths.secondaryQuestions}
              limit={limit}
            />
          </article>
        </div>
      </section>

      <section className="report-tab-section report-interview-personalized">
        <h3 className="report-tab-section__title">Personalized for this role + your resume</h3>
        <QuestionList title="Lead with these strengths" items={interviewPrep.personalized.strengths} limit={limit} />
        <QuestionList
          title="Gap-focused questions to rehearse"
          items={interviewPrep.personalized.gapQuestions}
          limit={limit}
        />
        {interviewPrep.personalized.jdSpecificQuestions.length ? (
          <QuestionList
            title="Questions mapped to this JD"
            items={interviewPrep.personalized.jdSpecificQuestions}
            limit={limit}
          />
        ) : null}
        {variant === 'full' && interviewPrep.personalized.talkingPoints.length ? (
          <QuestionList title="Talking points from your report" items={interviewPrep.personalized.talkingPoints} />
        ) : null}
      </section>
    </div>
  );
}

export function InterviewPrepTab({
  accessLevel,
  interviewPrep,
  currentTier,
  isGenerating = false,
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
          Rehearse technical and non-technical paths personalized to your chosen JD and uploaded resume.
        </p>
        <LockedSection
          title="Full interview prep"
          description="Unlock JD-personalized questions, technical and behavioral interview paths, and resume-backed talking points."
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
        Practice technical and non-technical interview paths built from your chosen posting and resume signals.
      </p>
      {isGenerating ? (
        <p className="report-card__body report-card__body--lede">Generating premium interview prep...</p>
      ) : null}
      <InterviewPrepContent interviewPrep={interviewPrep} variant={accessLevel === 'full' ? 'full' : 'teaser'} />
      {accessLevel !== 'full' ? (
        <div className="report-tab-panel__inline-upgrade">
          <p>Want the complete JD-personalized interview pack?</p>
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
