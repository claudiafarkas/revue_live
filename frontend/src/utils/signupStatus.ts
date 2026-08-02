import { readJsonResponse } from './api';
import { publicApiFetch } from './publicApi';

export type SignupStatus = 'not_found' | 'pending_verification' | 'verified';

export async function fetchSignupStatus(email: string): Promise<SignupStatus | null> {
  const trimmed = email.trim();
  if (!trimmed) {
    return null;
  }

  try {
    const response = await publicApiFetch(
      `/user/signup-status?email=${encodeURIComponent(trimmed)}`,
    );
    const body = (await readJsonResponse(response)) as { status?: string } | null;
    if (!response.ok || !body?.status) {
      return null;
    }

    if (
      body.status === 'not_found' ||
      body.status === 'pending_verification' ||
      body.status === 'verified'
    ) {
      return body.status;
    }

    return null;
  } catch {
    return null;
  }
}
