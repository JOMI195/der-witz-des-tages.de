import { expect, signIn, test } from '../support/e2e/fixtures';
import { bob, carol } from '../support/e2e/seed';

test('a user renames themselves and subscribes to the newsletter', async ({ page }) => {
  await signIn(page, bob);
  await page.goto('/settings/user/');

  const username = page.getByLabel('Nutzername');
  await expect(username).toHaveValue(bob.username);
  await username.fill('bob_e2e');
  await page.getByLabel('Täglichen Witz-des-Tages als Newsletter erhalten').check();
  await page.getByRole('button', { name: 'Speichern' }).first().click();
  await expect(page.getByText('Nutzerupdate erfolgreich')).toBeVisible();

  await page.reload();
  await expect(page.getByLabel('Nutzername')).toHaveValue('bob_e2e');
  await expect(page.getByLabel('Täglichen Witz-des-Tages als Newsletter erhalten')).toBeChecked();
});

test('a user deletes their account and cannot sign in again', async ({ page }) => {
  await signIn(page, carol);
  await page.goto('/settings/user/');

  await page.getByRole('tab', { name: 'Löschen' }).click();
  await page.getByRole('button', { name: 'Mein Konto löschen' }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByLabel('Passwort').fill(carol.password);
  await dialog.getByRole('button', { name: 'Löschen bestätigen' }).click();
  await expect(page.getByText('Löschen des Nutzerkontos erfolgreich')).toBeVisible();

  await page.goto('/auth/sign-in/');
  await page.getByLabel('Email').fill(carol.email);
  await page.getByLabel('Passwort').fill(carol.password);
  await page.getByRole('button', { name: 'anmelden' }).click();
  await expect(page.getByText(/Bitte überprüfe deine E-Mail-Adresse und dein Passwort/)).toBeVisible();
});

test('the dark mode survives a reload', async ({ page }) => {
  await page.goto('/');

  await page.getByRole('button', { name: 'In den dunklen Modus wechseln' }).click();
  await page.reload();

  await expect(page.getByRole('button', { name: 'In den hellen Modus wechseln' })).toBeVisible();
});
