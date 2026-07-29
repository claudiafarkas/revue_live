import { useEffect, useMemo, useState } from 'react';
import { TargetPostingPicker } from '../TargetPostingPicker';
import { inferTargetPostingIndex } from '../../utils/postingSimilarity';

type PremiumTargetPostingPanelProps = {
  postings: string[];
  onConfirm: (targetPostingIndex: number) => Promise<void>;
  confirming?: boolean;
  error?: string;
};

export function PremiumTargetPostingPanel({
  postings,
  onConfirm,
  confirming = false,
  error = '',
}: PremiumTargetPostingPanelProps) {
  const inferredIndex = useMemo(() => inferTargetPostingIndex(postings), [postings]);
  const [selectedIndex, setSelectedIndex] = useState(inferredIndex);
  const [manualSelection, setManualSelection] = useState(false);

  useEffect(() => {
    if (manualSelection) {
      return;
    }

    setSelectedIndex(inferredIndex);
  }, [inferredIndex, manualSelection]);

  useEffect(() => {
    if (selectedIndex >= postings.length) {
      setSelectedIndex(Math.max(0, postings.length - 1));
    }
  }, [postings.length, selectedIndex]);

  return (
    <section className="report-card premium-target-posting-panel" aria-label="Choose primary posting">
      <header className="premium-target-posting-panel__header">
        <p className="eyebrow">Premium setup</p>
        <h2 className="report-card__title">Choose your primary posting</h2>
        <p className="report-card__body report-card__body--lede">
          You upgraded to Premium. Pick which job posting Revue should use for target-role analysis,
          rewrites, and interview prep before we generate those sections.
        </p>
      </header>

      <TargetPostingPicker
        postings={postings}
        selectedIndex={selectedIndex}
        onSelect={(index) => {
          setManualSelection(true);
          setSelectedIndex(index);
        }}
      />

      {error ? <p className="field-group__message field-group__message--error">{error}</p> : null}

      <div className="form-actions">
        <button
          type="button"
          className="button button--primary"
          disabled={confirming}
          onClick={() => void onConfirm(selectedIndex)}
        >
          {confirming ? 'Saving selection...' : 'Continue with this posting'}
        </button>
      </div>
    </section>
  );
}
