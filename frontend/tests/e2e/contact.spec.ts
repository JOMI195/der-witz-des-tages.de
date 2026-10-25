import { expect, test } from '../support/e2e/fixtures';
import { latestMailTo } from '../support/e2e/mailhog';

test('the contact form reaches the site inbox', async ({ page }) => {
  const subject = `E2E Kontakt ${Date.now()}`;

  await page.goto('/kontakt/');
  await page.getByLabel('Dein Name').fill('Max');
  await page.getByLabel('Email').fill('max@der-witz-des-tages.local');
  await page.getByLabel('Betreff').fill(subject);
  await page.getByLabel('Message').fill('Tolle Witze!');
  await page.getByRole('button', { name: 'Nachricht absenden' }).click();

  await expect(page.getByText('Senden der Kontaktemail erfolgreich')).toBeVisible();
  expect(await latestMailTo('test@der-witz-des-tages.local')).toContain(subject);
});
