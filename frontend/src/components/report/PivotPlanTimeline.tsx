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
      {enrichedMilestones.map((milestone, milestoneIndex) => (
        <article
          key={`${milestone.phase}-${milestone.timeframe}`}
          className={`report-pivot-timeline__item${milestoneIndex === enrichedMilestones.length - 1 ? ' report-pivot-timeline__item--last' : ''}`}
        >
          <div className="report-pivot-timeline__marker" aria-hidden="true">
            <span className="report-pivot-timeline__dot" />
          </div>
          <div className="report-pivot-timeline__content">
            <div className="report-pivot-timeline__header">
              <div className="report-pivot-timeline__heading">
                <h4>{milestone.phase}</h4>
                <span className="report-pivot-timeline__timeframe">{milestone.timeframe}</span>
              </div>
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
