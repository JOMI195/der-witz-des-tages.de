import { expect } from '@playwright/test';

const MAILHOG_API = process.env.E2E_MAILHOG_URL ?? 'http://localhost:8225/api';

interface MailhogMessage {
  Content: { Headers: Record<string, string[]>; Body: string };
  MIME: { Parts: { Headers: Record<string, string[]>; Body: string }[] } | null;
}

const decode = (body: string) =>
  body
    .replace(/=\r?\n/g, '')
    .replace(/=([0-9A-F]{2})/g, (_match, hex: string) => String.fromCharCode(parseInt(hex, 16)));

const bodyOf = (message: MailhogMessage) => {
  const parts = message.MIME?.Parts ?? [];
  const html = parts.find((part) => (part.Headers['Content-Type'] ?? []).some((type) => type.includes('text/html')));
  return decode(html?.Body ?? message.Content.Body);
};

/** The newest mail to `recipient`, polled until it arrives. */
export const latestMailTo = async (recipient: string) => {
  let body = '';
  await expect
    .poll(
      async () => {
        const response = await fetch(`${MAILHOG_API}/v2/search?kind=to&query=${encodeURIComponent(recipient)}`);
        const { items } = (await response.json()) as { items: MailhogMessage[] };
        body = items.length ? bodyOf(items[0]) : '';
        return body;
      },
      { timeout: 20_000 },
    )
    .not.toBe('');
  return body;
};

/** The first link in the mail that starts with `prefix`, as a path on the SPA. */
export const linkIn = (body: string, prefix: string) => {
  const match = body.match(new RegExp(`https?://[^"\\s]*?(/${prefix}[^"\\s<]*)`));
  if (!match) throw new Error(`No link to /${prefix} in mail`);
  return match[1];
};
