import { describe, expect, it } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { renderRoute, signedInState } from '@tests/helpers';
import { apiUrl, server } from '@tests/mocks';
import { getSubmitJokeUrl } from '@/assets/endpoints/api/jokesEndpoints';
import { getContactUrl } from '@/assets/endpoints/api/contactEndpoints';

describe('submit a joke', () => {
  it('asks signed out visitors to sign in first', async () => {
    const { user, router } = renderRoute('/witz-einreichen/');

    expect(await screen.findByText('Anmeldung erforderlich 🔑')).toBeInTheDocument();
    await user.click(screen.getByRole('link', { name: 'Jetzt Anmelden' }));

    expect(router.state.location.pathname).toBe('/auth/sign-in/');
  });

  it('sends the joke when signed in', async () => {
    let sent: unknown = null;
    server.use(
      http.post(apiUrl(getSubmitJokeUrl()), async ({ request }) => {
        sent = await request.json();
        return HttpResponse.json({ id: 1 }, { status: 201 });
      }),
    );
    const { user } = renderRoute('/witz-einreichen/', { preloadedState: signedInState() });

    await user.type(await screen.findByLabelText('Hier rein mit dem Witz ✏️'), 'Mein neuer Witz');
    await user.click(screen.getByRole('button', { name: 'Jetzt Einreichen' }));

    expect(await screen.findByText('Einreichung von Witz erfolgreich')).toBeInTheDocument();
    expect(sent).toEqual({ text: 'Mein neuer Witz' });
    expect(screen.queryByText('Anmeldung erforderlich 🔑')).not.toBeInTheDocument();
  });

  it('requires a text', async () => {
    const { user } = renderRoute('/witz-einreichen/', { preloadedState: signedInState() });

    await user.click(await screen.findByRole('button', { name: 'Jetzt Einreichen' }));

    expect(await screen.findByText('Dieses Feld wird benötigt')).toBeInTheDocument();
  });

  it('reports a failed submission', async () => {
    server.use(http.post(apiUrl(getSubmitJokeUrl()), () => new HttpResponse(null, { status: 500 })));
    const { user } = renderRoute('/witz-einreichen/', { preloadedState: signedInState() });

    await user.type(await screen.findByLabelText('Hier rein mit dem Witz ✏️'), 'Mein neuer Witz');
    await user.click(screen.getByRole('button', { name: 'Jetzt Einreichen' }));

    expect(await screen.findByText('Einreichung von Witz fehlgeschlagen')).toBeInTheDocument();
  });
});

describe('contact', () => {
  it('sends the message', async () => {
    let sent: unknown = null;
    server.use(
      http.post(apiUrl(getContactUrl()), async ({ request }) => {
        sent = await request.json();
        return HttpResponse.json({ message: 'ok' });
      }),
    );
    const { user } = renderRoute('/kontakt/');

    await user.type(await screen.findByLabelText('Dein Name'), 'Max');
    await user.type(screen.getByLabelText('Email'), 'max@der-witz-des-tages.local');
    await user.type(screen.getByLabelText('Betreff'), 'Hallo');
    await user.type(screen.getByLabelText('Message'), 'Tolle Witze!');
    await user.click(screen.getByRole('button', { name: 'Nachricht absenden' }));

    expect(await screen.findByText('Senden der Kontaktemail erfolgreich')).toBeInTheDocument();
    expect(sent).toEqual({ name: 'Max', email: 'max@der-witz-des-tages.local', subject: 'Hallo', message: 'Tolle Witze!' });
    await waitFor(() => expect(screen.getByLabelText('Dein Name')).toHaveValue(''));
  });

  it('validates the fields', async () => {
    const { user } = renderRoute('/kontakt/');

    await user.type(await screen.findByLabelText('Email'), 'kein-email');
    await user.click(screen.getByRole('button', { name: 'Nachricht absenden' }));

    expect(await screen.findByText('Enter a valid email')).toBeInTheDocument();
    expect(screen.getByText('Message is required')).toBeInTheDocument();
  });
});
