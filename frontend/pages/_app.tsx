import type { AppProps } from 'next/app';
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