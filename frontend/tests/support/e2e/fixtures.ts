import { expect, Page, test as base } from '@playwright/test';
import { alice } from './seed';

export const signIn = async (page: Page, user = alice) => {
  await page.goto('/auth/sign-in/');
  await page.getByLabel('Email').fill(user.email);
  await page.getByLabel('Passwort').fill(user.password);
  await page.getByRole('button', { name: 'anmelden' }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole('button', { name: 'Kontomenü öffnen' })).toBeVisible();
};

export const test = base.extend<{ signedInPage: Page }>({
  signedInPage: async ({ page }, use) => {
    await signIn(page);
    await use(page);
  },
});

export { expect };
