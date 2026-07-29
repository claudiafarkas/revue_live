import Link from 'next/link';
import { useRouter } from 'next/router';
import type { UserCreditsResponse } from '../types/credits';

type HomeStartModalProps = {
  isOpen: boolean;
  credits: UserCreditsResponse | null;
  onClose: () => void;
  onBuyCredits?: () => void;
};

export function HomeStartModal({ isOpen, credits, onClose, onBuyCredits }: HomeStartModalProps) {
  const router = useRouter();

  if (!isOpen) {
    return null;
  }

  const paidCredits = credits?.credit_balance ?? 0;
  const hasPaidCredits = paidCredits > 0;

  return (
    <div className="home-start-modal" role="dialog" aria-modal="true" aria-labelledby="home-start-modal-title">
      <button type="button" className="home-start-modal__backdrop" aria-label="Close dialog" onClick={onClose} />
      <div className="home-start-modal__panel">
        <div className="home-start-modal__header">
          <h2 id="home-start-modal-title">Free trial used</h2>
          <button type="button" className="button button--ghost" onClick={onClose}>
            Close
          </button>
        </div>

        {hasPaidCredits ? (
          <>
            <p className="home-start-modal__intro">
              You have already used your free trial report. You currently have{' '}
              <strong>
                {paidCredits} paid credit{paidCredits === 1 ? '' : 's'}
              </strong>
              .
            </p>
            <p className="home-start-modal__intro">Would you like to start a new report or buy more credits?</p>
            <div className="home-start-modal__actions">
              <button
                type="button"
                className="button button--primary"
                onClick={() => {
                  onClose();
                  void router.push('/postings');
                }}
              >
                Start a report
              </button>
              <Link href="/account?tab=plans" className="button button--secondary" onClick={onClose}>
                View plans
              </Link>
              {onBuyCredits ? (
                <button type="button" className="button button--ghost" onClick={onBuyCredits}>
                  Buy more credits
                </button>
              ) : null}
            </div>
          </>
        ) : (
          <>
            <p className="home-start-modal__intro">
              You have already used your free trial report and do not have any paid credits yet.
            </p>
            <p className="home-start-modal__intro">Choose a plan to continue with Basic, Mid, or Premium reports.</p>
            <div className="home-start-modal__actions">
              <Link href="/account?tab=plans&buy=1" className="button button--primary" onClick={onClose}>
                View payment options
              </Link>
              <button type="button" className="button button--ghost" onClick={onClose}>
                Not now
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
