import { http, HttpResponse } from 'msw';
import * as jokesEndpoints from '@/assets/endpoints/api/jokesEndpoints';
import { galleryPage, jokeOfTheDay } from '../../fixtures';
import { apiUrl } from '../apiUrl';

export const jokeHandlers = [
  http.get(apiUrl(jokesEndpoints.getJokeOfTheDayUrl()), () => HttpResponse.json(jokeOfTheDay)),
  http.get(apiUrl(jokesEndpoints.getJokesUrl() + 'joke-of-the-days/'), () =>
    HttpResponse.json(galleryPage()),
  ),
  http.post(apiUrl(jokesEndpoints.getSubmitJokeUrl()), async ({ request }) => {
    const { text } = (await request.json()) as { text: string };
    return HttpResponse.json(
      { id: 99, text, created_at: '2026-01-01T00:00:00Z', created_by: { username: 'seed_alice' }, is_approved: false },
      { status: 201 },
    );
  }),
];
