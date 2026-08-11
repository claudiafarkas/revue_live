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

        <div className="site-footer__badges" aria-label="Featured on">
          <a
            className="site-footer__badge"
            href="https://launchpadly.co/startup/revueai?ref=badge"
            target="_blank"
            rel="noopener noreferrer"
          >
            <img
              src="https://launchpadly.co/embed/badges/startup/revueai.svg?variant=listed-on"
              alt="Listed on Launchpadly Startup Directory"
              width={200}
              height={40}
              loading="lazy"
            />
          </a>

          <a
            className="site-footer__badge"
            href="https://smollaunch.com"
            target="_blank"
            rel="noopener noreferrer"
          >
            <img
              src="https://smollaunch.com/badges/featured.svg"
              alt="Revue.ai — Featured on Smol Launch"
              width={250}
              height={60}
              loading="lazy"
            />
          </a>

          <a
            className="site-footer__badge"
            href="https://listmysaas.xyz/"
            target="_blank"
            rel="dofollow noopener noreferrer"
          >
            <img
              src="https://listmysaas.xyz/listmysaasbadgenormal.svg"
              alt="Featured on ListMySaaS"
              width={125}
              height={44}
              loading="lazy"
              decoding="async"
            />
          </a>

          <a
            className="site-footer__badge site-footer__badge--dark"
            href="https://tools.launchllama.co?utm_source=badge&utm_medium=referral"
            target="_blank"
            rel="noopener noreferrer"
          >
            <img
              src="https://tools.launchllama.co/featured-badge-white.png?v=2"
              alt="As seen on Launch Llama Newsletter"
              width={200}
              height={50}
              loading="lazy"
            />
          </a>
        </div>

        <p className="site-footer__copy">© {year} Revue.ai. All rights reserved.</p>
      </div>
    </footer>
  );
}
