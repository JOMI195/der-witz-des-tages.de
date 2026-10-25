import { describe, expect, it } from 'vitest';
import { canonicalUrl, findPageMeta, prerenderedPages } from '@/seo/pageMeta';
import { prerenderMarkup } from '@/seo/prerenderMarkup';

describe('findPageMeta', () => {
  it('matches exact paths with or without slashes', () => {
    expect(findPageMeta('/galerie').path).toBe('/galerie/');
    expect(findPageMeta('kontakt/').path).toBe('/kontakt/');
  });

  it('matches prefixed sections and marks them noindex', () => {
    const page = findPageMeta('/auth/sign-in/');

    expect(page.path).toBe('/auth/');
    expect(page.noindex).toBe(true);
  });

  it('falls back to a noindex not-found page', () => {
    const page = findPageMeta('/gibt-es-nicht/');

    expect(page.title).toBe('Seite nicht gefunden – Der Witz des Tages');
    expect(page.noindex).toBe(true);
  });
});

describe('prerendering', () => {
  it('has markup for every prerendered page', () => {
    for (const page of prerenderedPages) {
      expect(prerenderMarkup[page.path], page.path).toContain('<h1');
    }
  });

  it('builds canonical urls on the production origin', () => {
    expect(canonicalUrl('/galerie/')).toBe('https://www.der-witz-des-tages.de/galerie/');
  });
});
