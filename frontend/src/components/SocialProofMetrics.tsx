const METRICS = [
  {
    id: 'reports',
    stamp: 'Vol. I',
    value: '100+',
    label: 'reports generated',
    whimsy: 'Resumes read, gaps named, priorities sorted — not just another generic AI dump.',
    toneClass: 'social-proof-metric--reports',
  },
  {
    id: 'rating',
    stamp: 'Verified',
    value: '4/5',
    label: 'average user rating',
    whimsy: 'We asked. They answered. Nobody left us on read.',
    toneClass: 'social-proof-metric--rating',
    stars: 4,
  },
] as const;

function StarRating({ filled }: { filled: number }) {
  return (
    <div className="social-proof-metric__stars" aria-hidden="true">
      {Array.from({ length: 5 }, (_, index) => (
        <span key={index} className={index < filled ? 'social-proof-metric__star social-proof-metric__star--on' : 'social-proof-metric__star'}>
          ★
        </span>
      ))}
    </div>
  );
}

export function SocialProofMetrics() {
  return (
    <article className="social-proof-metrics" aria-label="Social proof metrics">
      <header className="social-proof-metrics__header">
        <p className="eyebrow">By the numbers</p>
        <p className="social-proof-metrics__tagline">Proof, not puffery — a few figures from the Revue desk.</p>
      </header>

      <div className="social-proof-metrics__tiles">
        {METRICS.map((metric) => (
          <div key={metric.id} className={`social-proof-metric ${metric.toneClass}`}>
            <p className="social-proof-metric__stamp">{metric.stamp}</p>
            {'stars' in metric && metric.stars ? <StarRating filled={metric.stars} /> : null}
            <p className="social-proof-metric__value">{metric.value}</p>
            <p className="social-proof-metric__label">{metric.label}</p>
            <p className="social-proof-metric__whimsy">{metric.whimsy}</p>
          </div>
        ))}
      </div>

      <p className="social-proof-metrics__footnote">↑ real candidates, real job searches, zero resume resale.</p>
    </article>
  );
}
