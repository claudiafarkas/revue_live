type TargetPostingPickerProps = {
  postings: string[];
  selectedIndex: number;
  onSelect: (index: number) => void;
  legend?: string;
  hint?: string;
};

export function TargetPostingPicker({
  postings,
  selectedIndex,
  onSelect,
  legend = 'Which role are you targeting most?',
  hint = 'Revue pre-selects the posting that best matches your other roles. You can change it below.',
}: TargetPostingPickerProps) {
  return (
    <fieldset className="target-role-picker">
      <legend className="target-role-picker__legend">{legend}</legend>
      <p className="target-role-picker__hint">{hint}</p>
      <div className="target-role-picker__options">
        {postings.map((posting, index) => {
          const hasContent = posting.trim().length > 0;

          return (
            <label
              key={`target-${index}`}
              className={
                hasContent
                  ? 'target-role-picker__option'
                  : 'target-role-picker__option target-role-picker__option--disabled'
              }
            >
              <input
                type="radio"
                name="target-posting"
                value={index}
                checked={selectedIndex === index}
                disabled={!hasContent}
                onChange={() => onSelect(index)}
              />
              <span>Job Posting {index + 1}</span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}
