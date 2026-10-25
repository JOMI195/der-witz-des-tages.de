import { describe, expect, it, vi } from 'vitest';
import { formatDate, formatDateOnly } from '@/common/utils/date/date';
import { jokeImageSources } from '@/common/utils/image/jokeImage';
import { isCookieConsentExpired } from '@/common/utils/cookies';

describe('formatDateOnly', () => {
  it('writes the day in German', () => {
    expect(formatDateOnly('2026-03-01T05:00:00Z')).toBe('1. März 2026');
  });
});

describe('formatDate', () => {
  it('includes the time and zone', () => {
    expect(formatDate('2026-03-01T05:00:00Z')).toMatch(/1\. März 2026.*05:00:00.*UTC/);
  });
});

describe('jokeImageSources', () => {
  it('prefers the jpeg variant and lists the webp variants in the srcset', () => {
    const sources = jokeImageSources({
      image: '/api/media/a.jpg',
      created_at: '',
      variants: { w400_webp: '/api/media/a_w400.webp', w800_webp: '/api/media/a_w800.webp', w800_jpg: '/api/media/a_w800.jpg' },
    });

    expect(sources).toEqual({
      src: 'http://localhost:8000/api/media/a_w800.jpg',
      srcSet: 'http://localhost:8000/api/media/a_w400.webp 400w, http://localhost:8000/api/media/a_w800.webp 800w',
    });
  });

  it('falls back to the original without variants', () => {
    expect(jokeImageSources({ image: '/api/media/a.jpg', created_at: '' })).toEqual({
      src: 'http://localhost:8000/api/media/a.jpg',
      srcSet: undefined,
    });
  });
});

describe('isCookieConsentExpired', () => {
  it('treats a missing consent as expired', () => {
    expect(isCookieConsentExpired(null)).toBe(true);
  });

  it('compares against now', () => {
    vi.spyOn(Date, 'now').mockReturnValue(1_000);

    expect(isCookieConsentExpired(999)).toBe(true);
    expect(isCookieConsentExpired(1_001)).toBe(false);
  });
});
