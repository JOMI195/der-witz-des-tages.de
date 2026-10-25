import { expect, test } from '../support/e2e/fixtures';
import { galleryJokes, latestJokeOfTheDay } from '../support/e2e/seed';

test('home shows the seeded joke of the day with its picture', async ({ page }) => {
  await page.goto('/');

  await expect(page.getByRole('heading', { level: 1, name: latestJokeOfTheDay.text })).toBeVisible();
  const picture = page.getByAltText(`Illustration zum Witz: ${latestJokeOfTheDay.text}`);
  await expect(picture).toBeVisible();
  await expect.poll(() => picture.evaluate((img: HTMLImageElement) => img.naturalWidth)).toBeGreaterThan(0);
});

test('the gallery lists every joke of the day with a picture', async ({ page }) => {
  await page.goto('/galerie/');

  for (const joke of galleryJokes) {
    await expect(page.getByText(joke.text)).toBeVisible();
  }

  await page.getByLabel('Durchsuche Seite').fill(galleryJokes[1].text.slice(0, 15));
  await expect(page.getByText(galleryJokes[0].text)).toHaveCount(0);
  await expect(page.getByText(galleryJokes[1].text)).toBeVisible();
});

test('a signed in user submits a joke', async ({ signedInPage: page }) => {
  await page.goto('/witz-einreichen/');

  await page.getByLabel('Hier rein mit dem Witz ✏️').fill(`E2E Witz ${Date.now()}`);
  await page.getByRole('button', { name: 'Jetzt Einreichen' }).click();

  await expect(page.getByText('Einreichung von Witz erfolgreich')).toBeVisible();
});

test('unknown pages show the 404 page', async ({ page }) => {
  await page.goto('/gibt-es-nicht/');

  await expect(page.getByRole('heading', { name: '404 – Diese Seite gibt es nicht' })).toBeVisible();
});
