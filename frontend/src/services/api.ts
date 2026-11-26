
import axios from 'axios';

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000',
  timeout: 180_000,
  headers: { 'Content-Type': 'application/json' },
});

export function getApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail: unknown = error.response?.data?.detail;

    if (typeof detail === 'string') return detail;

    if (Array.isArray(detail)) {
      const messages = detail.flatMap((item: unknown) => {
        if (typeof item !== 'object' || item === null || !('msg' in item)) return [];

        const message = item.msg;
        if (typeof message !== 'string') return [];

        const location = 'loc' in item && Array.isArray(item.loc)
          ? item.loc.join('.')
          : '';

        return [location ? `${location}: ${message}` : message];
      });

      if (messages.length) return messages.join('; ');
    }

    if (error.code === 'ECONNABORTED') {
      return 'The request took too long. Please try again.';
    }

    if (!error.response) {
      return 'Cannot reach the CKD AI backend. Check that the API is running and try again.';
    }
  }

  return 'Something went wrong. Please try again.';
}
