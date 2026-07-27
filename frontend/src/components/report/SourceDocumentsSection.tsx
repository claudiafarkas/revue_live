type SourceDocumentsSectionProps = {
  resumeText?: string | null;
  postings?: string[];
  targetPostingIndex?: number | null;
};

export function SourceDocumentsSection({
  resumeText,
  postings = [],
  targetPostingIndex,
}: SourceDocumentsSectionProps) {
  const trimmedResume = resumeText?.trim();
  const trimmedPostings = postings.map((posting) => posting.trim()).filter(Boolean);

  if (!trimmedResume && !trimmedPostings.length) {
    return null;
  }

  return (
    <section className="report-source-documents" aria-label="Workflow source documents">
      <header className="report-source-documents__header">
        <p className="eyebrow report-source-documents__label">Source Documents</p>
        <h2 className="report-card__title">Resume and job postings from your workflow</h2>
        <p className="report-card__body report-card__body--lede">
          The uploaded materials used to generate this report.
        </p>
      </header>

      {trimmedPostings.length ? (
        <div className="report-source-documents__postings">
          {trimmedPostings.map((posting, index) => {
            const isTarget = typeof targetPostingIndex === 'number' && targetPostingIndex === index;
            return (
              <article
                key={`posting-${index}`}
                className={`report-source-documents__posting${isTarget ? ' report-source-documents__posting--target' : ''}`}
              >
                <p className="report-source-documents__posting-label">
                  Job posting {index + 1}
                  {isTarget ? ' · Primary posting for this report' : ''}
                </p>
                <pre className="report-source-documents__posting-body">{posting}</pre>
              </article>
            );
          })}
        </div>
      ) : null}

      {trimmedResume ? (
        <article className="report-tab-tile report-source-documents__resume">
          <p className="report-tab-tile__title">Uploaded resume text</p>
          <pre className="report-source-documents__resume-body">{trimmedResume}</pre>
        </article>
      ) : null}
    </section>
  );
}
