import Link from 'next/link';
import { CONTACT_MAILTO } from '../data/siteLegal';

export function PrivacyPage() {
  return (
    <section className="legal-page">
      <div className="legal-page__header">
        <p className="eyebrow">Legal</p>
        <h1>Privacy Policy</h1>
        <p className="legal-page__updated">Last updated: July 2026</p>
        <p className="legal-page__see-also">
          See also: <Link href="/terms">Terms of Service</Link>
        </p>
      </div>

      <div className="legal-page__body">
        <h2>Overview</h2>
        <p>
          This Privacy Policy explains how Revue.ai (&ldquo;Revue,&rdquo; &ldquo;we,&rdquo; &ldquo;us,&rdquo; or
          &ldquo;our&rdquo;) collects, uses, and protects information when you use our website and report workflow. By
          using Revue, you agree to the collection and use of information in accordance with this policy and our{' '}
          <Link href="/terms">Terms of Service</Link>.
        </p>
        <p>
          Revue is a career-tools service that uses automated analysis and artificial intelligence to generate resume fit
          reports. Because AI processing is central to the product, please read the &ldquo;AI processing&rdquo; section
          carefully.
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
            <strong>Usage &amp; diagnostics:</strong> basic logs needed to operate, secure, and debug the service (for example,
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
          <strong>Revue uses artificial intelligence and automated analysis as a core part of the service.</strong> When
          you run a report, we may send portions of your resume text, extracted resume content, and job posting text to
          third-party AI providers (currently Google Gemini) to generate analysis, narratives, recommendations, and other
          report features.
        </p>
        <p>Important details about AI processing:</p>
        <ul>
          <li>
            Content is sent to AI providers only as needed to produce your requested report features — not for unrelated
            advertising or profiling.
          </li>
          <li>
            AI output may contain errors or omissions. It is generated automatically and should be reviewed by you before
            use. See our <Link href="/terms">Terms of Service</Link> for disclaimers.
          </li>
          <li>
            We select AI providers that offer appropriate data-handling terms for API use. Their processing is governed by
            their own policies in addition to this one.
          </li>
          <li>
            We do not use your resume or job posting content to train public-facing AI models for unrelated purposes.
          </li>
        </ul>

        <h2>Service providers</h2>
        <p>We share data only with service providers that help us run Revue, under appropriate safeguards:</p>
        <ul>
          <li><strong>Vercel</strong> — website hosting</li>
          <li><strong>Supabase</strong> — authentication and database storage</li>
          <li><strong>Stripe</strong> — payment processing</li>
          <li><strong>Render</strong> — API and report pipeline hosting</li>
          <li><strong>Google (Gemini)</strong> — AI-assisted report generation</li>
        </ul>
        <p>
          We may also disclose information when required by law or to protect the rights, safety, and security of Revue and
          our users.
        </p>

        <h2>Retention</h2>
        <p>
          Retention depends on your report tier: trial reports are session-oriented; Basic and Mid reports are stored for
          a limited period (shown in your account); Premium reports are stored permanently unless you delete your account
          or we are required to remove data. You can review past workflows in your account history where your tier allows.
        </p>

        <h2>Sharing &amp; share links</h2>
        <p>
          Share links you create expose report overview content to anyone with the link — only share when you intend to.
          We do not make your reports publicly searchable.
        </p>

        <h2>Security</h2>
        <p>
          We use industry-standard practices including encrypted transport (HTTPS), authenticated API access, and access
          controls on stored data. No method of transmission or storage is 100% secure; please use a strong unique password.
        </p>
        <p>
          You understand that your content (not including credit card information) may be transferred over various networks
          and may involve changes to conform to technical requirements of connecting networks or devices. Credit card
          information is always encrypted during transfer over networks when processed by Stripe.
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
          date. Your continued use of Revue after changes are posted constitutes acceptance of the updated policy, unless
          applicable law requires otherwise.
        </p>

        <h2>Contact</h2>
        <p>
          Privacy questions? <a href={CONTACT_MAILTO}>Email us</a> or visit our <Link href="/contact">contact page</Link>.
        </p>
      </div>
    </section>
  );
}
