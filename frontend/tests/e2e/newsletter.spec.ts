import { expect, test } from '../support/e2e/fixtures';
import { latestMailTo, linkIn } from '../support/e2e/mailhog';
import { activeReciever, pendingReciever } from '../support/e2e/seed';

test('a visitor subscribes and confirms through the mail', async ({ page }) => {
  const email = `e2e.newsletter.${Date.now()}@der-witz-des-tages.local`;

  await page.goto('/');
  await page.getByLabel('Email').fill(email);
  await page.getByRole('button', { name: 'Jetzt Anmelden' }).click();
  await expect(page.getByText(/Anmeldung zum Newsletter erfolgreich\. Übeprüfe deine Mails/).first()).toBeVisible();

  await page.goto(linkIn(await latestMailTo(email), 'joke-newsletter/newsletter-recievers/activate/'));
  await expect(page.getByText('Aktivierung des Newsletter Abonnements erfolgreich')).toBeVisible();
  await expect(page).toHaveURL(/\/$/);
});

test('the seeded pending subscription activates with its token', async ({ page }) => {
  await page.goto(`/joke-newsletter/newsletter-recievers/activate/${pendingReciever.activation_token}`);

  await expect(page.getByText('Aktivierung des Newsletter Abonnements erfolgreich')).toBeVisible();
});

// Only the daily newsletter carries the unsubscribe link, so the seeded token stands in for it.
test('the unsubscribe link of an active subscription works', async ({ page }) => {
  await page.goto(`/joke-newsletter/newsletter-recievers/unsubscribe/${activeReciever.unsubscribe_token}`);

  await expect(page.getByText('Abmeldung vom Newsletter erfolgreich')).toBeVisible();
});
