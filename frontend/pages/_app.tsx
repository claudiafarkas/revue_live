import type { AppProps } from 'next/app';
import Head from 'next/head';
import { useEffect } from 'react';
import { Analytics } from '@vercel/analytics/next';
import { RevueProvider } from '../src/context/RevueContext';
import { AuthProvider } from '../src/context/AuthContext';
import { CreditsProvider } from '../src/context/CreditsContext';
import { SiteFrame } from '../src/components/SiteFrame';
import { workflowLog } from '../src/utils/workflowLogger';
import '../src/styles/global.css';
import '../src/styles/responsive.css';

export default function RevueApp({ Component, pageProps }: AppProps) {
  useEffect(() => {
    workflowLog.startupConfig();
  }, []);

  return (
    <>
      <Head>
        <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
      </Head>
      <AuthProvider>
        <CreditsProvider>
          <RevueProvider>
            <SiteFrame>
              <Component {...pageProps} />
            </SiteFrame>
          </RevueProvider>
        </CreditsProvider>
      </AuthProvider>
      <Analytics />
    </>
  );
}