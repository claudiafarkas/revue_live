import { useEffect, useState } from 'react';
import { CreditBreakdown } from './CreditBreakdown';
import { TIER_PRICES } from '../data/pricing';
import { TIER_CREDIT_COST } from '../types/credits';
import type { UserCreditsResponse } from '../types/credits';
import { authenticatedApiFetch, readJsonResponse } from '../utils/api';
import { formatPriceCents } from '../utils/formatPrice';

type CreditBundle = {
  bundle_id: string;
  name: string;
  credits: number;
  bonus_credits: number;
  total_credits: number;
  price_cents: number;
  description: string;
};

type BuyCreditsModalProps = {
  isOpen: boolean;
  credits: UserCreditsResponse | null;
  onClose: () => void;
};

const SINGLE_PURCHASES = [
  { productId: 'basic', label: 'Basic report', credits: TIER_CREDIT_COST.basic, price: TIER_PRICES.basic },
  { productId: 'mid', label: 'Mid report', credits: TIER_CREDIT_COST.mid, price: TIER_PRICES.mid },
  { productId: 'premium', label: 'Premium report', credits: TIER_CREDIT_COST.premium, price: TIER_PRICES.premium },
];

export function BuyCreditsModal({ isOpen, credits, onClose }: BuyCreditsModalProps) {
  const [bundles, setBundles] = useState<CreditBundle[]>([]);
  const [loadingBundles, setLoadingBundles] = useState(false);
  const [checkoutProductId, setCheckoutProductId] = useState<string | null>(null);
  const [checkoutError, setCheckoutError] = useState('');

  useEffect(() => {
    if (!isOpen) {
      return;
    }

    let cancelled = false;

    async function loadBundles() {
      setLoadingBundles(true);
      try {
        const response = await authenticatedApiFetch('/user/bundles');
        const body = (await readJsonResponse(response)) as CreditBundle[] | { detail?: string } | null;
        if (!cancelled && response.ok && Array.isArray(body)) {
          setBundles(body);
        }
      } catch {
        if (!cancelled) {
          setBundles([]);
        }
      } finally {
        if (!cancelled) {
          setLoadingBundles(false);
        }
      }
    }

    void loadBundles();

    return () => {
      cancelled = true;
    };
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen) {
      setCheckoutError('');
      setCheckoutProductId(null);
    }
  }, [isOpen]);

  async function startCheckout(productId: string) {
    setCheckoutError('');
    setCheckoutProductId(productId);

    try {
      const response = await authenticatedApiFetch('/payments/checkout-session', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ product_id: productId }),
      });
      const body = (await readJsonResponse(response)) as { url?: string; detail?: string } | null;

      if (!response.ok || !body?.url) {
        const detail =
          body && typeof body.detail === 'string'
            ? body.detail
            : 'Unable to start checkout. Please try again.';
        throw new Error(detail);
      }

      window.location.href = body.url;
    } catch (checkoutStartError) {
      const message =
        checkoutStartError instanceof Error ? checkoutStartError.message : 'Unable to start checkout.';
      setCheckoutError(message);
      setCheckoutProductId(null);
    }
  }

  if (!isOpen) {
    return null;
  }

  const creditBalance = credits?.credit_balance ?? 0;
  const onTrial = credits?.is_admin || (credits?.free_reports_remaining ?? 0) > 0;

  return (
    <div className="buy-credits-modal" role="dialog" aria-modal="true" aria-labelledby="buy-credits-title">
      <button type="button" className="buy-credits-modal__backdrop" aria-label="Close buy credits" onClick={onClose} />
      <div className="buy-credits-modal__panel">
        <header className="buy-credits-modal__header">
          <div>
            <p className="eyebrow">Buy credits</p>
            <h2 id="buy-credits-title">Add credits to your account</h2>
            <p className="buy-credits-modal__intro">
              Pay-as-you-go — no subscriptions. Spend credits when you start a report.
            </p>
          </div>
          <button type="button" className="button button--ghost" onClick={onClose}>
            Close
          </button>
        </header>

        <div className="buy-credits-modal__balance">
          <span>Current balance</span>
          <strong>{onTrial && !credits?.is_admin ? `${credits?.free_reports_remaining ?? 0} trial report${(credits?.free_reports_remaining ?? 0) === 1 ? '' : 's'} left` : `${creditBalance} credit${creditBalance === 1 ? '' : 's'}`}</strong>
        </div>

        <CreditBreakdown variant="panel" />

        {checkoutError ? (
          <p className="field-group__message field-group__message--error">{checkoutError}</p>
        ) : null}

        <div className="buy-credits-modal__section">
          <h3>Single purchases</h3>
          <ul className="buy-credits-modal__options">
            {SINGLE_PURCHASES.map((option) => (
              <li key={option.productId} className="buy-credits-modal__option">
                <div>
                  <strong>{option.label}</strong>
                  <span>
                    {option.credits} credit{option.credits === 1 ? '' : 's'} · {option.price}
                  </span>
                </div>
                <button
                  type="button"
                  className="button button--secondary"
                  disabled={checkoutProductId !== null}
                  onClick={() => {
                    void startCheckout(option.productId);
                  }}
                >
                  {checkoutProductId === option.productId ? 'Redirecting...' : 'Buy'}
                </button>
              </li>
            ))}
          </ul>
        </div>

        <div className="buy-credits-modal__section">
          <h3>Credit bundles</h3>
          {loadingBundles ? <p className="field-group__message">Loading bundles...</p> : null}
          {!loadingBundles && !bundles.length ? (
            <p className="field-group__message">Bundle options are unavailable right now.</p>
          ) : null}
          <ul className="buy-credits-modal__options">
            {bundles.map((bundle) => (
              <li key={bundle.bundle_id} className="buy-credits-modal__option buy-credits-modal__option--bundle">
                <div>
                  <strong>{bundle.name}</strong>
                  <span>
                    {bundle.total_credits} credits · {formatPriceCents(bundle.price_cents)}
                  </span>
                  <span className="buy-credits-modal__option-note">{bundle.description}</span>
                </div>
                <button
                  type="button"
                  className="button button--secondary"
                  disabled={checkoutProductId !== null}
                  onClick={() => {
                    void startCheckout(bundle.bundle_id);
                  }}
                >
                  {checkoutProductId === bundle.bundle_id ? 'Redirecting...' : 'Buy bundle'}
                </button>
              </li>
            ))}
          </ul>
        </div>

        <p className="buy-credits-modal__notice">
          Secure checkout is powered by Stripe. You&apos;ll be redirected to complete payment, then returned here.
        </p>
      </div>
    </div>
  );
}
