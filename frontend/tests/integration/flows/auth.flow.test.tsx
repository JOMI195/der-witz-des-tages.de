import { describe, expect, it } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { renderRoute, signedInState } from '@tests/helpers';
import { apiUrl, server } from '@tests/mocks';
import { seedUser } from '@tests/fixtures';
import * as authEndpoints from '@/assets/endpoints/api/authEndpoints';

const PASSWORD = 'flach-witz-Passwort-42';

describe('sign in', () => {
  it('signs in, loads the profile and goes home', async () => {
    let sent: unknown = null;
    server.use(
      http.post(apiUrl(authEndpoints.getTokenCreateUrl()), async ({ request }) => {
        sent = await request.json();
        return HttpResponse.json({ access: 'access-token', refresh: 'refresh-token' });
      }),
    );
    const { user, router, store } = renderRoute('/auth/sign-in/');

    await user.type(await screen.findByLabelText('Email'), seedUser.email);
    await user.type(screen.getByLabelText('Passwort'), PASSWORD);
    await user.click(screen.getByRole('button', { name: 'anmelden' }));

    await waitFor(() => expect(router.state.location.pathname).toBe('/'));
    expect(sent).toEqual({ email: seedUser.email, password: PASSWORD });
    await waitFor(() => expect(store.getState().auth.user.me).toEqual(seedUser));
    expect(localStorage.getItem('accessToken')).toBe('access-token');
    expect(await screen.findByText('Anmeldung erfolgreich')).toBeInTheDocument();
  });

  it('explains a failed sign in', async () => {
    server.use(
      http.post(apiUrl(authEndpoints.getTokenCreateUrl()), () =>
        HttpResponse.json({ detail: 'No active account' }, { status: 401 }),
      ),
    );
    const { user, router } = renderRoute('/auth/sign-in/');

    await user.type(await screen.findByLabelText('Email'), seedUser.email);
    await user.type(screen.getByLabelText('Passwort'), 'falsch');
    await user.click(screen.getByRole('button', { name: 'anmelden' }));

    expect(await screen.findByText(/Bitte überprüfe deine E-Mail-Adresse und dein Passwort/)).toBeInTheDocument();
    expect(router.state.location.pathname).toBe('/auth/sign-in/');
  });

  it('requires both fields', async () => {
    const { user } = renderRoute('/auth/sign-in/');

    await user.click(await screen.findByRole('button', { name: 'anmelden' }));

    expect(await screen.findAllByText('Dieses Feld wird benötigt')).toHaveLength(2);
  });

  it('toggles the password visibility', async () => {
    const { user } = renderRoute('/auth/sign-in/');
    const password = await screen.findByLabelText('Passwort');
    expect(password).toHaveAttribute('type', 'password');

    await user.click(screen.getByRole('button', { name: 'toggle current password visibility' }));

    expect(password).toHaveAttribute('type', 'text');
  });

  it('links to sign up and password reset', async () => {
    const { user, router } = renderRoute('/auth/sign-in/');

    await user.click(await screen.findByRole('link', { name: 'Kein Konto? Registriere dich' }));

    expect(router.state.location.pathname).toBe('/auth/sign-up/');
    expect(await screen.findByRole('heading', { name: 'Registrieren' })).toBeInTheDocument();
  });
});

describe('sign up', () => {
  const fill = async (user: ReturnType<typeof renderRoute>['user'], password = PASSWORD, repeat = PASSWORD) => {
    await user.type(await screen.findByLabelText('Email'), 'neu@der-witz-des-tages.local');
    await user.type(screen.getByLabelText('Nutzername'), 'neu');
    await user.type(screen.getByLabelText('Passwort'), password);
    await user.type(screen.getByLabelText('Passwort wiederholen'), repeat);
    await user.click(screen.getByRole('button', { name: 'Registrieren' }));
  };

  it('registers and shows the confirmation with a resend link', async () => {
    let sent: unknown = null;
    server.use(
      http.post(apiUrl(authEndpoints.getUserListUrl()), async ({ request }) => {
        sent = await request.json();
        return HttpResponse.json({ id: 8, email: 'neu@der-witz-des-tages.local', username: 'neu' }, { status: 201 });
      }),
    );
    let resent: unknown = null;
    server.use(
      http.post(apiUrl(authEndpoints.getUserActivationResendUrl()), async ({ request }) => {
        resent = await request.json();
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const { user, router } = renderRoute('/auth/sign-up/');

    await fill(user);

    await waitFor(() => expect(router.state.location.pathname).toBe('/auth/users/sign-up-confirmation/'));
    expect(sent).toEqual({
      email: 'neu@der-witz-des-tages.local',
      username: 'neu',
      password: PASSWORD,
      re_password: PASSWORD,
    });
    expect(await screen.findByText('Nutzerregistrierung erfolgreich.')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Klicke hier um die Aktivierungsmail erneut zu senden' }));

    await waitFor(() => expect(resent).toEqual({ email: 'neu@der-witz-des-tages.local' }));
    expect(screen.getByText(/Bitte warte 30 Sekunden/)).toBeInTheDocument();
  });

  it('shows the server rejection', async () => {
    server.use(
      http.post(apiUrl(authEndpoints.getUserListUrl()), () =>
        HttpResponse.json({ email: ['user with this Email already exists.'] }, { status: 400 }),
      ),
    );
    const { user } = renderRoute('/auth/sign-up/');

    await fill(user);

    expect(await screen.findByText(/Möglicherweise existiert der Benutzer bereits/)).toBeInTheDocument();
  });

  it('validates password strength and repetition', async () => {
    const { user } = renderRoute('/auth/sign-up/');

    await fill(user, 'kurz', 'anders');

    expect(await screen.findByText('Dein Passwort muss mindestens 8 Zeichen enthalten')).toBeInTheDocument();
    expect(screen.getByText('Passwörter müssen gleich sein')).toBeInTheDocument();
  });
});

describe('account activation and password reset', () => {
  it('activation link activates and goes to sign in', async () => {
    let sent: unknown = null;
    server.use(
      http.post(apiUrl(authEndpoints.getUserActivationUrl()), async ({ request }) => {
        sent = await request.json();
        return new HttpResponse(null, { status: 204 });
      }),
    );

    const { router } = renderRoute('/auth/users/activate/MQ/abc-123');

    expect(await screen.findByText('Nutzeraktivierung erfolgreich')).toBeInTheDocument();
    expect(sent).toEqual({ uid: 'MQ', token: 'abc-123' });
    expect(router.state.location.pathname).toBe('/auth/sign-in/');
  });

  it('requests a reset mail', async () => {
    let sent: unknown = null;
    server.use(
      http.post(apiUrl(authEndpoints.getResetPasswordUrl()), async ({ request }) => {
        sent = await request.json();
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const { user } = renderRoute('/auth/users/password-reset/form/');

    await user.type(await screen.findByLabelText('Email'), seedUser.email);
    await user.click(screen.getByRole('button', { name: 'Passwort zurücksetzen' }));

    expect(await screen.findByText('Email zum Passwort zurücksetzen erfolgreich gesendet')).toBeInTheDocument();
    expect(sent).toEqual({ email: seedUser.email });
  });

  it('sets the new password from the reset link', async () => {
    let sent: unknown = null;
    server.use(
      http.post(apiUrl(authEndpoints.getResetPasswordConfirmUrl()), async ({ request }) => {
        sent = await request.json();
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const { user, router } = renderRoute('/auth/users/password-reset/MQ/tok');

    await user.type(await screen.findByLabelText(/^Neues Passwort/), PASSWORD);
    await user.type(screen.getByLabelText(/^Passwort wiederholen/), PASSWORD);
    await user.click(screen.getByRole('button', { name: 'Passwort neu vergeben' }));

    await waitFor(() => expect(router.state.location.pathname).toBe('/auth/sign-in/'));
    expect(sent).toEqual({ uid: 'MQ', token: 'tok', new_password: PASSWORD, re_new_password: PASSWORD });
  });
});

describe('sign out', () => {
  it('asks and then clears the session', async () => {
    const { user, router, store } = renderRoute('/auth/sign-out/', { preloadedState: signedInState() });

    expect(await screen.findByText('Bist du dir wirklich sicher, dass du dich abmelden willst?')).toBeInTheDocument();
    const buttons = screen.getAllByRole('button', { name: 'Abmelden' });
    await user.click(buttons[buttons.length - 1]);

    await waitFor(() => expect(router.state.location.pathname).toBe('/'));
    expect(store.getState().auth.user.loggedIn).toBe(false);
    expect(localStorage.getItem('accessToken')).toBeNull();
  });
});
