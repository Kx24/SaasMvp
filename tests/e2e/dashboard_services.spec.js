// DASH-03a: ocultar, destacar y mover servicios sin recargar (htmx), con aviso si falla.
//
// Tenant propio (`servicios-e2e`). En serie: comparten la misma lista, y cada test la deja como estaba.
const { test, expect } = require('./fixtures');
const AxeBuilder = require('@axe-core/playwright').default;

const ORIGIN = 'http://servicios-e2e.localhost:8811';
const TOGGLE = '**/dashboard/service/*/toggle-active/';

test.describe.configure({ mode: 'serial' });
test.use({ viewport: { width: 375, height: 700 }, hasTouch: true });

const names = (page) => page.locator('#service-list h3').allTextContents();
const action = (page, name) => page.getByRole('button', { name, exact: true });

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/auth/login/?next=/dashboard/sections/`);
  await page.fill('#username', 'owner-servicios-e2e');
  await page.fill('#password', 'e2e-only-owner-pass');
  await Promise.all([
    page.waitForURL(/\/dashboard\/sections\/$/),
    page.click('button[type="submit"]'),
  ]);
  await page.evaluate(() => { window.sinRecargar = true; });
});

test('ocultar, destacar y mover sin recargar, y queda guardado', async ({ page }) => {
  await action(page, 'Ocultar Urgencias').tap();
  await expect(action(page, 'Mostrar Urgencias')).toBeVisible();
  await expect(page.locator('#htmx-status')).toHaveText('Urgencias: oculto');

  await action(page, 'Destacar Urgencias').tap();
  await expect(action(page, 'No destacar Urgencias')).toBeVisible();

  await action(page, 'Subir Urgencias').tap();
  await expect.poll(async () => (await names(page))[1]).toBe('Urgencias');
  expect(await page.evaluate(() => window.sinRecargar)).toBe(true);

  await page.reload();
  expect((await names(page))[1]).toBe('Urgencias');
  await action(page, 'Mostrar Urgencias').tap();
  await expect(action(page, 'Ocultar Urgencias')).toBeVisible();
  await action(page, 'No destacar Urgencias').tap();
  await expect(action(page, 'Destacar Urgencias')).toBeVisible();
  await action(page, 'Bajar Urgencias').tap();
  await expect.poll(async () => (await names(page))[2]).toBe('Urgencias');
});

test('con el teclado el foco sigue en el mismo botón', async ({ page }) => {
  await action(page, 'Subir Urgencias').focus();
  await page.keyboard.press('Enter');
  await expect.poll(async () => (await names(page))[1]).toBe('Urgencias');
  await expect(action(page, 'Subir Urgencias')).toBeFocused();
  await page.keyboard.press('Enter');
  await expect.poll(async () => (await names(page))[0]).toBe('Urgencias');
  await expect(action(page, 'Subir Urgencias')).toBeFocused();

  for (const place of [1, 2]) {
    await action(page, 'Bajar Urgencias').click();
    await expect.poll(async () => (await names(page))[place]).toBe('Urgencias');
  }
});

test('si falla avisa y la lista no cambia', async ({ page, consoleErrors }) => {
  const alert = page.getByRole('alert');
  const before = await names(page);

  await page.route(TOGGLE, (route) => route.abort());
  await action(page, 'Ocultar Urgencias').tap();
  await expect(alert).toContainText('revisa tu conexión');
  await expect(alert.getByRole('button', { name: 'Recargar' })).toBeHidden();
  const box = await alert.locator('#htmx-error').boundingBox();
  const nav = await page.locator('#bottom-nav').boundingBox();
  expect(box.y + box.height).toBeLessThanOrEqual(nav.y);
  await alert.getByRole('button', { name: 'Cerrar aviso' }).tap();
  await expect(alert.locator('#htmx-error')).toBeHidden();
  await page.unroute(TOGGLE);

  await page.route(TOGGLE, (route) => route.fulfill({ status: 500, body: 'boom' }));
  await action(page, 'Ocultar Urgencias').tap();
  await expect(alert).toContainText('problema del sitio');
  await page.unroute(TOGGLE);

  // Sesión vencida: el servidor redirige al login; el login no debe aparecer en la lista.
  await page.context().clearCookies({ name: 'saasmvp_sessionid' });
  await action(page, 'Ocultar Urgencias').tap();
  await expect(alert).toContainText('tu sesión terminó');
  await expect(page.locator('#password')).toHaveCount(0);
  expect(await names(page)).toEqual(before);
  await alert.getByRole('button', { name: 'Recargar' }).tap();
  await expect(page.locator('#password')).toBeVisible();

  consoleErrors.length = 0; // htmx registra en consola cada fallo provocado arriba
});

test('botones de tamaño táctil, sin desbordar y accesibles', async ({ page }) => {
  await action(page, 'Destacar Urgencias').tap(); // "No destacar" es la etiqueta más larga
  await expect(action(page, 'No destacar Urgencias')).toBeVisible();
  const buttons = page.locator('#service-list button');
  expect(await buttons.count()).toBe(12);
  for (const button of await buttons.all()) {
    const box = await button.boundingBox();
    expect(box.height).toBeGreaterThanOrEqual(44);
    expect(box.width).toBeGreaterThanOrEqual(44);
    expect(box.x + box.width).toBeLessThanOrEqual(375 - 24);
  }
  expect(await page.evaluate(
    () => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
  const results = await new AxeBuilder({ page }).options({ preload: false })
    .withTags(['wcag2a', 'wcag2aa']).analyze();
  expect(results.violations).toEqual([]);
  if (process.env.SHOT) {
    await page.screenshot({ path: `${process.env.SHOT}/movil.png`, fullPage: true });
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.screenshot({ path: `${process.env.SHOT}/escritorio.png` });
  }
  await action(page, 'No destacar Urgencias').tap();
  await expect(action(page, 'Destacar Urgencias')).toBeVisible();
});
