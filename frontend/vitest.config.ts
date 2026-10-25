import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import path from 'path';

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(import.meta.dirname, 'src'),
      '@tests': path.resolve(import.meta.dirname, 'tests/support'),
    },
  },
  test: {
    environment: 'jsdom',
    globals: false,
    setupFiles: ['./tests/support/setup/vitest.setup.ts'],
    include: ['tests/{unit,integration}/**/*.test.{ts,tsx}'],
    exclude: ['node_modules/**', 'build/**'],
    restoreMocks: true,
    clearMocks: true,
    // Rendering a whole route tree under coverage instrumentation outruns the 5s default.
    testTimeout: 15_000,
    // The root .env files are gitignored; committed tests must not depend on them.
    env: {
      TZ: 'UTC',
      VITE_API_BASE_URL: 'http://localhost:8000/api',
      VITE_API_MEDIA_BASE_URL: 'http://localhost:8000',
      VITE_APP_PRODUCTION: 'False',
      VITE_APP_BUILD_VERSION: 'test-build',
      VITE_APP_COOKIE_CONSENT_LIFETIME: '30',
    },
    coverage: {
      provider: 'v8',
      reporter: ['text', 'html'],
      include: ['src/**'],
      exclude: ['src/types/**', 'src/assets/**', 'src/**/*.d.ts', 'src/main.tsx'],
      // The measured baseline, rounded down. Raise it, never lower it.
      thresholds: { statements: 90, branches: 85, functions: 68, lines: 90 },
    },
  },
});
