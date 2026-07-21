import Link from 'next/link';
import { useEffect, useState } from 'react';

type CompareSimilarBannerProps = {
  currentJobId: string;
  priorJobId: string;
  priorLabel: string;
};

function dismissKey(currentJobId: string, priorJobId: string) {
  return `revue-compare-banner-dismissed:${currentJobId}:${priorJobId}`;
}

export function CompareSimilarBanner({ currentJobId, priorJobId, priorLabel }: CompareSimilarBannerProps) {
  const [dismissed, setDismissed] = useState(true);

  useEffect(() => {
    if (typeof window === 'undefined') {
      return;
    }
    setDismissed(window.sessionStorage.getItem(dismissKey(currentJobId, priorJobId)) === '1');
  }, [currentJobId, priorJobId]);

  if (dismissed) {
    return null;
  }

  function handleDismiss() {
    window.sessionStorage.setItem(dismissKey(currentJobId, priorJobId), '1');
    setDismissed(true);
  }

  const compareHref = `/compare?a=${encodeURIComponent(priorJobId)}&b=${encodeURIComponent(currentJobId)}`;

  return (
    <div className="compare-similar-banner" role="status">
      <p>
        You have a prior report for <strong>{priorLabel}</strong>.{' '}
        <Link href={compareHref} className="compare-similar-banner__link">
          Compare versions
        </Link>
      </p>
      <button type="button" className="compare-similar-banner__dismiss" aria-label="Dismiss compare suggestion" onClick={handleDismiss}>
        ×
      </button>
    </div>
  );
}
