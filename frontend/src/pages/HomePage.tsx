import Link from 'next/link';

const workflow = [
  'Add job postings',
  'Upload your resume',
  'Get your personalized Revue Report',
];

const plans = [
  {
    name: 'Explorer',
    price: '$0',
    cadence: '/month',
    badge: 'Free tier',
    cardClass: 'account-plan-card account-plan-card--free',
    features: [
      '3 generations per month',
      'Basic match score only',
      'No scoring breakdown',
      'No recommendations',
      'No report download/export',
      'No sharing links',
    ],
  },
  {
    name: 'Pathfinder',
    price: '$15',
    cadence: '/month',
    badge: 'Most Popular',
    cardClass: 'account-plan-card account-plan-card--pro',
    features: [
      '10 to 12 generations per month',
      'Full scoring breakdown',
      'Recommendations section',
      'PDF export/download',
    ],
  },
  {
    name: 'Trailblazer',
    price: '$25',
    cadence: '/month',
    badge: 'Advanced',
    cardClass: 'account-plan-card account-plan-card--team',
    features: [
      '15 to 25 generations per month',
      'Everything in Pathfinder',
      'Shareable report links',
      'Version comparison (compare resume v1 vs v2)',
      'Role targeting presets (save multiple target job profiles)',
      'Extended history (6 to 12 months)',
      'Industry specific interview prep (based on the JD)',
    ],
  },
];

const usecases = [
  {
    goal: 'Preparing for new roles',
    description: 'Understand what employers really want before interviews. Identify patterns across multiple job descriptions to see what matters most.',
  },
  {
    goal: 'Career transition planning',
    description: 'See exactly where your experience aligns and where you have gaps. Get clear priorities for what to learn or emphasize.',
  },
  {
    goal: 'Interview preparation',
    description: 'Know what to expect and prepare targeted examples. Build confidence by understanding the role deeply.',
  },
  {
    goal: 'Resume optimization',
    description: 'Get specific feedback on how well your resume matches what employers are looking for in your target roles.',
  },
];

export function HomePage() {
  return (
    <div className="home-stack">
      <section className="hero-panel">
        <div className="hero-panel__copy">
          <h2 className="hero-panel__brand">Revue.ai</h2>
          <h1>Your Career, Thoughtfully Reviewed.</h1>
          <p className="lede">
            Revue.ai turns scattered job descriptions and one resume into a calm,
            structured editorial report you can actually use.
          </p>

          <div className="hero-panel__actions">
            <Link href="/postings" className="button button--primary">
              Start Your Revue
            </Link>
            <a href="#how-it-works" className="button button--secondary">
              Explore the flow
            </a>
          </div>
        </div>

        <div className="hero-panel__feature-card">
          <p className="eyebrow" style={{ marginBottom: '10px' }}>Editorial Snapshot</p>
          <div className="feature-card__row">
            <span>Common requirements</span>
            <strong>Communication, systems thinking, product intuition</strong>
          </div>
          <div className="feature-card__row">
            <span>Resume alignment</span>
            <strong>Strong on execution, lighter on quantifiable leadership</strong>
          </div>
          <div className="feature-card__row">
            <span>Interview focus</span>
            <strong>Metrics, scope, and cross-functional influence</strong>
          </div>
        </div>
      </section>

      <section className="magazine-grid">
        <div className="section-intro">
          <p className="eyebrow">Why Revue</p>
          <h2>Clarity over overwhelm—for your next chapter</h2>
        </div>
        <p className="mission-statement">
          Career decisions shouldn't come from intuition alone. Revue.ai reads the job market, reviews your background, and tells you exactly where
          you fit. Save the analysis time. Use that energy for what matters: growth, interviews, and your next move.
        </p>
      </section>

      <section className="magazine-grid" id="how-it-works">
        <div className="section-intro">
          <p className="eyebrow">How It Works</p>
          <h2>A measured, three-page flow</h2>
        </div>
        <div className="card-grid card-grid--three">
          {workflow.map((item, index) => (
            <article key={item} className={`editorial-card editorial-card--section-${index + 1}`}>
              <p className="editorial-card__index">0{index + 1}</p>
              <h3>{item}</h3>
              <p>
                {index === 0 && 'Bring in target roles so Revue can identify what employers repeat.'}
                {index === 1 && 'Upload your resume as a PDF and set the review in motion.'}
                {index === 2 && 'Receive a structured report that highlights fit, gaps, and priorities.'}
              </p>
            </article>
          ))}
        </div>
      </section>

      <section className="magazine-grid">
        <div className="section-intro">
          <p className="eyebrow">Use Cases</p>
          <h2>When Revue.ai helps most</h2>
        </div>
        <div className="usecases-grid">
          {usecases.map((usecase) => (
            <div key={usecase.goal} className="usecase-card">
              <h3>{usecase.goal}</h3>
              <p>{usecase.description}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="magazine-grid">
        <div className="section-intro">
          <p className="eyebrow">Pricing</p>
          <h2>Designed for clarity, not overwhelm</h2>
        </div>
        <div className="account-plan-grid">
          {plans.map((plan) => (
            <article key={plan.name} className={plan.cardClass} aria-label={`${plan.name} plan`}>
              <p className="account-plan-card__badge">{plan.badge}</p>
              <h3>{plan.name}</h3>
              <p className="account-plan-card__price">{plan.price}<span>{plan.cadence}</span></p>
              <ul className="account-plan-card__features">
                {plan.features.map((feature) => (
                  <li key={feature}>{feature}</li>
                ))}
              </ul>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}