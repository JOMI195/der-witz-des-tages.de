import { describe, expect, it } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { renderRoute } from '@tests/helpers';
import { apiUrl, server } from '@tests/mocks';
import * as newsletterEndpoints from '@/assets/endpoints/api/jokeNewsletterEndpoints';

const subscribeUrl = apiUrl(newsletterEndpoints.getJokeNewsletterRecieverUrl());

describe('newsletter', () => {
  it('subscribes from the home page', async () => {
    let body: unknown = null;
    server.use(
      http.post(subscribeUrl, async ({ request }) => {
        body = await request.json();
        return HttpResponse.json({ reciever: 'success' }, { status: 201 });
      }),
    );
    const { user } = renderRoute('/');

    await user.type(await screen.findByLabelText('Email'), 'fan@der-witz-des-tages.local');
    await user.click(screen.getByRole('button', { name: 'Jetzt Anmelden' }));

    expect(
      await screen.findByText(
        'Anmeldung zum Newsletter erfolgreich. Übeprüfe deine Mails um den täglichen Erhalt des Newsletters zu bestätigen.',
      ),
    ).toBeInTheDocument();
    expect(body).toEqual({ email: 'fan@der-witz-des-tages.local' });
  });

  it('shows a hint when the subscription fails', async () => {
    server.use(http.post(subscribeUrl, () => HttpResponse.json({ email: ['invalid'] }, { status: 400 })));
    const { user } = renderRoute('/');

    await user.type(await screen.findByLabelText('Email'), 'fan@der-witz-des-tages.local');
    await user.click(screen.getByRole('button', { name: 'Jetzt Anmelden' }));

    expect(await screen.findByText(/Bitte überprüfe deine E-Mail-Adresse auf Tippfehler/)).toBeInTheDocument();
  });

  it('validates the address before sending', async () => {
    const { user } = renderRoute('/');

    await user.type(await screen.findByLabelText('Email'), 'kein-email');
    await user.click(screen.getByRole('button', { name: 'Jetzt Anmelden' }));

    expect(await screen.findByText('Email muss gültig sein')).toBeInTheDocument();
  });

  it('activation link activates and lands on home', async () => {
    let token: unknown = null;
    server.use(
      http.post(apiUrl(newsletterEndpoints.getJokeNewsletterActivationUrl()), async ({ request }) => {
        token = await request.json();
        return HttpResponse.json({ message: 'ok' });
      }),
    );

    const { router } = renderRoute('/joke-newsletter/newsletter-recievers/activate/abc-token');

    expect(await screen.findByText('Aktivierung des Newsletter Abonnements erfolgreich')).toBeInTheDocument();
    expect(token).toEqual({ activation_token: 'abc-token' });
    await waitFor(() => expect(router.state.location.pathname).toBe('/'));
  });

  it('unsubscribe link unsubscribes', async () => {
    let token: unknown = null;
    server.use(
      http.post(apiUrl(newsletterEndpoints.getJokeNewsletterUnsubscribeUrl()), async ({ request }) => {
        token = await request.json();
        return HttpResponse.json({ message: 'ok' });
      }),
    );

    renderRoute('/joke-newsletter/newsletter-recievers/unsubscribe/xyz-token');

    expect(await screen.findByText('Abmeldung vom Newsletter erfolgreich')).toBeInTheDocument();
    expect(token).toEqual({ unsubscribe_token: 'xyz-token' });
  });

  it('a failed activation is reported', async () => {
    server.use(
      http.post(apiUrl(newsletterEndpoints.getJokeNewsletterActivationUrl()), () =>
        HttpResponse.json({ error: 'nope' }, { status: 400 }),
      ),
    );

    renderRoute('/joke-newsletter/newsletter-recievers/activate/abc-token');

    expect(await screen.findByText('Aktivierung des Newsletter Abonnements fehlgeschlagen')).toBeInTheDocument();
  });
});
