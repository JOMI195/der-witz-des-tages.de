import { describe, expect, it, vi } from 'vitest';
import { act, render, screen } from '@testing-library/react';
import { Provider } from 'react-redux';
import ErrorBoundary from '@/common/components/error/errorBoundary/errorBoundary';
import StoreGate from '@/common/components/storeGate';
import localStorageBuildVersionUpdate from '@/common/components/localStorageBuildVersionUpdateService';
import { setupStore } from '@/store/setupStore';
import { buildState, renderRoute, signedInState } from '@tests/helpers';

const Boom = () => {
  throw new Error('boom');
};

describe('error boundary', () => {
  it('reloads once after the first error', () => {
    vi.useFakeTimers();
    vi.spyOn(console, 'error').mockImplementation(() => {});
    localStorage.setItem('persist:der-witz-des-tages-data', '{}');

    render(
      <ErrorBoundary>
        <Boom />
      </ErrorBoundary>,
    );
    act(() => vi.advanceTimersByTime(2000));

    expect(window.location.reload).toHaveBeenCalled();
    expect(localStorage.getItem('persist:der-witz-des-tages-data')).toBeNull();
    vi.useRealTimers();
  });

  it('shows the final error page when it happens again', () => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    localStorage.setItem('error_count', JSON.stringify([{ timestamp: 'earlier' }]));

    render(
      <ErrorBoundary>
        <Boom />
      </ErrorBoundary>,
    );

    expect(screen.getByText('Kritischer Systemfehler')).toBeInTheDocument();
    expect(localStorage.getItem('error_count')).toBeNull();
  });
});

describe('build version check', () => {
  it('remembers the first version it sees', () => {
    localStorageBuildVersionUpdate();

    expect(localStorage.getItem('APP_BUILD_VERSION')).toBe('test-build');
    expect(window.location.reload).not.toHaveBeenCalled();
  });

  it('drops the persisted store and reloads on a new build', () => {
    localStorage.setItem('APP_BUILD_VERSION', 'old-build');
    localStorage.setItem('persist:der-witz-des-tages-data', '{}');

    localStorageBuildVersionUpdate();

    expect(localStorage.getItem('persist:der-witz-des-tages-data')).toBeNull();
    expect(localStorage.getItem('APP_BUILD_VERSION')).toBe('test-build');
    expect(window.location.reload).toHaveBeenCalled();
  });
});

describe('store gate', () => {
  it('waits for rehydration', () => {
    const store = setupStore(buildState());
    const withPersist = (rehydrated: boolean) => {
      const state = { ...store.getState(), _persist: { version: 4, rehydrated } };
      return { ...store, getState: () => state } as typeof store;
    };

    const { rerender } = render(
      <Provider store={withPersist(false)}>
        <StoreGate>inhalt</StoreGate>
      </Provider>,
    );
    expect(screen.queryByText('inhalt')).not.toBeInTheDocument();

    rerender(
      <Provider store={withPersist(true)}>
        <StoreGate>inhalt</StoreGate>
      </Provider>,
    );
    expect(screen.getByText('inhalt')).toBeInTheDocument();
  });
});

describe('top app bar', () => {
  it('switches the color mode', async () => {
    const { user, store } = renderRoute('/');

    await user.click(await screen.findByRole('button', { name: 'In den dunklen Modus wechseln' }));

    expect(store.getState().ui.settings.design.colorTheme).toBe('dark');
    expect(screen.getByRole('button', { name: 'In den hellen Modus wechseln' })).toBeInTheDocument();
  });

  it('opens the account menu for signed in users', async () => {
    const { user, router } = renderRoute('/', { preloadedState: signedInState() });

    await user.click(await screen.findByRole('button', { name: 'Kontomenü öffnen' }));
    await user.click(await screen.findByRole('menuitem', { name: /Konto/ }));

    expect(router.state.location.pathname).toBe('/settings/user/');
  });
});
