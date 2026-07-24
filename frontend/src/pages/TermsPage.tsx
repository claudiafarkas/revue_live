import Link from 'next/link';
import { CONTACT_MAILTO } from '../data/siteLegal';

export function TermsPage() {
  return (
    <section className="legal-page">
      <div className="legal-page__header">
        <p className="eyebrow">Legal</p>
        <h1>Terms of Service</h1>
        <p className="legal-page__updated">Last updated: July 2026</p>
      </div>

      <div className="legal-page__body">
        <p>
          These Terms of Service (&ldquo;Terms&rdquo;) govern your use of Revue.ai (&ldquo;Revue,&rdquo; &ldquo;we,&rdquo;
          &ldquo;us&rdquo;). By creating an account or using the service, you agree to these Terms.
        </p>

        <h2>What Revue provides</h2>
        <p>
          Revue analyzes your resume against job postings you provide and generates structured fit reports, recommendations,
          and optional premium features depending on your plan tier. Reports are informational tools to support your job
          search — not hiring decisions, legal advice, or guarantees of employment outcomes.
        </p>

        <h2>Accounts & eligibility</h2>
        <p>
          You must provide accurate account information and keep your credentials secure. You are responsible for activity
          under your account. You must be at least 18 years old (or the age of majority where you live) to use Revue.
        </p>

        <h2>Credits, trials & payments</h2>
        <p>
          Revue offers a limited free trial and pay-as-you-go credits for paid report tiers. Prices and credit costs are
          shown before you start a workflow. Payments are processed by Stripe. Except where required by law, purchased
          credits are non-refundable once consumed. Unused credits do not expire unless stated otherwise at purchase.
        </p>

        <h2>Your content</h2>
        <p>
          You retain ownership of resumes and job postings you upload. You grant Revue a limited license to process that
          content solely to provide the service — including generating reports, storing them according to your tier, and
          improving reliability of the pipeline. Do not upload content you do not have the right to share.
        </p>

        <h2>Acceptable use</h2>
        <p>You agree not to misuse Revue, including attempting to:</p>
        <ul>
          <li>Access other users&apos; data or bypass tier limits</li>
          <li>Reverse engineer, scrape, or overload the service</li>
          <li>Upload malware or unlawful content</li>
          <li>Use automated means to consume trial or credit allowances unfairly</li>
        </ul>

        <h2>Disclaimers</h2>
        <p>
          Revue is provided &ldquo;as is.&rdquo; We do not warrant that reports are error-free or that scores reflect how
          any employer will evaluate your application. AI-assisted sections may occasionally be incomplete or imprecise;
          use your judgment before changing your resume or applications.
        </p>

        <h2>Limitation of liability</h2>
        <p>
          To the fullest extent permitted by law, Revue and its operators are not liable for indirect, incidental, or
          consequential damages arising from your use of the service. Our total liability for any claim related to the
          service is limited to the amount you paid Revue in the twelve months before the claim.
        </p>

        <h2>Changes & termination</h2>
        <p>
          We may update these Terms or modify features with reasonable notice where practicable. You may stop using Revue
          at any time. We may suspend or terminate access for violations of these Terms or to protect the service.
        </p>

        <h2>Contact</h2>
        <p>
          Questions about these Terms? <a href={CONTACT_MAILTO}>Email us</a> or visit our{' '}
          <Link href="/contact">contact page</Link>.
        </p>
      </div>
    </section>
  );
}
