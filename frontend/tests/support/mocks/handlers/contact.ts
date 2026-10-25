import { http, HttpResponse } from 'msw';
import { getContactUrl } from '@/assets/endpoints/api/contactEndpoints';
import { apiUrl } from '../apiUrl';

export const contactHandlers = [
  http.post(apiUrl(getContactUrl()), () => HttpResponse.json({ message: 'Email sent successfully.' })),
];
