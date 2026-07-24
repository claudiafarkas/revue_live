import Link from 'next/link';
import { CONTACT_MAILTO } from '../data/siteLegal';

export function PrivacyPage() {
  return (
    <section className="legal-page">
      <div className="legal-page__header">
        <p className="eyebrow">Legal</p>
        <h1>Privacy Policy</h1>
        <p className="legal-page__updated">Last updated: July 2026</p>
      </div>

      <div className="legal-page__body">
        <p>
          This Privacy Policy explains how Revue.ai (&ldquo;Revue,&rdquo; &ldquo;we,&rdquo; &ldquo;us&rdquo;) collects,
          uses, and protects information when you use our website and report workflow.
        </p>

        <h2>Information we collect</h2>
        <ul>
          <li>
            <strong>Account data:</strong> email address and authentication identifiers from our auth provider (Supabase).
          </li>
          <li>
            <strong>Workflow content:</strong> resumes (PDF), job posting text, generated reports, and related metadata
            such as tier, timestamps, and fit scores.
          </li>
          <li>
            <strong>Payment data:</strong> purchases are handled by Stripe. We receive transaction references and credit
            balances — not full card numbers.
          </li>
          <li>
            <strong>Usage & diagnostics:</strong> basic logs needed to operate, secure, and debug the service (for example,
            API errors and pipeline status).
          </li>
        </ul>

        <h2>How we use information</h2>
        <p>We use your information to:</p>
        <ul>
          <li>Generate and store your Revue reports</li>
          <li>Manage credits, trials, upgrades, and share links you create</li>
          <li>Authenticate you and prevent abuse</li>
          <li>Improve reliability and support you when you contact us</li>
        </ul>
        <p>
          <strong>We do not sell your resume or job posting data to third parties.</strong> Your uploads are used to
          provide your reports and operate the product.
        </p>

        <h2>AI processing</h2>
        <p>
          Depending on tier and configuration, report generation may use automated analysis and, for some features,
          third-party language models. Content is sent only as needed to produce your report features — not for unrelated
          advertising profiles.
        </p>

        <h2>Retention</h2>
        <p>
          Retention depends on your report tier: trial reports are session-oriented; Basic and Mid reports are stored for
          a limited period (shown in your account); Premium reports are stored permanently unless you delete your account
          or we are required to remove data. You can review past workflows in your account history where your tier allows.
        </p>

        <h2>Sharing</h2>
        <p>We share data only with service providers that help us run Revue (hosting, auth, payments, email) under
          appropriate safeguards, or when required by law. Share links you create expose report overview content to anyone
          with the link — only share when you intend to.
        </p>

        <h2>Security</h2>
        <p>
          We use industry-standard practices including encrypted transport (HTTPS), authenticated API access, and access
          controls on stored data. No method of transmission or storage is 100% secure; please use a strong unique password.
        </p>

        <h2>Your choices</h2>
        <ul>
          <li>Access and review your workflow history in your account</li>
          <li>Contact us to request correction or deletion where applicable</li>
          <li>Stop using the service and sign out at any time</li>
        </ul>

        <h2>Children</h2>
        <p>Revue is not directed to children under 18, and we do not knowingly collect their personal information.</p>

        <h2>Changes</h2>
        <p>
          We may update this policy as the product evolves. Material changes will be reflected on this page with an updated
          date.
        </p>

        <h2>Contact</h2>
        <p>
          Privacy questions? <a href={CONTACT_MAILTO}>Email us</a> or visit our <Link href="/contact">contact page</Link>.
        </p>
      </div>
    </section>
  );
}
