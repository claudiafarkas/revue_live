import { getApiBaseUrl, readJsonResponse } from './api';

export { readJsonResponse };

export async function publicApiFetch(path: string, init: RequestInit = {}) {
  return fetch(`${getApiBaseUrl()}${path}`, init);
}
