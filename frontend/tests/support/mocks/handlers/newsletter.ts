import { http, HttpResponse } from 'msw';
import * as newsletterEndpoints from '@/assets/endpoints/api/jokeNewsletterEndpoints';
import { apiUrl } from '../apiUrl';

export const newsletterHandlers = [
  http.post(apiUrl(newsletterEndpoints.getJokeNewsletterRecieverUrl()), () =>
    HttpResponse.json({ reciever: 'success' }, { status: 201 }),
  ),
  http.post(apiUrl(newsletterEndpoints.getJokeNewsletterActivationUrl()), () =>
    HttpResponse.json({ message: 'Your subscription has been activated successfully.' }),
  ),
  http.post(apiUrl(newsletterEndpoints.getJokeNewsletterUnsubscribeUrl()), () =>
    HttpResponse.json({ message: 'You have been unsubscribed successfully.' }),
  ),
];
