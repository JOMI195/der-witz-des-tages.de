import { describe, expect, it } from 'vitest';
import { http, HttpResponse } from 'msw';
import { setupStore } from '@/store/setupStore';
import { apiRequest } from '@/common/utils/constants/api.constants';
import { fetchJokeOfTheDay } from '@/store/entities/jokes/jokes.actions';
import { getJokeOfTheDayUrl } from '@/assets/endpoints/api/jokesEndpoints';
import { wireApi } from '@tests/helpers';
import { apiUrl, server } from '@tests/mocks';
import { jokeOfTheDay } from '@tests/fixtures';

const freshStore = () => {
  const store = setupStore();
  wireApi(store);
  return store;
};

describe('api middleware', () => {
  it('dispatches start and success and resolves with the data', async () => {
    const store = freshStore();

    const result = await store.dispatch(fetchJokeOfTheDay());

    expect(result).toEqual(jokeOfTheDay);
    expect(store.getState().entities.jokes.joke_of_the_day).toEqual(jokeOfTheDay);
    expect(store.getState().entities.jokes.api.loading).toBe(false);
  });

  it('resolves with the error message on failure instead of throwing', async () => {
    server.use(http.get(apiUrl(getJokeOfTheDayUrl()), () => new HttpResponse(null, { status: 404 })));
    const store = freshStore();

    const result = await store.dispatch(fetchJokeOfTheDay());

    expect(result).toBe('Request failed with status code 404');
    expect(store.getState().entities.jokes.joke_of_the_day.text).toBe('');
  });

  it('serves a cached response inside cacheTime without a request', async () => {
    let calls = 0;
    server.use(
      http.get(apiUrl('cached/'), () => {
        calls += 1;
        return HttpResponse.json({ n: calls });
      }),
    );
    const store = freshStore();
    const request = apiRequest({ url: 'cached/', method: 'get', cacheTime: 60_000 });

    await store.dispatch(request);
    const second = await store.dispatch(request);

    expect(calls).toBe(1);
    expect(second).toEqual({ n: 1 });
  });

  it('passes other actions through', async () => {
    const store = freshStore();

    await expect(store.dispatch({ type: 'something/else' })).resolves.toEqual({ type: 'something/else' });
  });
});
