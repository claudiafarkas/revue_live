import { enrichPivotAction, enrichPivotPlan } from '../../utils/pivotPlanEnrichment';
import type { PivotMilestoneContent, PivotActionContent } from '../../types/premiumSections';

type PivotPlanTimelineProps = {
  milestones: PivotMilestoneContent[];
};

export function PivotPlanTimeline({ milestones }: PivotPlanTimelineProps) {
  const enrichedMilestones = enrichPivotPlan(milestones);

  if (!enrichedMilestones.length) {
    return null;
  }

  return (
    <div className="report-pivot-timeline" aria-label="4-week pivot plan timeline">
      <div className="report-pivot-timeline__rail" aria-hidden="true">
        <span className="report-pivot-timeline__rail-line" />
      </div>
      {enrichedMilestones.map((milestone) => (
        <article key={`${milestone.phase}-${milestone.timeframe}`} className="report-pivot-timeline__item">
          <div className="report-pivot-timeline__marker" aria-hidden="true">
            <span className="report-pivot-timeline__dot" />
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
                const enriched = enrichPivotAction(action as string | PivotActionContent);
                return (
                  <li key={`${enriched.text}-${actionIndex}`} className="report-pivot-timeline__action">
                    <p>{enriched.text}</p>
                    {enriched.sub_points?.length ? (
                      <ul className="report-pivot-timeline__subpoints">
                        {enriched.sub_points.map((subPoint) => (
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
