// DASH-12c: Mensajes como bandeja en el celular.
//
// Sobre `picker-e2e`: abrir un mensaje lo marca como leído, y el contador de `dash-e2e` lo
// vigila dashboard.spec.js en paralelo. Los dos mensajes los siembra seed_e2e_tenants.
const { test, expect } = require('./fixtures');
const AxeBuilder = require('@axe-core/playwright').default;

const ORIGIN = 'http://picker-e2e.localhost:8811';

test.use({ viewport: { width: 375, height: 700 }, hasTouch: true });

const axe = async (page) => (await new AxeBuilder({ page }).options({ preload: false })
  .withTags(['wcag2a', 'wcag2aa']).analyze()).violations;

test('la bandeja es compacta y abrir un mensaje lo marca como leído', async ({ page }) => {
  await page.goto(`${ORIGIN}/auth/login/?next=/dashboard/contacts/`);
  await page.fill('#username', 'owner-picker-e2e');
  await page.fill('#password', 'e2e-only-owner-pass');
  await Promise.all([
    page.waitForURL(/\/dashboard\/contacts\/$/),
    page.click('button[type="submit"]'),
  ]);

  const rows = page.locator('[data-inbox] a');
  await expect(rows).toHaveCount(2);
  for (const row of await rows.all()) {
    const box = await row.boundingBox();
    expect(box.height).toBeGreaterThanOrEqual(56);
    expect(box.height).toBeLessThanOrEqual(110);
  }
  // Los cuatro filtros caben en una línea.
  const tops = await page.locator('[data-inbox-filters] a').evaluateAll(
    (els) => els.map((e) => Math.round(e.getBoundingClientRect().top)));
  expect(tops.length).toBe(4);
  expect(new Set(tops).size).toBe(1);
  expect(await axe(page)).toEqual([]);

  const row = rows.filter({ hasText: 'Marta Celular' });
  await expect(row).toContainText('Sin leer');
  await row.tap();
  await expect(page.getByRole('heading', { name: 'Marta Celular' })).toBeVisible();
  await expect(page.getByText('Segunda línea del mensaje')).toBeVisible();
  for (const [name, href] of [['Responder', /^mailto:marta@e2e\.test/], ['Llamar', /^tel:\+56912345678$/],
    ['WhatsApp', /^https:\/\/wa\.me\/56912345678\?text=/]]) {
    const link = page.getByRole('link', { name, exact: true });
    await expect(link).toHaveAttribute('href', href);
    await expect(link).toBeInViewport({ ratio: 1 });
    expect((await link.boundingBox()).height).toBeGreaterThanOrEqual(44);
  }
  expect(await page.evaluate(
    () => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
  expect(await axe(page)).toEqual([]);

  await page.locator('main').getByRole('link', { name: 'Mensajes' }).tap();
  await expect(row).not.toContainText('Sin leer');

  await row.tap();
  await page.getByRole('button', { name: 'Marcar como respondido' }).tap();
  await expect(page).toHaveURL(/\/dashboard\/contacts\/$/);
  await expect(row).toContainText('Respondido');
});
