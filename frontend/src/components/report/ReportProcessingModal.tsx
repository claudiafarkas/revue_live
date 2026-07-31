import { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';

type ReportProcessingModalProps = {
  isOpen: boolean;
  title: string;
  message: string;
};

export function ReportProcessingModal({ isOpen, title, message }: ReportProcessingModalProps) {
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    if (!isOpen || typeof document === 'undefined') {
      return;
    }

    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';

    return () => {
      document.body.style.overflow = previousOverflow;
    };
  }, [isOpen]);

  if (!isOpen || !mounted || typeof document === 'undefined') {
    return null;
  }

  return createPortal(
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
    </div>,
    document.body,
  );
}
