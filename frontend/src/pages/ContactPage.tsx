import Link from 'next/link';
import { CONTACT_EMAIL, CONTACT_MAILTO } from '../data/siteLegal';

export function ContactPage() {
  return (
    <section className="legal-page">
      <div className="legal-page__header">
        <p className="eyebrow">Support</p>
        <h1>Contact us</h1>
        <p className="lede">
          Questions about your account, a report, billing, or privacy? Send us a note and we will get back to you as
          soon as we can.
        </p>
      </div>

      <div className="legal-page__panel contact-page__panel">
        <p className="contact-page__email-label">Email</p>
        <p className="contact-page__email">
          <a href={CONTACT_MAILTO}>{CONTACT_EMAIL}</a>
        </p>
        <p className="contact-page__hint">
          Click below to open your email app with a pre-filled subject line. You can also copy the address above.
        </p>
        <div className="contact-page__actions">
          <a href={CONTACT_MAILTO} className="button button--primary">
            Email Revue.ai
          </a>
          <Link href="/account?tab=plans" className="button button--ghost">
            View plans & billing
          </Link>
        </div>
      </div>

      <div className="legal-page__body">
        <h2>Billing & payments</h2>
        <p>
          Credit purchases are processed securely through Stripe. Stripe handles payment receipts and card details — not
          general support messages. For checkout issues, include your receipt email or the date of purchase when you
          contact us.
        </p>
        <p>
          Need to review a charge? You can also check your credit activity under{' '}
          <Link href="/account?tab=plans">Account → Plans</Link>.
        </p>
      </div>
    </section>
  );
}
