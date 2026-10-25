import { afterEach, describe, expect, it, vi } from 'vitest';
import authReducer, * as auth from '@/store/entities/authentication/authentication.slice';
import jokesReducer, * as jokes from '@/store/entities/jokes/jokes.slice';
import settingsReducer, * as settings from '@/store/ui/settings/settings.slice';
import navigationReducer, * as navigation from '@/store/ui/navigation/navigation.slice';
import authUiReducer from '@/store/ui/authentication/authentication.slice';
import { credentials, galleryPage, jokeOfTheDay, seedUser } from '@tests/fixtures';

const init = { type: '@@tests/INIT' };

describe('authentication slice', () => {
  it('stores the tokens and mirrors them into localStorage', () => {
    const state = authReducer(undefined, auth.authenticationFulfilled(credentials));

    expect(state.loggedIn).toBe(true);
    expect(state.accessToken).toBe('access-token');
    expect(localStorage.getItem('accessToken')).toBe('access-token');
    expect(localStorage.getItem('refreshToken')).toBe('refresh-token');
  });

  it('signing out resets everything', () => {
    const signedIn = authReducer(authReducer(undefined, auth.authenticationFulfilled(credentials)), auth.getUserDataFulfilled(seedUser));

    const state = authReducer(signedIn, auth.signedOut());

    expect(state).toEqual(authReducer(undefined, init));
    expect(localStorage.getItem('accessToken')).toBeNull();
  });

  it('a deleted user is signed out', () => {
    const signedIn = authReducer(undefined, auth.authenticationFulfilled(credentials));

    const state = authReducer(signedIn, auth.userDeleteFulfilled());

    expect(state.loggedIn).toBe(false);
    expect(state.me.email).toBe('');
    expect(localStorage.getItem('loggedIn')).toBeNull();
  });

  it('tracks loading', () => {
    const pending = authReducer(undefined, auth.userUpdatePending());
    expect(pending.api.loading).toBe(true);
    expect(authReducer(pending, auth.userUpdateFulfilled(seedUser)).me).toEqual(seedUser);
  });
});

describe('authentication ui slice', () => {
  it('turns results into snackbars', () => {
    const pending = authUiReducer(undefined, auth.authenticationPending());
    expect(pending.snackbar.loading).toEqual({ open: true, message: 'Anmeldung läuft' });

    const failed = authUiReducer(pending, auth.authenticationRejected());
    expect(failed.snackbar.alert).toEqual({ open: true, message: 'Anmeldung fehlgeschlagen', severity: 'error' });
    expect(failed.snackbar.loading.open).toBe(false);
  });
});

describe('jokes slice', () => {
  it('stores the joke of the day', () => {
    const state = jokesReducer(undefined, jokes.jokeOfTheDayReceived(jokeOfTheDay));

    expect(state.joke_of_the_day).toEqual(jokeOfTheDay);
    expect(state.api.loading).toBe(false);
  });

  it('keeps the selected page when a gallery page arrives', () => {
    const onPage3 = jokesReducer(undefined, jokes.jokesWithPicturesPaginatedPageSet(3));

    const state = jokesReducer(onPage3, jokes.jokesWithPicturesPaginatedReceived(galleryPage()));

    expect(state.jokes_with_pictures_paginated.page).toBe(3);
    expect(state.jokes_with_pictures_paginated.results).toHaveLength(3);
  });
});

describe('settings slice', () => {
  afterEach(() => vi.restoreAllMocks());

  it('persists the color theme', () => {
    const state = settingsReducer(undefined, settings.designSelected('dark'));

    expect(state.design.colorTheme).toBe('dark');
    expect(localStorage.getItem('colorTheme')).toBe('dark');
  });

  it('cookie consent expires after the configured lifetime', () => {
    vi.spyOn(Date, 'now').mockReturnValue(0);

    const state = settingsReducer(undefined, settings.allCookiesAccepted());

    expect(state.cookies.analyticsCookies).toBe(true);
    expect(state.cookies.consentExpiry).toBe(30 * 24 * 60 * 60 * 1000);
  });

  it('declining analytics keeps them off', () => {
    const state = settingsReducer(undefined, settings.analyticsCookiesDeclined());

    expect(state.cookies.analyticsCookies).toBe(false);
    expect(localStorage.getItem('analyticsCookies')).toBe('false');
  });

  it('opens and closes the bottom navigation', () => {
    const open = settingsReducer(undefined, settings.bottomNavigationOpened());
    expect(open.navigation.bottomNavigation.open).toBe(true);
    expect(settingsReducer(open, settings.bottomNavigationClosed()).navigation.bottomNavigation.open).toBe(false);
  });
});

describe('navigation slice', () => {
  it('tracks the feature and the login dialog', () => {
    let state = navigationReducer(undefined, navigation.setSelectedFeature('settings'));
    state = navigationReducer(state, navigation.openLoginOptionsDialog());

    expect(state.selectedFeature.title).toBe('settings');
    expect(state.dialogs.loginOptions.open).toBe(true);
    expect(navigationReducer(state, navigation.closeLoginOptionsDialog()).dialogs.loginOptions.open).toBe(false);
  });
});
