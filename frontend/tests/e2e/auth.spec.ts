import { expect, signIn, test } from '../support/e2e/fixtures';
import { latestMailTo, linkIn } from '../support/e2e/mailhog';
import { alice } from '../support/e2e/seed';

const PASSWORD = 'flach-witz-Passwort-42';

test('a seeded user signs in and out', async ({ page }) => {
  await signIn(page, alice);

  await page.getByRole('button', { name: 'Kontomenü öffnen' }).click();
  await page.getByRole('menuitem', { name: /Abmelden/ }).click();
  await page.getByRole('button', { name: 'Abmelden' }).last().click();

  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole('button', { name: 'Kontomenü öffnen' })).toHaveCount(0);
});

test('a wrong password is explained', async ({ page }) => {
  await page.goto('/auth/sign-in/');
  await page.getByLabel('Email').fill(alice.email);
  await page.getByLabel('Passwort').fill('falsch');
  await page.getByRole('button', { name: 'anmelden' }).click();

  await expect(page.getByText(/Bitte überprüfe deine E-Mail-Adresse und dein Passwort/)).toBeVisible();
});

test('a new visitor registers, activates through the mail and signs in', async ({ page }) => {
  const email = `e2e.${Date.now()}@der-witz-des-tages.local`;

  await page.goto('/auth/sign-up/');
  await page.getByLabel('Email').fill(email);
  await page.getByLabel('Nutzername').fill('e2e_neuling');
  await page.getByLabel('Passwort', { exact: true }).fill(PASSWORD);
  await page.getByLabel('Passwort wiederholen').fill(PASSWORD);
  await page.getByRole('button', { name: 'Registrieren' }).click();
  await expect(page.getByText('Nutzerregistrierung erfolgreich.')).toBeVisible();

  await page.goto(linkIn(await latestMailTo(email), 'auth/users/activate/'));
  await expect(page.getByText('Nutzeraktivierung erfolgreich')).toBeVisible();
  await expect(page).toHaveURL(/\/auth\/sign-in\/$/);

  await signIn(page, { email, password: PASSWORD, username: 'e2e_neuling' });
});
