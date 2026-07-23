import { useEffect, useState } from 'react';
import { CreditBreakdown } from './CreditBreakdown';
import { TIER_PRICES } from '../data/pricing';
import { TIER_CREDIT_COST } from '../types/credits';
import type { UserCreditsResponse } from '../types/credits';
import { authenticatedApiFetch, getApiBaseUrl, readJsonResponse } from '../utils/api';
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

type PaymentsStatus = {
  checkout_enabled: boolean;
  configured_products: string[];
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

async function fetchPaymentsStatus(): Promise<PaymentsStatus | null> {
  try {
    const response = await fetch(`${getApiBaseUrl()}/payments/status`);
    const body = (await readJsonResponse(response)) as PaymentsStatus | null;
    if (!response.ok || !body || typeof body.checkout_enabled !== 'boolean') {
      return null;
    }
    return body;
  } catch {
    return null;
  }
}

export function BuyCreditsModal({ isOpen, credits, onClose }: BuyCreditsModalProps) {
  const [bundles, setBundles] = useState<CreditBundle[]>([]);
  const [loadingBundles, setLoadingBundles] = useState(false);
  const [paymentsStatus, setPaymentsStatus] = useState<PaymentsStatus | null>(null);
  const [loadingStatus, setLoadingStatus] = useState(false);
  const [checkoutProductId, setCheckoutProductId] = useState<string | null>(null);
  const [checkoutError, setCheckoutError] = useState('');

  useEffect(() => {
    if (!isOpen) {
      return;
    }

    let cancelled = false;

    async function loadModalData() {
      setLoadingBundles(true);
      setLoadingStatus(true);
      setCheckoutError('');

      const [bundlesResponse, status] = await Promise.all([
        authenticatedApiFetch('/user/bundles').catch(() => null),
        fetchPaymentsStatus(),
      ]);

      if (cancelled) {
        return;
      }

      if (bundlesResponse?.ok) {
        const body = (await readJsonResponse(bundlesResponse)) as CreditBundle[] | null;
        setBundles(Array.isArray(body) ? body : []);
      } else {
        setBundles([]);
      }

      setPaymentsStatus(status);
      setLoadingBundles(false);
      setLoadingStatus(false);
    }

    void loadModalData();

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
  const checkoutReady = paymentsStatus?.checkout_enabled === true;

  function isProductReady(productId: string): boolean {
    return checkoutReady && (paymentsStatus?.configured_products.includes(productId) ?? false);
  }

  function checkoutDisabledReason(productId: string): string | undefined {
    if (loadingStatus) {
      return 'Checking checkout availability...';
    }
    if (!paymentsStatus) {
      return 'Unable to reach the payment service. Is the backend running?';
    }
    if (!paymentsStatus.checkout_enabled) {
      return 'Stripe is not configured on the server yet.';
    }
    if (!isProductReady(productId)) {
      return 'This product is missing a Stripe price ID in server config.';
    }
    return undefined;
  }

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

        {loadingStatus ? <p className="field-group__message">Checking checkout availability...</p> : null}
        {!loadingStatus && !checkoutReady ? (
          <p className="field-group__message field-group__message--error">
            {checkoutDisabledReason('basic') ??
              'Checkout is unavailable. Add Stripe keys to the backend .env and restart the API.'}
          </p>
        ) : null}

        {checkoutError ? (
          <p className="field-group__message field-group__message--error">{checkoutError}</p>
        ) : null}

        <div className="buy-credits-modal__section">
          <h3>Single purchases</h3>
          <ul className="buy-credits-modal__options">
            {SINGLE_PURCHASES.map((option) => {
              const productReady = isProductReady(option.productId);
              const disabledReason = checkoutDisabledReason(option.productId);
              const isRedirecting = checkoutProductId === option.productId;

              return (
                <li key={option.productId} className="buy-credits-modal__option">
                  <div>
                    <strong>{option.label}</strong>
                    <span>
                      {option.credits} credit{option.credits === 1 ? '' : 's'} · {option.price}
                    </span>
                  </div>
                  <button
                    type="button"
                    className={productReady ? 'button button--primary' : 'button button--secondary'}
                    disabled={!productReady || checkoutProductId !== null}
                    title={disabledReason}
                    onClick={() => {
                      void startCheckout(option.productId);
                    }}
                  >
                    {isRedirecting ? 'Redirecting...' : 'Buy'}
                  </button>
                </li>
              );
            })}
          </ul>
        </div>

        <div className="buy-credits-modal__section">
          <h3>Credit bundles</h3>
          {loadingBundles ? <p className="field-group__message">Loading bundles...</p> : null}
          {!loadingBundles && !bundles.length ? (
            <p className="field-group__message">Bundle options are unavailable right now.</p>
          ) : null}
          <ul className="buy-credits-modal__options">
            {bundles.map((bundle) => {
              const productReady = isProductReady(bundle.bundle_id);
              const disabledReason = checkoutDisabledReason(bundle.bundle_id);
              const isRedirecting = checkoutProductId === bundle.bundle_id;

              return (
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
                    className={productReady ? 'button button--primary' : 'button button--secondary'}
                    disabled={!productReady || checkoutProductId !== null}
                    title={disabledReason}
                    onClick={() => {
                      void startCheckout(bundle.bundle_id);
                    }}
                  >
                    {isRedirecting ? 'Redirecting...' : 'Buy bundle'}
                  </button>
                </li>
              );
            })}
          </ul>
        </div>

        <p className="buy-credits-modal__notice">
          {checkoutReady
            ? "Secure checkout is powered by Stripe. You'll be redirected to complete payment, then returned here."
            : 'Once Stripe is configured locally, restart the backend and reopen this modal.'}
        </p>
      </div>
    </div>
  );
}
