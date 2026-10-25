import { describe, expect, it } from 'vitest';
import { http as mswHttp, HttpResponse } from 'msw';
import { setupStore } from '@/store/setupStore';
import { loadMyUserProfile } from '@/store/entities/authentication/authentication.actions';
import { getMyUserDataUrl, getTokenRefreshUrl } from '@/assets/endpoints/api/authEndpoints';
import { signedInState, wireApi } from '@tests/helpers';
import { apiUrl, server } from '@tests/mocks';
import { seedUser } from '@tests/fixtures';

describe('http interceptors', () => {
  it('sends the access token as a bearer header', async () => {
    let authorization: string | null = null;
    server.use(
      mswHttp.get(apiUrl(getMyUserDataUrl()), ({ request }) => {
        authorization = request.headers.get('Authorization');
        return HttpResponse.json(seedUser);
      }),
    );
    const store = setupStore(signedInState());
    wireApi(store);

    await store.dispatch(loadMyUserProfile());

    expect(authorization).toBe('Bearer access-token');
  });

  it('refreshes the token once on a 401 and retries the request', async () => {
    let attempts = 0;
    server.use(
      mswHttp.get(apiUrl(getMyUserDataUrl()), ({ request }) => {
        attempts += 1;
        return request.headers.get('Authorization') === 'Bearer refreshed-access-token'
          ? HttpResponse.json(seedUser)
          : new HttpResponse(null, { status: 401 });
      }),
    );
    let refreshedWith: unknown = null;
    server.use(
      mswHttp.post(apiUrl(getTokenRefreshUrl()), async ({ request }) => {
        refreshedWith = await request.json();
        return HttpResponse.json({ access: 'refreshed-access-token', refresh: 'refresh-token' });
      }),
    );
    const store = setupStore(signedInState());
    wireApi(store);

    const result = await store.dispatch(loadMyUserProfile());

    expect(refreshedWith).toEqual({ refresh: 'refresh-token' });
    expect(attempts).toBe(2);
    expect(result).toEqual(seedUser);
  });
});
