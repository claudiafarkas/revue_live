import Link from 'next/link';
import { CONTACT_MAILTO } from '../data/siteLegal';

export function TermsPage() {
  return (
    <section className="legal-page">
      <div className="legal-page__header">
        <p className="eyebrow">Legal</p>
        <h1>Terms of Service</h1>
        <p className="legal-page__updated">Last updated: July 2026</p>
        <p className="legal-page__see-also">
          See also: <Link href="/privacy">Privacy Policy</Link>
        </p>
      </div>

      <div className="legal-page__body">
        <h2>Overview</h2>
        <p>
          This website is operated by Revue.ai (&ldquo;Revue,&rdquo; &ldquo;we,&rdquo; &ldquo;us,&rdquo; or
          &ldquo;our&rdquo;). Throughout the site, the terms &ldquo;we,&rdquo; &ldquo;us,&rdquo; and &ldquo;our&rdquo;
          refer to Revue. Revue offers this website, including all information, tools, and services available from this
          site to you, the user, conditioned upon your acceptance of all terms, conditions, policies, and notices stated
          here.
        </p>
        <p>
          By visiting our site and/or purchasing credits or using our services, you engage in our &ldquo;Service&rdquo;
          and agree to be bound by the following terms and conditions (&ldquo;Terms of Service,&rdquo; &ldquo;Terms&rdquo;),
          including those additional terms, conditions, and policies referenced herein and/or available by hyperlink.
          These Terms of Service apply to all users of the site, including without limitation users who are browsers,
          customers, and/or contributors of content.
        </p>
        <p>
          Please read these Terms of Service carefully before accessing or using our website. By accessing or using any
          part of the site, you agree to be bound by these Terms of Service. If you do not agree to all the terms and
          conditions of this agreement, then you may not access the website or use any services. If these Terms of
          Service are considered an offer, acceptance is expressly limited to these Terms of Service.
        </p>
        <p>
          Any new features or tools which are added to the current service shall also be subject to the Terms of Service.
          You can review the most current version of the Terms of Service at any time on this page. We reserve the right
          to update, change, or replace any part of these Terms of Service by posting updates and/or changes to our
          website. It is your responsibility to check this page periodically for changes. Your continued use of or access
          to the website following the posting of any changes constitutes acceptance of those changes.
        </p>
        <p>
          Our website is hosted on Vercel. Payments are processed by Stripe. Authentication and data storage use
          Supabase. Report generation may use third-party AI services, as described below and in our{' '}
          <Link href="/privacy">Privacy Policy</Link>.
        </p>

        <h2>What Revue provides</h2>
        <p>
          Revue analyzes your resume against job postings you provide and generates structured fit reports, recommendations,
          and optional premium features depending on your plan tier. Reports are informational tools to support your job
          search — not hiring decisions, legal advice, or guarantees of employment outcomes.
        </p>

        <h2>General conditions</h2>
        <p>We reserve the right to refuse service to anyone for any reason at any time.</p>
        <p>
          You understand that your content (not including credit card information) may be transferred unencrypted and
          involve (a) transmissions over various networks; and (b) changes to conform and adapt to technical requirements
          of connecting networks or devices. Credit card information is always encrypted during transfer over networks.
        </p>
        <p>
          You agree not to reproduce, duplicate, copy, sell, resell, or exploit any portion of the Service, use of the
          Service, or access to the Service or any contact on the website through which the service is provided, without
          express written permission by us.
        </p>
        <p>
          The headings used in this agreement are included for convenience only and will not limit or otherwise affect
          these Terms.
        </p>

        <h2>Accuracy, completeness and timeliness of information</h2>
        <p>
          We are not responsible if information made available on this site is not accurate, complete, or current. The
          material on this site is provided for general information only and should not be relied upon or used as the sole
          basis for making decisions without consulting primary, more accurate, more complete, or more timely sources of
          information. Any reliance on the material on this site is at your own risk.
        </p>
        <p>
          This site may contain certain historical information. Historical information, necessarily, is not current and
          is provided for your reference only. We reserve the right to modify the contents of this site at any time, but
          we have no obligation to update any information on our site. You agree that it is your responsibility to monitor
          changes to our site.
        </p>

        <h2>Modifications to the service and prices</h2>
        <p>Prices for our products and credit bundles are subject to change without notice.</p>
        <p>
          We reserve the right at any time to modify or discontinue the Service (or any part or content thereof) without
          notice at any time.
        </p>
        <p>
          We shall not be liable to you or to any third party for any modification, price change, suspension, or
          discontinuance of the Service.
        </p>

        <h2>Accounts &amp; eligibility</h2>
        <p>
          You must provide accurate account information and keep your credentials secure. You are responsible for activity
          under your account. You must be at least 18 years old (or the age of majority where you live) to use Revue.
        </p>

        <h2>Credits, trials &amp; payments</h2>
        <p>
          Revue offers a limited free trial and pay-as-you-go credits for paid report tiers. Prices and credit costs are
          shown before you start a workflow. Payments are processed by Stripe. Except where required by law, purchased
          credits are non-refundable once consumed. Unused credits do not expire unless stated otherwise at purchase.
        </p>

        <h2>Billing and account information</h2>
        <p>
          We reserve the right to refuse any order you place with us. We may, in our sole discretion, limit or cancel
          quantities purchased per person, per household, or per order. These restrictions may include orders placed by or
          under the same customer account, the same credit card, and/or orders that use the same billing and/or shipping
          address. In the event that we make a change to or cancel an order, we may attempt to notify you by contacting
          the e-mail and/or billing address/phone number provided at the time the order was made. We reserve the right to
          limit or prohibit orders that, in our sole judgment, appear to be placed by dealers, resellers, or distributors.
        </p>
        <p>
          You agree to provide current, complete, and accurate purchase and account information for all purchases made at
          our store. You agree to promptly update your account and other information, including email address and payment
          details, so that we can complete your transactions and contact you as needed.
        </p>

        <h2>Your content</h2>
        <p>
          You retain ownership of resumes and job postings you upload. You grant Revue a limited license to process that
          content solely to provide the service — including generating reports, storing them according to your tier, and
          improving reliability of the pipeline. Do not upload content you do not have the right to share.
        </p>

        <h2>Third-party links</h2>
        <p>
          Certain content, products, and services available via our Service may include materials from third parties.
          Third-party links on this site may direct you to third-party websites that are not affiliated with us. We are
          not responsible for examining or evaluating the content or accuracy and we do not warrant and will not have any
          liability or responsibility for any third-party materials or websites, or for any other materials, products, or
          services of third parties.
        </p>
        <p>
          We are not liable for any harm or damages related to the purchase or use of goods, services, resources, content,
          or any other transactions made in connection with any third-party websites. Please review carefully the
          third party&apos;s policies and practices and make sure you understand them before you engage in any transaction.
          Complaints, claims, concerns, or questions regarding third-party products should be directed to the third party.
        </p>

        <h2>Prohibited uses</h2>
        <p>In addition to other prohibitions as set forth in the Terms of Service, you are prohibited from using the site or its content:</p>
        <ul>
          <li>(a) for any unlawful purpose;</li>
          <li>(b) to solicit others to perform or participate in any unlawful acts;</li>
          <li>(c) to violate any international, federal, provincial or state regulations, rules, laws, or local ordinances;</li>
          <li>(d) to infringe upon or violate our intellectual property rights or the intellectual property rights of others;</li>
          <li>
            (e) to harass, abuse, insult, harm, defame, slander, disparage, intimidate, or discriminate based on gender,
            sexual orientation, religion, ethnicity, race, age, national origin, or disability;
          </li>
          <li>(f) to submit false or misleading information;</li>
          <li>
            (g) to upload or transmit viruses or any other type of malicious code that will or may be used in any way that
            will affect the functionality or operation of the Service or of any related website, other websites, or the
            Internet;
          </li>
          <li>(h) to collect or track the personal information of others;</li>
          <li>(i) to spam, phish, pharm, pretext, spider, crawl, or scrape;</li>
          <li>(j) for any obscene or immoral purpose; or</li>
          <li>
            (k) to interfere with or circumvent the security features of the Service or any related website, other
            websites, or the Internet.
          </li>
        </ul>
        <p>You also agree not to misuse Revue specifically, including attempting to:</p>
        <ul>
          <li>Access other users&apos; data or bypass tier limits</li>
          <li>Reverse engineer, scrape, or overload the service</li>
          <li>Upload malware or unlawful content</li>
          <li>Use automated means to consume trial or credit allowances unfairly</li>
        </ul>
        <p>
          We reserve the right to terminate your use of the Service or any related website for violating any of the
          prohibited uses.
        </p>

        <h2>Artificial intelligence &amp; automated processing</h2>
        <p>
          <strong>This website and service use artificial intelligence (AI) and automated analysis.</strong> Revue
          processes resumes and job postings using software that may include third-party language models (such as Google
          Gemini) to generate fit scores, narratives, recommendations, rewrite suggestions, and other report content.
        </p>
        <p>
          AI-generated and automated output may be incomplete, inaccurate, biased, or outdated. It is provided for
          informational and self-help purposes only. It is not professional career coaching, legal advice, hiring advice,
          or a guarantee of interview or employment outcomes. You are solely responsible for reviewing all AI-assisted
          content before relying on it or using it in job applications, resumes, cover letters, or interviews.
        </p>
        <p>
          We do not warrant that AI-assisted sections are error-free or that scores reflect how any employer will
          evaluate your application. By using Revue, you acknowledge these limitations and agree to use your own judgment.
        </p>

        <h2>Disclaimers</h2>
        <p>
          Revue is provided &ldquo;as is.&rdquo; We do not warrant that reports are error-free or that scores reflect how
          any employer will evaluate your application. To the fullest extent permitted by law, we disclaim all warranties,
          express or implied, including merchantability and fitness for a particular purpose.
        </p>

        <h2>Limitation of liability</h2>
        <p>
          To the fullest extent permitted by law, Revue and its operators are not liable for indirect, incidental, or
          consequential damages arising from your use of the service. Our total liability for any claim related to the
          service is limited to the amount you paid Revue in the twelve months before the claim.
        </p>

        <h2>Severability</h2>
        <p>
          In the event that any provision of these Terms of Service is determined to be unlawful, void, or unenforceable,
          such provision shall nonetheless be enforceable to the fullest extent permitted by applicable law, and the
          unenforceable portion shall be deemed to be severed from these Terms of Service. Such determination shall not
          affect the validity and enforceability of any other remaining provisions.
        </p>

        <h2>Changes &amp; termination</h2>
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
