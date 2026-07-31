import type { PivotMilestoneContent, PivotActionContent } from '../../types/premiumSections';

function normalizeAction(action: string | PivotActionContent): PivotActionContent {
  if (typeof action === 'string') {
    return { text: action, sub_points: [] };
  }

  return {
    text: action.text,
    sub_points: action.sub_points || [],
  };
}

type PivotPlanTimelineProps = {
  milestones: PivotMilestoneContent[];
};

export function PivotPlanTimeline({ milestones }: PivotPlanTimelineProps) {
  if (!milestones.length) {
    return null;
  }

  return (
    <div className="report-pivot-timeline" aria-label="4-week pivot plan timeline">
      {milestones.map((milestone, index) => (
        <article key={`${milestone.phase}-${milestone.timeframe}`} className="report-pivot-timeline__item">
          <div className="report-pivot-timeline__marker" aria-hidden="true">
            <span className="report-pivot-timeline__dot" />
            {index < milestones.length - 1 ? <span className="report-pivot-timeline__line" /> : null}
            <span className="report-pivot-timeline__week">{milestone.timeframe}</span>
          </div>
          <div className="report-pivot-timeline__content">
            <div className="report-pivot-timeline__header">
              <h4>{milestone.phase}</h4>
              <span>{milestone.timeframe}</span>
            </div>
            <p className="report-pivot-timeline__focus">{milestone.focus}</p>
            <ol className="report-pivot-timeline__actions">
              {milestone.actions.map((action, actionIndex) => {
                const normalized = normalizeAction(action as string | PivotActionContent);
                return (
                  <li key={`${normalized.text}-${actionIndex}`} className="report-pivot-timeline__action">
                    <p>{normalized.text}</p>
                    {normalized.sub_points?.length ? (
                      <ul className="report-pivot-timeline__subpoints">
                        {normalized.sub_points.map((subPoint) => (
                          <li key={subPoint}>{subPoint}</li>
                        ))}
                      </ul>
                    ) : null}
                  </li>
                );
              })}
            </ol>
          </div>
        </article>
      ))}
    </div>
  );
}
