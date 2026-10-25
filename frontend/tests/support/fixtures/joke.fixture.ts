import type { IJoke, IJokesWithPicturesPaginated } from '@/types';

export const buildJoke = (over: Partial<IJoke> = {}): IJoke => ({
  id: 1,
  text: 'Was ist ein Keks unter einem Baum? Ein schattiges Plätzchen.',
  created_at: '2026-01-01T05:00:00Z',
  created_by: { username: 'admin' },
  joke_picture: {
    image: '/api/media/joke_pictures/abc/joke_1.jpg',
    created_at: '2026-01-01T05:00:00Z',
    variants: {
      w400_webp: '/api/media/joke_pictures/abc/joke_1_w400.webp',
      w800_webp: '/api/media/joke_pictures/abc/joke_1_w800.webp',
      w800_jpg: '/api/media/joke_pictures/abc/joke_1_w800.jpg',
    },
  },
  shareable_image: {
    image: '/api/media/shareable_images/def/shareable_1.jpg',
    created_at: '2026-01-01T05:00:00Z',
  },
  joke_of_the_day_created_at: '2026-01-01T05:00:00Z',
  ...over,
});

export const jokeOfTheDay = buildJoke();

export const galleryJokes: IJoke[] = [
  jokeOfTheDay,
  buildJoke({ id: 2, text: 'Wie heißt der Bruder von Elvis? Elzwo.', created_by: { username: 'seed_alice' } }),
  buildJoke({ id: 3, text: 'Was macht ein Clown im Büro? Faxen.', shareable_image: null }),
];

export const galleryPage = (
  results: IJoke[] = galleryJokes,
  over: Partial<Omit<IJokesWithPicturesPaginated, 'page'>> = {},
) => ({ count: results.length, next: null, previous: null, results, ...over });
