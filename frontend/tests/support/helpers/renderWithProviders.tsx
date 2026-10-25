import { ReactElement, ReactNode, Suspense } from 'react';
import { Provider } from 'react-redux';
import { MemoryRouter } from 'react-router-dom';
import { render, RenderOptions } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { setupStore, TestStore, RootReducerState } from '@/store/setupStore';
import { ColorThemeProvider } from '@/context/colorTheme/colorThemeContext';
import axiosInstance from '@/services/api';
import http from '@/services/httpService';
import type { RootState } from '@/store';
import type { Store } from 'redux';
import { buildState, DeepPartial } from './preloadedState';

export interface ProviderOptions {
  preloadedState?: RootReducerState | DeepPartial<RootReducerState>;
  store?: TestStore;
  route?: string;
}

// The app wires its axios interceptors to the one store in main.tsx; every test
// gets a fresh store, so they are re-wired to it.
export const wireApi = (store: TestStore) => {
  axiosInstance.interceptors.request.clear();
  axiosInstance.interceptors.response.clear();
  http.apiSetup(store as unknown as Store<RootState>);
};

// No PersistGate/StoreGate: persistence is covered by the migration tests, and it makes every render async.
export const createWrapper = (options: ProviderOptions = {}) => {
  const { preloadedState, store = setupStore(buildState(preloadedState ?? {})), route = '/' } = options;
  wireApi(store);

  const Wrapper = ({ children }: { children: ReactNode }) => (
    <Provider store={store}>
      <ColorThemeProvider>
        <MemoryRouter initialEntries={[route]}>
          <Suspense fallback={null}>{children}</Suspense>
        </MemoryRouter>
      </ColorThemeProvider>
    </Provider>
  );

  return { store, Wrapper };
};

export const renderWithProviders = (
  ui: ReactElement,
  options: ProviderOptions & Omit<RenderOptions, 'wrapper'> = {},
) => {
  const { preloadedState, store: given, route, ...renderOptions } = options;
  const { store, Wrapper } = createWrapper({ preloadedState, store: given, route });

  return {
    store,
    user: userEvent.setup(),
    ...render(ui, { wrapper: Wrapper, ...renderOptions }),
  };
};
