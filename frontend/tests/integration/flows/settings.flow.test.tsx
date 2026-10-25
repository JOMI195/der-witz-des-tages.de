import { describe, expect, it } from 'vitest';
import { screen, waitFor, within } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { renderRoute, signedInState } from '@tests/helpers';
import { apiUrl, server } from '@tests/mocks';
import { seedUser } from '@tests/fixtures';
import * as authEndpoints from '@/assets/endpoints/api/authEndpoints';

const PASSWORD = 'flach-witz-Passwort-42';

describe('user settings', () => {
  it('are only for signed in users', async () => {
    const { router } = renderRoute('/settings/user/');

    await waitFor(() => expect(router.state.location.pathname).toBe('/'));
  });

  it('shows and saves the profile', async () => {
    let sent: unknown = null;
    server.use(
      http.patch(apiUrl(authEndpoints.getMyUserDataUrl()), async ({ request }) => {
        sent = await request.json();
        return HttpResponse.json({ ...seedUser, ...(sent as object) });
      }),
    );
    const { user, store } = renderRoute('/settings/user/', { preloadedState: signedInState() });

    const username = await screen.findByLabelText('Nutzername');
    await waitFor(() => expect(username).toHaveValue('seed_alice'));
    expect(screen.getByDisplayValue(seedUser.email)).toBeDisabled();
    const newsletter = screen.getByLabelText('Täglichen Witz-des-Tages als Newsletter erhalten');
    expect(newsletter).toBeChecked();

    await user.clear(username);
    await user.type(username, 'alice2');
    await user.click(newsletter);
    await user.click(screen.getAllByRole('button', { name: 'Speichern' })[0]);

    await waitFor(() => expect(sent).toEqual({ username: 'alice2', account: { recieves_newsletter: false } }));
    expect(await screen.findByText('Nutzerupdate erfolgreich')).toBeInTheDocument();
    expect(store.getState().auth.user.me.username).toBe('alice2');
  });

  it('changes the password', async () => {
    let sent: unknown = null;
    server.use(
      http.post(apiUrl(authEndpoints.getSetPasswordUrl()), async ({ request }) => {
        sent = await request.json();
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const { user } = renderRoute('/settings/user/', { preloadedState: signedInState() });

    await user.click(await screen.findByRole('tab', { name: 'Passwort' }));
    await user.type(await screen.findByLabelText('Aktuelles Passwort'), 'seed-alice-dev-pass1');
    await user.type(screen.getByLabelText('Neues Passwort'), PASSWORD);
    await user.type(screen.getByLabelText('Neues Passwort wiederholen'), PASSWORD);
    const panel = screen.getByRole('tabpanel');
    await user.click(within(panel).getByRole('button', { name: 'Speichern' }));

    expect(await screen.findByText('Vergabe eines neuen Passwort erfolgreich')).toBeInTheDocument();
    expect(sent).toEqual({ current_password: 'seed-alice-dev-pass1', new_password: PASSWORD, re_new_password: PASSWORD });
  });

  it('deletes the account after confirming the password', async () => {
    let sent: unknown = null;
    server.use(
      http.delete(apiUrl(authEndpoints.getMyUserDataUrl()), async ({ request }) => {
        sent = await request.json();
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const { user, router, store } = renderRoute('/settings/user/', { preloadedState: signedInState() });

    await user.click(await screen.findByRole('tab', { name: 'Löschen' }));
    await user.click(await screen.findByRole('button', { name: 'Mein Konto löschen' }));
    const dialog = await screen.findByRole('dialog');
    await user.click(within(dialog).getByLabelText('Nutzername erhalten'));
    await user.type(within(dialog).getByLabelText('Passwort'), 'seed-alice-dev-pass1');
    await user.click(within(dialog).getByRole('button', { name: 'Löschen bestätigen' }));

    await waitFor(() => expect(router.state.location.pathname).toBe('/'));
    expect(sent).toEqual({ password: 'seed-alice-dev-pass1', anonymize: false });
    expect(store.getState().auth.user.loggedIn).toBe(false);
    expect(await screen.findByText('Löschen des Nutzerkontos erfolgreich')).toBeInTheDocument();
  });

  it('a wrong password keeps the account', async () => {
    server.use(
      http.delete(apiUrl(authEndpoints.getMyUserDataUrl()), () =>
        HttpResponse.json({ detail: 'Incorrect password.' }, { status: 400 }),
      ),
    );
    const { user, store } = renderRoute('/settings/user/', { preloadedState: signedInState() });

    await user.click(await screen.findByRole('tab', { name: 'Löschen' }));
    await user.click(await screen.findByRole('button', { name: 'Mein Konto löschen' }));
    const dialog = await screen.findByRole('dialog');
    await user.type(within(dialog).getByLabelText('Passwort'), 'falsch');
    await user.click(within(dialog).getByRole('button', { name: 'Löschen bestätigen' }));

    expect(await screen.findByText('Löschen des Nutzerkontos fehlgeschlagen')).toBeInTheDocument();
    expect(store.getState().auth.user.loggedIn).toBe(true);
  });
});

describe('app settings', () => {
  it('switches to the dark theme', async () => {
    const { user, store } = renderRoute('/settings/app/');

    expect(await screen.findByRole('heading', { name: 'Einstellungen' })).toBeInTheDocument();
    await user.click(screen.getAllByRole('checkbox')[0]);

    expect(store.getState().ui.settings.design.colorTheme).toBe('dark');
    expect(localStorage.getItem('colorTheme')).toBe('dark');
  });

  it('shows the privacy tab', async () => {
    const { user } = renderRoute('/settings/app/');

    await user.click(await screen.findByRole('tab', { name: 'Privatspähre' }));

    expect(await screen.findByLabelText('Notwendige Cookies')).toBeChecked();
  });
});
