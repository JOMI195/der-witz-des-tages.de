import { http, HttpResponse } from 'msw';
import * as authEndpoints from '@/assets/endpoints/api/authEndpoints';
import { credentials, seedUser } from '../../fixtures';
import { apiUrl } from '../apiUrl';

const noContent = () => new HttpResponse(null, { status: 204 });

export const authHandlers = [
  http.post(apiUrl(authEndpoints.getTokenCreateUrl()), () => HttpResponse.json(credentials)),
  http.post(apiUrl(authEndpoints.getTokenRefreshUrl()), () =>
    HttpResponse.json({ access: 'refreshed-access-token' }),
  ),
  http.post(apiUrl(authEndpoints.getUserListUrl()), () =>
    HttpResponse.json({ id: 8, email: 'neu@der-witz-des-tages.local', username: 'neu' }, { status: 201 }),
  ),
  http.get(apiUrl(authEndpoints.getMyUserDataUrl()), () => HttpResponse.json(seedUser)),
  http.patch(apiUrl(authEndpoints.getMyUserDataUrl()), async ({ request }) =>
    HttpResponse.json({ ...seedUser, ...((await request.json()) as object) }),
  ),
  http.delete(apiUrl(authEndpoints.getMyUserDataUrl()), noContent),
  http.post(apiUrl(authEndpoints.getUserActivationUrl()), noContent),
  http.post(apiUrl(authEndpoints.getUserActivationResendUrl()), noContent),
  http.post(apiUrl(authEndpoints.getSetPasswordUrl()), noContent),
  http.post(apiUrl(authEndpoints.getResetPasswordUrl()), noContent),
  http.post(apiUrl(authEndpoints.getResetPasswordConfirmUrl()), noContent),
];
