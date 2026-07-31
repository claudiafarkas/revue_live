import { type ReactNode } from 'react';
import { LockedSection } from '../LockedSection';
import type { PaidReportTier, ReportTier } from '../../types/credits';
import type { TabAccessLevel } from '../../types/report';
import type { ExpandedInterviewPrep, ToolPrepItem } from '../../utils/interviewPrep';
import { nextTierForFeature, upgradeCreditDelta } from '../../utils/reportUpgrade';

type InterviewPrepTabProps = {
  accessLevel: TabAccessLevel;
  interviewPrep: ExpandedInterviewPrep;
  currentTier: ReportTier;
  isGenerating?: boolean;
  onUpgrade: (tier: PaidReportTier) => void;
  upgrading?: boolean;
};

function QuestionCards({ items, limit }: { items: string[]; limit?: number }) {
  const visibleItems = typeof limit === 'number' ? items.slice(0, limit) : items;

  if (!visibleItems.length) {
    return null;
  }

  return (
    <ol className="report-interview-cards">
      {visibleItems.map((item, index) => (
        <li key={`${item}-${index}`} className="report-interview-cards__item">
          {item}
        </li>
      ))}
    </ol>
  );
}

function ToolPrepCard({ item }: { item: ToolPrepItem }) {
  return (
    <article className={`report-interview-tool report-interview-tool--${item.status}`}>
      <div className="report-interview-tool__head">
        <strong>{item.tool}</strong>
        <span>{item.statusLabel}</span>
      </div>
      <ul className="report-interview-tool__ideas">
        {item.practiceIdeas.map((idea) => (
          <li key={idea}>{idea}</li>
        ))}
      </ul>
    </article>
  );
}

function PersonalizedPanel({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <article className="report-interview-panel">
      <p className="report-interview-panel__title">{title}</p>
      {children}
    </article>
  );
}

function StrengthChips({ items, limit }: { items: string[]; limit?: number }) {
  const visibleItems = typeof limit === 'number' ? items.slice(0, limit) : items;

  return (
    <div className="report-interview-chips">
      {visibleItems.map((item, index) => (
        <span key={`${item}-${index}`} className="report-interview-chips__item">
          {item.replace(/^Lead with:\s*/i, '')}
        </span>
      ))}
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
  const roleLabel = interviewPrep.chosenJd.roleTitle || interviewPrep.chosenJd.postingLabel || 'Primary posting';
  const sourceLabel = interviewPrep.chosenJd.explicitlyChosen
    ? 'Based on your chosen JD from the postings page'
    : 'Based on your primary posting for this report';
  const visibleTools = typeof limit === 'number' ? interviewPrep.toolPrep.slice(0, limit) : interviewPrep.toolPrep;

  return (
    <div className="report-tab-body">
      <section className="report-tab-tile report-interview-jd-tile">
        <p className="report-interview-jd__source">{sourceLabel}</p>
        <p className="report-interview-jd__role">{roleLabel}</p>
        <pre className="report-interview-jd__preview">{interviewPrep.chosenJd.preview}</pre>
        {!interviewPrep.chosenJd.explicitlyChosen ? (
          <p className="report-interview-jd__note">
            Premium lets you choose a target posting on the JD page for fully personalized interview prep.
          </p>
        ) : null}
      </section>

      {visibleTools.length ? (
        <section className="report-tab-tile">
          <p className="report-tab-tile__title">Tools to practice</p>
          <p className="report-tab-tile__body">
            Skills and tools called out in this posting — with practical ways to brush up before the interview.
          </p>
          <div className="report-interview-tools">
            {visibleTools.map((item) => (
              <ToolPrepCard key={item.tool} item={item} />
            ))}
          </div>
        </section>
      ) : null}

      <section className="report-tab-tile">
        <p className="report-tab-tile__title">Interview paths</p>
        <p className="report-tab-tile__body">
          Rehearse both domain-depth and behavioral questions tailored to this role and your resume.
        </p>
        <div className="report-interview-paths">
          <article className="report-interview-paths__card">
            <p className="report-interview-panel__title">{interviewPrep.paths.primaryLabel}</p>
            <QuestionCards items={interviewPrep.paths.primaryQuestions} limit={limit} />
          </article>
          <article className="report-interview-paths__card">
            <p className="report-interview-panel__title">{interviewPrep.paths.secondaryLabel}</p>
            <QuestionCards items={interviewPrep.paths.secondaryQuestions} limit={limit} />
          </article>
        </div>
      </section>

      <section className="report-tab-tile">
        <p className="report-tab-tile__title">Questions to ask them</p>
        <p className="report-tab-tile__body">
          Strong candidates ask thoughtful questions too — use these to learn about scope, success, and team reality.
        </p>
        <div className="report-interview-ask-grid">
          <PersonalizedPanel title="Based on this JD">
            <QuestionCards items={interviewPrep.questionsToAsk.jdSpecific} limit={limit} />
          </PersonalizedPanel>
          <PersonalizedPanel title="Good general questions">
            <QuestionCards items={interviewPrep.questionsToAsk.general} limit={limit} />
          </PersonalizedPanel>
        </div>
      </section>

      <section className="report-tab-tile report-interview-personalized">
        <p className="report-tab-tile__title">Personalized for this role + your resume</p>
        <p className="report-tab-tile__body">
          Use these cues to connect your background to what this posting is asking for.
        </p>
        <div className="report-interview-personalized__grid">
          <PersonalizedPanel title="Lead with these strengths">
            <StrengthChips items={interviewPrep.personalized.strengths} limit={limit} />
          </PersonalizedPanel>

          <PersonalizedPanel title="Gap-focused questions to rehearse">
            <QuestionCards items={interviewPrep.personalized.gapQuestions} limit={limit} />
          </PersonalizedPanel>

          {interviewPrep.personalized.jdSpecificQuestions.length ? (
            <PersonalizedPanel title="Questions mapped to this JD">
              <QuestionCards items={interviewPrep.personalized.jdSpecificQuestions} limit={limit} />
            </PersonalizedPanel>
          ) : null}

          {variant === 'full' && interviewPrep.personalized.talkingPoints.length ? (
            <PersonalizedPanel title="Talking points from your report">
              <QuestionCards items={interviewPrep.personalized.talkingPoints} />
            </PersonalizedPanel>
          ) : null}
        </div>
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
          description="Unlock JD-personalized questions, tool practice plans, questions to ask interviewers, and resume-backed talking points."
          unlockTier={unlockTier}
          creditCost={upgradeCreditDelta(currentTier, unlockTier)}
          onUpgrade={onUpgrade}
          upgrading={upgrading}
        />
      </article>
    );
  }

  return (
    <article className="report-card report-card--bold report-tab-panel">
      <p className="eyebrow report-card__label">Interview Prep</p>
      <h2 className="report-card__title">Interview preparation</h2>
      <p className="report-card__body report-card__body--lede">
        Practice tools from the posting, rehearse interview paths, and prepare smart questions to ask them.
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
