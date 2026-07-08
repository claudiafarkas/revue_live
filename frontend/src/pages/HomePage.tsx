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
      'Basic scoring breakdown',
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
      'Everything in Explorer',
      '+',
      'Full scoring breakdown',
      'Recommendations section',
      'PDF export/download',
    ],
  },
  {
    name: 'Trailblazer',
    price: '$30',
    cadence: '/month',
    badge: 'Advanced',
    cardClass: 'account-plan-card account-plan-card--team',
    features: [
      '15 to 25 generations per month',
      'Everything in Pathfinder',
      '+',
      'Shareable report links',
      'Version comparison (compare resume v1 vs v2)',
      'Industry specific interview prep',
    ],
  },
];

const comparisonRows = [
  {
    feature: 'Monthly generations',
    explorer: '3',
    pathfinder: '10 to 12',
    trailblazer: '15 to 25',
  },
  {
    feature: 'Scoring breakdown',
    explorer: 'Basic',
    pathfinder: 'Full',
    trailblazer: 'Full',
  },
  {
    feature: 'Recommendations section',
    explorer: 'No',
    pathfinder: 'Yes',
    trailblazer: 'Yes',
  },
  {
    feature: 'PDF export',
    explorer: 'No',
    pathfinder: 'Yes',
    trailblazer: 'Yes',
  },
  {
    feature: 'Shareable report links',
    explorer: 'No',
    pathfinder: 'No',
    trailblazer: 'Yes',
  },
  {
    feature: 'Version comparison',
    explorer: 'No',
    pathfinder: 'No',
    trailblazer: 'Yes',
  },
  {
    feature: 'Industry interview prep',
    explorer: 'No',
    pathfinder: 'No',
    trailblazer: 'Yes',
  },
];

const faqs = [
  {
    question: 'Why not just use a generic AI prompt?',
    answer: 'Generic prompts can be useful, but Revue applies a consistent scoring framework and repeatable structure so your outputs stay comparable and decision-ready across roles.',
  },
  {
    question: 'What counts as one generation?',
    answer: 'One complete report created from your current resume plus selected job postings.',
  },
  {
    question: 'Can I cancel any time?',
    answer: 'Yes. You can cancel your plan from your account settings before your next billing cycle.',
  },
  {
    question: 'How is scoring calculated?',
    answer: 'Revue uses a repeatable rubric that compares role requirements with resume signals across skills, impact, and role fit.',
  },
  {
    question: 'Do you sell my resume data?',
    answer: 'No. Your uploads are used only to generate your report and are not sold to third parties.',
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
        <div className="social-proof-grid">
          <article className="social-proof-card">
            <p className="eyebrow">Candidate feedback</p>
            <blockquote>
              "I stopped rewriting blindly. Revue showed exactly where I was strong and what to fix, and I landed two interviews in three weeks."
            </blockquote>
            <p className="social-proof-card__author">Avery M. | Product Operations Candidate</p>
          </article>
          <article className="social-proof-metrics" aria-label="social proof metrics">
            <div>
              <strong>1,200+</strong>
              <span>reports generated</span>
            </div>
            <div>
              <strong>4.8/5</strong>
              <span>average user rating</span>
            </div>
            <div>
              <strong>2.1x faster</strong>
              <span>interview readiness time</span>
            </div>
          </article>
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
        <p className="privacy-note">
          Privacy first: your resume and job data are used only for your report generation and are never sold.
        </p>
      </section>

      <section className="magazine-grid">
        <div className="section-intro">
          <p className="eyebrow">Sample Report</p>
          <h2>See the actual deliverable before you subscribe</h2>
        </div>
        <div className="sample-report-grid">
          <figure className="sample-report-card sample-report-card--media">
            <img
              src="/revue_report_pic.png"
              alt="Sample Revue pricing and plan comparison screenshot."
              className="sample-report-card__image"
            />
            <figcaption className="sample-report-card__caption">
              Plan and feature snapshot: clear tier boundaries for generations, scoring depth, and advanced reporting features.
            </figcaption>
          </figure>
          <figure className="sample-report-card sample-report-card--accent sample-report-card--media">
            <img
              src="/revue_report_pic_2.png"
              alt="Sample Revue fit overview showing match score, fit level, alignment similarity, and fit legend."
              className="sample-report-card__image"
            />
            <figcaption className="sample-report-card__caption">
              Real preview of the Fit Overview block from a generated report. It combines keyword overlap and alignment similarity so you can quickly see
              both your current level and the next improvement threshold.
            </figcaption>
          </figure>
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
              <div className="account-plan-card__header">
                <h3>{plan.name}</h3>
                <p className="account-plan-card__price">{plan.price}<span>{plan.cadence}</span></p>
              </div>
              <ul className="account-plan-card__features">
                {plan.features.map((feature) => (
                  <li key={`${plan.name}-${feature}`} className={feature === '+' ? 'account-plan-card__separator' : undefined}>
                    {feature}
                  </li>
                ))}
              </ul>
            </article>
          ))}
        </div>

        <div className="pricing-table-wrap" aria-label="plan comparison">
          <table className="pricing-table">
            <thead>
              <tr>
                <th>Feature</th>
                <th>Explorer</th>
                <th>Pathfinder</th>
                <th>Trailblazer</th>
              </tr>
            </thead>
            <tbody>
              {comparisonRows.map((row) => (
                <tr key={row.feature}>
                  <td>{row.feature}</td>
                  <td>{row.explorer}</td>
                  <td>{row.pathfinder}</td>
                  <td>{row.trailblazer}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

      </section>

      <section className="magazine-grid" id="faq">
        <div className="section-intro">
          <p className="eyebrow">FAQ</p>
          <h2>Questions before you start</h2>
        </div>
        <div className="faq-list">
          {faqs.map((faq, index) => (
            <details key={faq.question} className="faq-item" open={index === 0}>
              <summary>{faq.question}</summary>
              <p>{faq.answer}</p>
            </details>
          ))}
        </div>
      </section>

      <section className="magazine-grid closing-cta">
        <div className="section-intro">
          <p className="eyebrow">Ready When You Are</p>
          <h2>Bring your resume. We will handle the signal extraction.</h2>
          <p className="lede">Upload once, get a structured analysis, and walk into interviews with a clearer strategy.</p>
        </div>
        <div className="closing-cta__actions">
          <Link href="/postings" className="button button--primary">
            Start Your Review
          </Link>
          <Link href="/signup" className="button button--ghost">
            Create an account
          </Link>
        </div>
      </section>
    </div>
  );
}