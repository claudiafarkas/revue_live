'use client';

import Link from 'next/link';
import { SampleReportCarousel } from '../components/SampleReportCarousel';

const workflow = [
  'Add job postings',
  'Upload your resume',
  'Get your personalized Revue Report',
];

const reportSlides = [
  {
    src: '/revue_report_pic.png',
    alt: 'Sample Revue report showing strengths, gaps, and recommendations.',
    caption:
      'The full Revue Report: fit overview, strengths, gaps, and recommended next steps — included on every tier.',
  },
  {
    src: '/revue_report_pic_2.png',
    alt: 'Sample Revue fit overview showing match score, fit level, alignment similarity, and fit legend.',
    caption:
      'Fit Overview combines keyword overlap and alignment similarity so you can see where you stand and what to improve next.',
  },
];

const plans = [
  {
    name: 'Basic',
    price: '$2',
    cadence: '/report',
    badge: 'Take it with you',
    cardClass: 'account-plan-card account-plan-card--basic',
    features: [
      'Full Revue Report (same as trial)',
      'Formatted PDF download',
      '30-day report storage',
      'Up to 5 job postings',
      'Shareable report link',
    ],
    note: 'Best when you want to keep and share your report.',
  },
  {
    name: 'Mid',
    price: '$3',
    cadence: '/report',
    badge: 'Most Popular',
    cardClass: 'account-plan-card account-plan-card--pro',
    features: [
      'Everything in Basic',
      'Target role snapshot',
      '1 quick-win rewrite tip',
      'Up to 8 job postings',
      'Teasers for Premium features',
    ],
    note: 'Best when you are applying to a specific role.',
  },
  {
    name: 'Premium',
    price: '$5',
    cadence: '/report',
    badge: 'Land the role',
    cardClass: 'account-plan-card account-plan-card--team',
    features: [
      'Everything in Mid',
      'Target role deep-dive',
      'Full rewrite workspace',
      'Interview prep',
      'Permanent storage · up to 10 postings',
    ],
    note: 'Best when you want full prep for one application.',
  },
];

const bundles = [
  {
    name: 'Starter Pack',
    credits: '5 credits',
    price: '$9',
    description: 'Mix of reports for a light search week.',
  },
  {
    name: 'Job Search Bundle',
    credits: '10 credits',
    price: '$15',
    description: 'Eight credits plus two bonus — enough for a full search cycle.',
  },
  {
    name: 'Premium Focus',
    credits: '15 credits',
    price: '$20',
    description: 'Five premium-depth reports at a lower per-report cost.',
  },
  {
    name: 'Career Sprint',
    credits: '10 credits',
    price: '$14',
    description: 'Balanced basic, mid, and premium mix for two active weeks.',
  },
];

const comparisonRows = [
  {
    feature: 'Price',
    trial: '3 free reports',
    basic: '$2 / report',
    mid: '$3 / report',
    premium: '$5 / report',
  },
  {
    feature: 'Job postings max',
    trial: '3',
    basic: '5',
    mid: '8',
    premium: '10',
  },
  {
    feature: 'Full Revue Report',
    trial: 'Yes',
    basic: 'Yes',
    mid: 'Yes',
    premium: 'Yes',
  },
  {
    feature: 'Shareable link',
    trial: 'Yes',
    basic: 'Yes',
    mid: 'Yes',
    premium: 'Yes',
  },
  {
    feature: 'PDF download',
    trial: 'No',
    basic: 'Yes',
    mid: 'Yes',
    premium: 'Yes',
  },
  {
    feature: 'Report storage',
    trial: 'While active',
    basic: '30 days',
    mid: '30 days',
    premium: 'Permanent',
  },
  {
    feature: 'Target role snapshot',
    trial: 'Teaser',
    basic: 'Teaser',
    mid: 'Yes',
    premium: 'Yes',
  },
  {
    feature: 'Rewrite workspace',
    trial: 'Teaser',
    basic: 'Teaser',
    mid: '1 tip',
    premium: 'Full',
  },
  {
    feature: 'Interview prep',
    trial: 'Teaser',
    basic: 'Teaser',
    mid: 'Teaser',
    premium: 'Full',
  },
  {
    feature: 'Version compare',
    trial: 'No',
    basic: 'Score delta',
    mid: 'Score delta',
    premium: 'Full narrative',
  },
];

const faqs = [
  {
    question: 'How do credits work?',
    answer:
      'You start with 3 free trial reports — no credit card required. After that, you buy credits and spend them per report: Basic costs 1 credit ($2), Mid costs 2 credits ($3), and Premium costs 3 credits ($5). Credits do not expire.',
  },
  {
    question: 'What counts as one report?',
    answer:
      'One complete Revue Report from your resume plus your selected job postings. Credits are consumed when you upload your resume and processing begins.',
  },
  {
    question: 'What is the difference between trial and Basic?',
    answer:
      'The report content is the same. Basic adds a formatted PDF download, 30-day storage, and up to 5 job postings. Trial gives you 3 free reports with up to 3 postings each.',
  },
  {
    question: 'Why pay for PDF download instead of browser print?',
    answer:
      'Browser print (Cmd+P) breaks page layout, cuts off sections, and looks unprofessional. A Basic report includes a properly formatted PDF built for sharing with mentors or saving in your job search folder.',
  },
  {
    question: 'Can I upgrade a report after it is generated?',
    answer:
      'Yes. If you run a Basic or Mid report, you can upgrade that same report to a higher tier for the credit difference — without re-running the full pipeline.',
  },
  {
    question: 'How is scoring calculated?',
    answer:
      'Revue uses a repeatable rubric that compares role requirements with resume signals across skills, impact, and role fit.',
  },
  {
    question: 'Do you sell my resume data?',
    answer: 'No. Your uploads are used only to generate your report and are not sold to third parties.',
  },
];

const usecases = [
  {
    goal: 'Applying to a specific role',
    description:
      'Paste the job posting, upload your resume, and see exactly how you fit — before you spend hours tailoring an application.',
    points: ['Match score and gap analysis for that role', 'Keywords you have vs. what is missing', 'Clear next steps to strengthen your application'],
  },
  {
    goal: 'Exploring a new career direction',
    description:
      'Add several job postings in the same field and see where your experience aligns across the board — and where the gaps repeat.',
    points: ['Patterns across multiple postings', 'Role positioning guidance', 'Priorities for what to learn or emphasize'],
  },
  {
    goal: 'Updating your resume',
    description:
      'Stop guessing what to change. Revue tells you what employers in your target roles actually ask for — and whether your resume shows it.',
    points: ['Strengths backed by posting overlap', 'Under-emphasized skills and keywords', 'Mid and Premium tiers add rewrite suggestions'],
  },
  {
    goal: 'Preparing for interviews',
    description:
      'Walk in knowing the role language, your strongest proof points, and the gaps you should be ready to address.',
    points: ['Talking points from your report strengths', 'Premium: likely questions and gap scripts', 'Confidence from understanding the role deeply'],
  },
  {
    goal: 'Comparing how you fit across roles',
    description:
      'Not sure which path is the better bet? Run reports against different posting sets and compare where your resume reads strongest.',
    points: ['Side-by-side fit across role families', 'See which gaps are role-specific vs. recurring', 'Make a clearer call on where to focus your search'],
  },
  {
    goal: 'Getting a second opinion without the wait',
    description:
      'Share your report link with a mentor, coach, or friend — they see the same structured analysis you do, without you re-explaining everything.',
    points: ['Shareable link on every tier', 'PDF download on Basic and above', 'Structured format that is easy to discuss'],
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
            <Link href="/signup" className="button button--primary">
              Start with 3 free reports
            </Link>
            <a href="#pricing" className="button button--secondary">
              See pricing
            </a>
          </div>
          <p className="hero-panel__trial-note">No credit card. No commitment. Free until your trial credits run out.</p>
        </div>

        <div className="hero-panel__feature-card hero-panel__feature-card--mission">
          <p className="eyebrow">Why Revue</p>
          <h3 className="hero-panel__mission-title">Clarity over overwhelm—for your next chapter</h3>
          <p className="hero-panel__mission-copy">
            Career decisions should not come from guesswork. Revue reads your target roles, reviews your resume,
            and shows you where you fit — so you can spend less time analyzing and more time applying with confidence.
          </p>
          <ul className="hero-panel__mission-list">
            <li>One calm report instead of scattered notes and generic AI prompts</li>
            <li>Repeatable scoring you can compare across roles and resume versions</li>
            <li>Clear priorities: what to fix first, not a wall of suggestions</li>
          </ul>
        </div>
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
          <h2>See the actual deliverable before you pay</h2>
        </div>
        <SampleReportCarousel slides={reportSlides} />
      </section>

      <section className="magazine-grid">
        <div className="section-intro">
          <p className="eyebrow">Use Cases</p>
          <h2>When Revue.ai helps most</h2>
          <p className="lede usecases-intro">
            Whether you are applying to one dream role or exploring a new direction, Revue gives you a structured read
            on fit — not a generic chat response.
          </p>
        </div>
        <div className="usecases-grid usecases-grid--expanded">
          {usecases.map((usecase) => (
            <article key={usecase.goal} className="usecase-card usecase-card--expanded">
              <h3>{usecase.goal}</h3>
              <p>{usecase.description}</p>
              <ul className="usecase-card__points">
                {usecase.points.map((point) => (
                  <li key={point}>{point}</li>
                ))}
              </ul>
            </article>
          ))}
        </div>
      </section>

      <section className="magazine-grid pricing-callout">
        <div className="pricing-trial-banner" aria-label="Free trial offer">
          <div>
            <p className="eyebrow">Free trial</p>
            <h2>Start with 3 free reports</h2>
            <p className="lede">
              Every new account gets the full Revue Report experience — same content as Basic — with up to 3 job postings per report.
              No credit card. No commitment.
            </p>
          </div>
          <Link href="/signup" className="button button--primary">
            Create free account
          </Link>
        </div>
      </section>

      <section className="magazine-grid" id="pricing">
        <div className="section-intro">
          <p className="eyebrow">Pricing</p>
          <h2>Pay only when you need it</h2>
          <p className="lede">No subscriptions. Buy credits, spend them when you are ready.</p>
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
                  <li key={`${plan.name}-${feature}`}>{feature}</li>
                ))}
              </ul>
              <p className="account-plan-card__note">{plan.note}</p>
            </article>
          ))}
        </div>

        <div className="pdf-download-callout" aria-label="PDF download benefit">
          <h3>Why PDF download beats browser print</h3>
          <p>
            Browser print breaks layout and cuts off sections. Basic and above include a formatted PDF — built for mentors,
            coaches, and your job search folder.
          </p>
        </div>

        <div className="pricing-table-wrap" aria-label="plan comparison">
          <table className="pricing-table">
            <thead>
              <tr>
                <th>Feature</th>
                <th>Trial</th>
                <th>Basic</th>
                <th>Mid</th>
                <th>Premium</th>
              </tr>
            </thead>
            <tbody>
              {comparisonRows.map((row) => (
                <tr key={row.feature}>
                  <td>{row.feature}</td>
                  <td>{row.trial}</td>
                  <td>{row.basic}</td>
                  <td>{row.mid}</td>
                  <td>{row.premium}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <p className="premium-unlock-note">
          <strong>Premium unlocks</strong> target role deep-dive, full rewrite workspace, and interview prep.
          Trial and Basic show blurred previews of those sections — upgrade when you are ready to apply, not before.
        </p>
      </section>

      <section className="magazine-grid">
        <div className="section-intro">
          <p className="eyebrow">Credit bundles</p>
          <h2>Save when you are searching actively</h2>
          <p className="lede">Most job seekers need 5–10 reports during a search. Bundles lower the per-report cost.</p>
        </div>
        <div className="bundle-grid">
          {bundles.map((bundle) => (
            <article key={bundle.name} className="bundle-card">
              <h3>{bundle.name}</h3>
              <p className="bundle-card__credits">{bundle.credits}</p>
              <p className="bundle-card__price">{bundle.price}</p>
              <p className="bundle-card__description">{bundle.description}</p>
            </article>
          ))}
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

      <section className="magazine-grid closing-cta">
        <div className="section-intro">
          <p className="eyebrow">Ready When You Are</p>
          <h2>Your next role deserves a clearer read.</h2>
          <p className="lede">
            Upload your resume, add your target roles, and get a report you can actually use — starting with 3 free, no card required.
          </p>
        </div>
        <div className="closing-cta__actions">
          <Link href="/signup" className="button button--primary">
            Start with 3 free reports
          </Link>
          <Link href="/login" className="button button--ghost">
            Sign in
          </Link>
        </div>
      </section>
    </div>
  );
}
