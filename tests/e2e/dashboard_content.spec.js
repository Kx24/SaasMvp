// DASH-12a: Secciones y servicios en el celular (filas que se tocan, sin acciones por hover).
//
// Solo lectura sobre `picker-e2e`: el borrado se abre pero no se confirma.
const { test, expect } = require('./fixtures');
const AxeBuilder = require('@axe-core/playwright').default;

const ORIGIN = 'http://picker-e2e.localhost:8811';

test.use({ viewport: { width: 375, height: 700 }, hasTouch: true });

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/auth/login/?next=/dashboard/sections/`);
  await page.fill('#username', 'owner-picker-e2e');
  await page.fill('#password', 'e2e-only-owner-pass');
  await Promise.all([
    page.waitForURL(/\/dashboard\/sections\/$/),
    page.click('button[type="submit"]'),
  ]);
});

test('las filas se tocan enteras y el nombre se lee completo', async ({ page }) => {
  const rows = page.locator('main a[href$="/edit/"]');
  const total = await rows.count();
  expect(total).toBeGreaterThanOrEqual(4);
  for (let i = 0; i < total; i += 1) {
    const box = await rows.nth(i).boundingBox();
    expect(box.height).toBeGreaterThanOrEqual(56);
    expect(box.width).toBeGreaterThan(300);
  }
  const cut = await rows.locator('h3').evaluateAll(
    (els) => els.filter((e) => e.scrollWidth > e.clientWidth).map((e) => e.textContent.trim()));
  expect(cut).toEqual([]);

  const add = await page.getByRole('link', { name: 'Agregar servicio' }).boundingBox();
  expect(add.height).toBeGreaterThanOrEqual(44);
  expect(await page.evaluate(
    () => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);

  const results = await new AxeBuilder({ page }).options({ preload: false })
    .withTags(['wcag2a', 'wcag2aa']).analyze();
  expect(results.violations).toEqual([]);
});

test('tocar un servicio lo abre y desde ahí se llega a eliminar', async ({ page }) => {
  await page.locator('main a[href*="/dashboard/service/"][href$="/edit/"]').first().tap();
  await expect(page.locator('input[name="name"]')).toHaveValue('Servicio E2E');

  const del = page.getByRole('link', { name: 'Eliminar servicio' });
  await del.scrollIntoViewIfNeeded();
  expect((await del.boundingBox()).height).toBeGreaterThanOrEqual(44);
  await del.tap();
  await expect(page.getByRole('heading', { name: /¿Eliminar .*Servicio E2E/ })).toBeVisible();

  // Cancelar vuelve al servicio, sin borrar nada.
  await page.getByRole('link', { name: 'Cancelar' }).tap();
  await expect(page.locator('input[name="name"]')).toHaveValue('Servicio E2E');
});
