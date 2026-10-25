import { Suspense } from 'react';
import { Provider } from 'react-redux';
import { RouterProvider, createMemoryRouter } from 'react-router-dom';
import { render } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { routes } from '@/routes/routing';
import { setupStore, type RootReducerState, type TestStore } from '@/store/setupStore';
import { ColorThemeProvider } from '@/context/colorTheme/colorThemeContext';
import LoadingFallback from '@/common/components/loadingFallback';
import { buildState, type DeepPartial } from './preloadedState';
import { wireApi } from './renderWithProviders';

export interface RenderRouteOptions {
  preloadedState?: RootReducerState | DeepPartial<RootReducerState>;
  store?: TestStore;
}

/**
 * Mounts the real route table at `path`. Use this for anything that spans more
 * than one screen; single components go through renderWithProviders.
 */
export const renderRoute = (path: string, options: RenderRouteOptions = {}) => {
  const { preloadedState, store = setupStore(buildState(preloadedState ?? {})) } = options;
  wireApi(store);
  const router = createMemoryRouter(routes, { initialEntries: [path] });

  return {
    store,
    router,
    user: userEvent.setup(),
    ...render(
      <Provider store={store}>
        <ColorThemeProvider>
          {/* main.tsx wraps the app the same way; the lazy routes suspend into it. */}
          <Suspense fallback={<LoadingFallback />}>
            <RouterProvider router={router} />
          </Suspense>
        </ColorThemeProvider>
      </Provider>,
    ),
  };
};
