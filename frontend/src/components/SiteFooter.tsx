import Link from 'next/link';
import { CONTACT_EMAIL } from '../data/siteLegal';

export function SiteFooter() {
  const year = new Date().getFullYear();

  return (
    <footer className="site-footer">
      <div className="site-footer__inner">
        <div className="site-footer__brand-block">
          <p className="site-footer__brand">Revue.ai</p>
          <p className="site-footer__tagline">Your career, thoughtfully reviewed.</p>
        </div>

        <nav className="site-footer__nav" aria-label="Legal and support">
          <Link href="/terms">Terms of Service</Link>
          <Link href="/privacy">Privacy Policy</Link>
          <Link href="/contact">Contact</Link>
        </nav>

        <p className="site-footer__meta">
          Questions? <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>
        </p>

        <p className="site-footer__ai-note">
          Reports use AI-assisted analysis. See <Link href="/terms">Terms</Link> and{' '}
          <Link href="/privacy">Privacy Policy</Link>.
        </p>

        <p className="site-footer__copy">© {year} Revue.ai. All rights reserved.</p>
      </div>
    </footer>
  );
}
