import { describe, expect, it } from 'vitest';
import { screen, waitFor, within } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { renderRoute } from '@tests/helpers';
import { apiUrl, server } from '@tests/mocks';
import { buildJoke, galleryPage, jokeOfTheDay } from '@tests/fixtures';
import { getJokeOfTheDayUrl, getJokesUrl } from '@/assets/endpoints/api/jokesEndpoints';

const galleryUrl = apiUrl(getJokesUrl() + 'joke-of-the-days/');

describe('home', () => {
  it('shows the joke of the day with its author and picture', async () => {
    renderRoute('/');

    expect(await screen.findByRole('heading', { level: 1, name: jokeOfTheDay.text })).toBeInTheDocument();
    expect(screen.getAllByText('jomi').length).toBeGreaterThan(0);
    const picture = screen.getByAltText(`Illustration zum Witz: ${jokeOfTheDay.text}`);
    expect(picture).toHaveAttribute('src', 'http://localhost:8000' + jokeOfTheDay.joke_picture!.variants!.w800_jpg);
  });

  it('keeps an h1 while the joke is loading or missing', async () => {
    server.use(http.get(apiUrl(getJokeOfTheDayUrl()), () => new HttpResponse(null, { status: 404 })));

    renderRoute('/');

    expect(await screen.findByRole('heading', { level: 1 })).toBeInTheDocument();
  });

  it('sets the page title and canonical link', async () => {
    renderRoute('/');

    await waitFor(() => expect(document.title).toBe('Der Witz des Tages – täglich ein neuer Flachwitz'));
    expect(document.head.querySelector('link[rel="canonical"]')).toHaveAttribute(
      'href',
      'https://www.der-witz-des-tages.de/',
    );
  });

  it('links to the joke submission', async () => {
    const { user, router } = renderRoute('/');

    await user.click(await screen.findByRole('link', { name: 'Zur Einreichung 📝' }));

    expect(router.state.location.pathname).toBe('/witz-einreichen/');
    expect(await screen.findByRole('heading', { name: 'Werde ein Teil des Witz des Tages 🤙🏼' })).toBeInTheDocument();
  });
});

describe('gallery', () => {
  it('lists the jokes of the day', async () => {
    renderRoute('/galerie/');

    for (const joke of galleryPage().results) {
      expect(await screen.findByText(joke.text)).toBeInTheDocument();
    }
    expect(screen.getByRole('heading', { level: 1, name: 'Witze Galerie 🗄️' })).toBeInTheDocument();
  });

  it('filters the current page', async () => {
    const { user } = renderRoute('/galerie/');
    await screen.findByText('Wie heißt der Bruder von Elvis? Elzwo.');

    await user.type(screen.getByLabelText('Durchsuche Seite'), 'elvis');

    expect(screen.getByText('Wie heißt der Bruder von Elvis? Elzwo.')).toBeInTheDocument();
    expect(screen.queryByText('Was macht ein Clown im Büro? Faxen.')).not.toBeInTheDocument();

    await user.clear(screen.getByLabelText('Durchsuche Seite'));
    await user.type(screen.getByLabelText('Durchsuche Seite'), 'gibt es nicht');
    expect(screen.getByText('Leider stimmen keine Witze auf dieser Seite mit deiner Suche überein 😔')).toBeInTheDocument();
  });

  it('pages through the url and asks the api for that page', async () => {
    const requested: string[] = [];
    server.use(
      http.get(galleryUrl, ({ request }) => {
        const url = new URL(request.url);
        requested.push(url.searchParams.get('page')!);
        const page = Number(url.searchParams.get('page'));
        return HttpResponse.json(
          galleryPage([buildJoke({ id: 100 + page, text: `Seite ${page} Witz` })], {
            count: 25,
            next: page < 3 ? 'next' : null,
            previous: page > 1 ? 'prev' : null,
          }),
        );
      }),
    );
    const { user, router } = renderRoute('/galerie/');
    await screen.findByText('Seite 1 Witz');

    await user.click(screen.getByRole('button', { name: 'Go to page 2' }));

    expect(await screen.findByText('Seite 2 Witz')).toBeInTheDocument();
    expect(router.state.location.search).toBe('?page=2');
    expect(requested).toContain('2');
    await waitFor(() => expect(document.title).toBe('Witze Galerie – alle Witze des Tages – Seite 2'));
    expect(screen.getByRole('heading', { level: 1, name: 'Witze Galerie 🗄️ – Seite 2' })).toBeInTheDocument();
  });

  it('says so when there are no jokes', async () => {
    server.use(http.get(galleryUrl, () => HttpResponse.json(galleryPage([]))));

    renderRoute('/galerie/');

    expect(await screen.findByText('Keine Witze vorhanden 😔')).toBeInTheDocument();
  });
});

describe('static pages', () => {
  it.each([
    ['/impressum/', 'Impressum – Der Witz des Tages'],
    ['/datenschutzerklaerung/', 'Datenschutzerklärung – Der Witz des Tages'],
    ['/kontakt/', 'Kontakt – Der Witz des Tages'],
  ])('%s renders with its title', async (path, title) => {
    renderRoute(path);

    expect(await screen.findByRole('heading', { level: 1 })).toBeInTheDocument();
    await waitFor(() => expect(document.title).toBe(title));
  });

  it('unknown paths show the 404 page with a way back', async () => {
    renderRoute('/gibt-es-nicht/');

    const heading = await screen.findByRole('heading', { name: '404 – Diese Seite gibt es nicht' });
    expect(heading).toBeInTheDocument();
    await waitFor(() =>
      expect(document.head.querySelector('meta[name="robots"]')).toHaveAttribute('content', 'noindex, nofollow'),
    );
    const main = screen.getByRole('main');
    expect(within(main).getByRole('link', { name: 'Witze Galerie' })).toHaveAttribute('href', '/galerie/');
  });
});
