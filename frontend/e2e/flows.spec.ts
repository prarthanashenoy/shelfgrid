import { expect, test } from '@playwright/test';
import { statSync } from 'node:fs';

const img = (name: string): string =>
  new URL(`../../docs/img/${name}`, import.meta.url).pathname;

test('all three micro-frontends mount without console errors', async ({ page }) => {
  const errors: string[] = [];
  page.on('console', (message) => {
    if (message.type() === 'error') {
      errors.push(message.text());
    }
  });
  page.on('pageerror', (error) => errors.push(String(error)));

  await page.goto('/');

  await expect(page.locator('sg-catalog')).toHaveCount(1);
  await expect(page.locator('sg-insights')).toHaveCount(1);
  await expect(page.locator('sg-tracker')).toHaveCount(2);
  await expect(page.locator('sg-catalog sg-book-card').first()).toBeVisible();

  expect(errors).toEqual([]);
});

test('catalog results sit next to the active reading shelf', async ({ page }) => {
  await page.goto('/');

  await page.fill('sg-catalog input[type="search"]', 'fiction');
  await page.click('sg-catalog form button');

  await expect(
    page.locator('sg-catalog sg-book-card h3').filter({ hasText: 'Middlemarch' }),
  ).toBeVisible();
  expect(await page.locator('sg-catalog sg-book-card').count()).toBeGreaterThan(5);
  await expect(page.locator('sg-tracker .rail-list li').first()).toBeVisible();

  await page.screenshot({ path: img('catalog-and-shelf.png') });
  expect(statSync(img('catalog-and-shelf.png')).size).toBeGreaterThan(20_000);
});

test('add a book, log pages and watch the totals move', async ({ page }) => {
  await page.goto('/');

  await page.click('sg-shell nav button[data-view="insights"]');
  const before = Number(
    (await page.locator('sg-insights sg-stat-card .value').nth(1).innerText()).replace(/,/g, ''),
  );

  await page.click('sg-shell nav button[data-view="catalog"]');
  await page.fill('sg-catalog input[type="search"]', 'dune');
  await page.click('sg-catalog form button');
  await expect(page.locator('sg-catalog sg-book-card h3').first()).toHaveText('Dune');

  await page.locator('sg-catalog sg-book-card').first().click();
  await expect(page.locator('sg-catalog .drawer h2')).toHaveText('Dune');
  await page.selectOption('sg-catalog #shelf-choice', 'reading');
  await page.click('sg-catalog .primary');
  await expect(page.locator('sg-catalog .notice')).toContainText('Reading');
  await page.click('sg-catalog .drawer .close');
  await expect(page.locator('sg-catalog .drawer')).toHaveCount(0);

  await page.click('sg-shell nav button[data-view="shelves"]');
  const board = page.locator('.shelves-view sg-tracker');
  await board.locator('.item', { hasText: 'Dune' }).click();
  await expect(page.locator('.shelves-view .detail h2')).toHaveText('Dune');

  await page.fill('.shelves-view sg-log-form #log-pages', '40');
  await page.fill('.shelves-view sg-log-form #log-note', 'Evening on the balcony');
  await page.click('.shelves-view sg-log-form button');
  await expect(page.locator('.shelves-view .history li').first()).toContainText('40 pages');

  await page.screenshot({ path: img('book-detail-log.png') });
  expect(statSync(img('book-detail-log.png')).size).toBeGreaterThan(20_000);

  await page.click('sg-shell nav button[data-view="insights"]');
  const after = Number(
    (await page.locator('sg-insights sg-stat-card .value').nth(1).innerText()).replace(/,/g, ''),
  );
  expect(after).toBe(before + 40);
});
