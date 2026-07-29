type ReportProcessingModalProps = {
  isOpen: boolean;
  title: string;
  message: string;
};

export function ReportProcessingModal({ isOpen, title, message }: ReportProcessingModalProps) {
  if (!isOpen) {
    return null;
  }

  return (
    <div
      className="report-processing-modal"
      role="dialog"
      aria-modal="true"
      aria-labelledby="report-processing-title"
      aria-busy="true"
    >
      <div className="report-processing-modal__backdrop" aria-hidden="true" />
      <div className="report-processing-modal__panel">
        <p className="eyebrow">Please wait</p>
        <h2 id="report-processing-title">{title}</h2>
        <p className="report-processing-modal__message">{message}</p>
        <div className="progress-meter report-processing-modal__meter" aria-hidden="true">
          <div className="progress-meter__fill report-processing-modal__meter-fill" />
        </div>
      </div>
    </div>
  );
}
