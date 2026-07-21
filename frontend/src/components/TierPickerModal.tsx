import Link from 'next/link';
import { useState } from 'react';
import { CreditBreakdown } from './CreditBreakdown';
import { TIER_PRICES } from '../data/pricing';
import type { PaidReportTier, TierOption, UserCreditsResponse } from '../types/credits';
import { PAID_TIER_OPTIONS } from '../types/credits';

type TierPickerModalProps = {
  isOpen: boolean;
  credits: UserCreditsResponse | null;
  onClose: () => void;
  onConfirm: (tier: PaidReportTier) => Promise<void>;
  allowDismiss?: boolean;
  mode?: 'required' | 'optional';
};

function tierCardClass(tier: PaidReportTier) {
  if (tier === 'basic') {
    return 'tier-picker-modal__card tier-picker-modal__card--basic';
  }
  if (tier === 'mid') {
    return 'tier-picker-modal__card tier-picker-modal__card--mid';
  }
  return 'tier-picker-modal__card tier-picker-modal__card--premium';
}

function TierCard({
  option,
  selected,
  disabled,
  onSelect,
}: {
  option: TierOption;
  selected: boolean;
  disabled: boolean;
  onSelect: (tier: PaidReportTier) => void;
}) {
  return (
    <button
      type="button"
      className={`${tierCardClass(option.tier)}${selected ? ' tier-picker-modal__card--selected' : ''}`}
      disabled={disabled}
      onClick={() => onSelect(option.tier)}
    >
      <span className="tier-picker-modal__badge">{option.badge}</span>
      <span className="tier-picker-modal__name">{option.name}</span>
      <span className="tier-picker-modal__cost">
        {option.creditCost} credit{option.creditCost === 1 ? '' : 's'} · {TIER_PRICES[option.tier]}
      </span>
      <span className="tier-picker-modal__meta">Up to {option.postingMax} job postings</span>
      <span className="tier-picker-modal__description">{option.description}</span>
    </button>
  );
}

export function TierPickerModal({
  isOpen,
  credits,
  onClose,
  onConfirm,
  allowDismiss = true,
  mode = 'required',
}: TierPickerModalProps) {
  const [selectedTier, setSelectedTier] = useState<PaidReportTier | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');

  if (!isOpen) {
    return null;
  }

  const creditBalance = credits?.credit_balance ?? 0;
  const affordableTiers = PAID_TIER_OPTIONS.filter((option) => creditBalance >= option.creditCost);
  const hasAffordableTier = affordableTiers.length > 0;

  async function handleConfirm() {
    if (!selectedTier) {
      setSubmitError('Choose a report tier to continue.');
      return;
    }

    setIsSubmitting(true);
    setSubmitError('');

    try {
      await onConfirm(selectedTier);
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Unable to select report tier.';
      setSubmitError(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="tier-picker-modal" role="dialog" aria-modal="true" aria-labelledby="tier-picker-title">
      <button
        type="button"
        className="tier-picker-modal__backdrop"
        aria-label="Close tier picker"
        onClick={allowDismiss ? onClose : undefined}
        tabIndex={allowDismiss ? 0 : -1}
      />
      <div className="tier-picker-modal__panel">
        <header className="tier-picker-modal__header">
          <div>
            <p className="eyebrow">Choose your report</p>
            <h2 id="tier-picker-title">Select a report tier</h2>
            <p className="tier-picker-modal__intro">
              {mode === 'required'
                ? 'You have used all free trial reports. Pick Basic, Mid, or Premium to start your next Revue.'
                : 'Pick Basic, Mid, or Premium for your next report, or close to keep using your free trial.'}
            </p>
          </div>
          {allowDismiss ? (
            <button type="button" className="button button--ghost" onClick={onClose}>
              Close
            </button>
          ) : null}
        </header>

        <p className="tier-picker-modal__balance">
          Credit balance: <strong>{creditBalance}</strong>
          {creditBalance === 0 ? (
            <>
              {' '}
              ·{' '}
              <Link href="/account?tab=plans&buy=1" className="tier-picker-modal__buy-link">
                Buy credits
              </Link>
            </>
          ) : null}
        </p>

        <CreditBreakdown variant="inline" className="tier-picker-modal__breakdown" />

        <div className="tier-picker-modal__options">
          {PAID_TIER_OPTIONS.map((option) => {
            const disabled = creditBalance < option.creditCost;
            return (
              <TierCard
                key={option.tier}
                option={option}
                selected={selectedTier === option.tier}
                disabled={disabled}
                onSelect={setSelectedTier}
              />
            );
          })}
        </div>

        {!hasAffordableTier ? (
          <p className="tier-picker-modal__notice">
            You need credits to continue.{' '}
            <Link href="/account?tab=plans&buy=1" className="tier-picker-modal__buy-link">
              Buy credits
            </Link>{' '}
            on your account page, then return here to pick a tier.
          </p>
        ) : null}

        {submitError ? <p className="field-group__message field-group__message--error">{submitError}</p> : null}

        <div className="tier-picker-modal__actions">
          {allowDismiss ? (
            <button type="button" className="button button--ghost" onClick={onClose} disabled={isSubmitting}>
              Cancel
            </button>
          ) : null}
          <button
            type="button"
            className="button button--primary"
            onClick={() => void handleConfirm()}
            disabled={isSubmitting || !selectedTier || !hasAffordableTier}
          >
            {isSubmitting ? 'Confirming...' : 'Continue with selected tier'}
          </button>
        </div>
      </div>
    </div>
  );
}
