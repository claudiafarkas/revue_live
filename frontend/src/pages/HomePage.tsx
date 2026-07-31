'use client';

import Link from 'next/link';
import { useRouter } from 'next/router';
import { useState } from 'react';
import { FeedbackCarousel } from '../components/FeedbackCarousel';
import { SocialProofMetrics } from '../components/SocialProofMetrics';
import { HomeStartModal } from '../components/HomeStartModal';
import { PricingPlansPanel } from '../components/PricingPlansPanel';
import { useAuth } from '../context/AuthContext';
import { useCredits } from '../context/CreditsContext';

const workflowSteps = [
  {
    title: 'Add job postings',
    description: 'Bring in target roles so Revue can identify what employers repeat.',
    image: '/how-it-works/job-postings.png',
    alt: 'Revue job postings step showing three posting fields and usage counter.',
  },
  {
    title: 'Upload your resume',
    description: 'Upload your resume as a PDF and set the review in motion.',
    image: '/how-it-works/resume.png',
    alt: 'Revue resume upload step with drag-and-drop PDF upload area.',
  },
  {
    title: 'Get a personalized report',
    description: 'Receive a structured report that highlights fit, gaps, and priorities.',
    image: '/how-it-works/report.png',
    alt: 'Revue report showing fit overview, fit legend, and overall assessment.',
  },
];

const faqs = [
  {
    question: 'How do credits work?',
    answer:
      'You start with 1 free trial report — no credit card required. After that, you buy credits and spend them per report: Basic costs 1 credit ($2.99), Mid costs 2 credits ($7.99), and Premium costs 3 credits ($9.99). Credits do not expire.',
  },
  {
    question: 'What counts as one report?',
    answer:
      'One complete Revue Report from your resume plus your selected job postings. Credits are consumed when you upload your resume and processing begins.',
  },
  {
    question: 'What is the difference between trial and Basic?',
    answer:
      'The report content is the same. Basic adds 30-day storage and up to 3 job postings. Mid adds PDF download and rewrite tips. Trial gives you 1 free report with up to 3 postings.',
  },
  {
    question: 'Why pay for PDF download instead of browser print?',
    answer:
      'Browser print (Cmd+P) breaks page layout, cuts off sections, and looks unprofessional. Mid and Premium include a formatted PDF built for sharing with mentors or saving in your job search folder.',
  },
  {
    question: 'Can I upgrade a report after it is generated?',
    answer:
      'Yes. If you run a Basic or Mid report, you can upgrade that same report to a higher tier for the credit difference — without re-running the full pipeline.',
  },
  {
    question: 'Why does each tier only preview the next one?',
    answer:
      'Basic previews Mid features (rewrite tip). Mid previews Premium features (target role deep-dive, interview prep, full rewrite). Each step has one clear upgrade path — no skipping ahead to Premium before Mid makes sense.',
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
    points: ['Match score and gap analysis for that role', 'Keywords you have vs. what is missing', 'Clear next steps to strengthen your application'],
  },
  {
    goal: 'Exploring a new career direction',
    points: ['Patterns across multiple postings', 'Role positioning guidance', 'Priorities for what to learn or emphasize'],
  },
  {
    goal: 'Updating your resume',
    points: ['Strengths backed by posting overlap', 'Under-emphasized skills and keywords', 'Mid adds rewrite tips; Premium adds the full workspace'],
  },
  {
    goal: 'Preparing for interviews',
    points: ['Talking points from your report strengths', 'Premium: likely questions and gap scripts', 'Confidence from understanding the role deeply'],
  },
  {
    goal: 'Comparing how you fit across roles',
    points: ['Side-by-side fit across role families', 'See which gaps are role-specific vs. recurring', 'Make a clearer call on where to focus your search'],
  },
  {
    goal: 'Getting a second opinion without the wait',
    points: ['Shareable link on every tier', 'PDF download on Mid and Premium', 'Structured format that is easy to discuss'],
  },
];

const testimonials = [
  {
    quote:
      '"What I liked most was how practical the feedback was. The report broke everything down into clear priorities, so I knew exactly what to improve first instead of spending hours trying to figure it out on my own."',
    author: 'Noor A. | Machine Learning Engineer Candidate',
  },
  {
    quote:
      '"The report gave me a clear understanding about how I fit the roles I am trying to target."',
    author: 'Claudia F. | Data Scientist Candidate',
  },
  {
    quote:
      '"The website is easy to use and very intuitive. I was able to upload my 3 job postings and resume and it generated a very clear report."',
    author: 'Alex C. | Software Engineer Candidate',
  },
];

export function HomePage() {
  const router = useRouter();
  const { user } = useAuth();
  const { credits, loading: creditsLoading } = useCredits();
  const [startModalOpen, setStartModalOpen] = useState(false);
  const showVerifiedBanner = router.query.verified === '1';

  function handleStartReportClick() {
    if (!user) {
      void router.push('/signup');
      return;
    }

    if (creditsLoading) {
      return;
    }

    if (credits?.is_admin || (credits?.free_reports_remaining ?? 0) > 0) {
      void router.push('/postings');
      return;
    }

    setStartModalOpen(true);
  }

  return (
    <div className="home-stack">
      <HomeStartModal isOpen={startModalOpen} credits={credits} onClose={() => setStartModalOpen(false)} />

      {showVerifiedBanner ? (
        <section className="home-verified-banner" aria-live="polite">
          <p className="auth-card__success">Email verified! Your account is ready — start your free report below.</p>
        </section>
      ) : null}
      <section className="hero-panel">
        <div className="hero-panel__copy">
          <h2 className="hero-panel__brand">Revue.ai</h2>
          <h1>Your Career, Thoughtfully Reviewed.</h1>
          <p className="lede">
            Revue.ai turns scattered job descriptions and one resume into an organized,
            structured editorial report you can actually use.
          </p>

          <div className="hero-panel__actions">
            <button type="button" className="button button--primary" onClick={handleStartReportClick}>
              Start with a free report
            </button>
            <a href="#pricing" className="button button--secondary">
              See pricing
            </a>
          </div>
          <p className="hero-panel__trial-note">No credit card. No commitment. Free until your trial credits run out.</p>
        </div>

        <div className="hero-panel__feature-card hero-panel__feature-card--mission">
          <p className="eyebrow">Why Revue</p>
          <h3 className="hero-panel__mission-title">Clarity over overwhelm—for your next chapter</h3>
          <ul className="hero-panel__mission-list">
            <li>One organized report instead of scattered notes and generic AI prompts</li>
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
        <div className="card-grid card-grid--three card-grid--workflow">
          {workflowSteps.map((step, index) => (
            <article key={step.title} className={`editorial-card editorial-card--workflow editorial-card--section-${index + 1}`}>
              <div className="editorial-card__copy">
                <p className="editorial-card__index">Step 0{index + 1}</p>
                <h3>{step.title}</h3>
                <p>{step.description}</p>
              </div>
              <div className="editorial-card__preview">
                <img src={step.image} alt={step.alt} loading="lazy" />
              </div>
            </article>
          ))}
        </div>
        <p className="privacy-note">
          Privacy first: your resume and job data are used only for your report generation and are never sold.
        </p>
      </section>

      <section className="magazine-grid">
        <div className="section-intro">
          <p className="eyebrow">Use Cases</p>
          <h2>When Revue.ai helps most</h2>
          <p className="lede lede--full-span usecases-intro">
            Whether you are applying to one dream role or exploring a new direction, Revue gives you a structured read
            on fit — not a generic chat response.
          </p>
        </div>
        <div className="usecases-grid usecases-grid--expanded">
          {usecases.map((usecase) => (
            <article key={usecase.goal} className="usecase-card usecase-card--expanded">
              <h3>{usecase.goal}</h3>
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
            <h2>Start with a free report</h2>
            <p className="lede">
              Every new account gets the full Revue Report experience — same content as Basic — with up to 3 job postings per report.
              No credit card. No commitment.
            </p>
          </div>
          <button type="button" className="button button--primary" onClick={handleStartReportClick}>
            Create free account
          </button>
        </div>
      </section>

      <section className="magazine-grid" id="pricing">
        <PricingPlansPanel />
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
        <div className="section-intro section-intro--social-proof">
          <p className="eyebrow">Social proof</p>
          <h2>People actually use this thing</h2>
          <p className="lede lede--full-span">
            Early users said the report felt organized and actionable — like someone finally read the posting before
            reading the resume.
          </p>
        </div>
        <div className="social-proof-grid">
          <FeedbackCarousel testimonials={testimonials} />
          <SocialProofMetrics />
        </div>
      </section>

      <section className="magazine-grid closing-cta">
        <div className="section-intro">
          <p className="eyebrow">Ready When You Are</p>
          <h2>Your next role deserves a clearer read.</h2>
          <p className="lede">
            Upload your resume, add your target roles, and get a report you can actually use — starting with one free, no card required.
          </p>
        </div>
        <div className="closing-cta__actions">
          <button type="button" className="button button--primary" onClick={handleStartReportClick}>
            Start with a free report
          </button>
          <Link href="/login" className="button button--ghost">
            Sign in
          </Link>
        </div>
      </section>
    </div>
  );
}
