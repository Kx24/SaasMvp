// DASH-01: navegación del dashboard por tareas (grupos generados desde el registro de módulos).
//
// Tenant `dash-e2e`: owner `owner-e2e`, viewer `viewer-e2e`, un mensaje sin leer y sin logo
// (por eso Inicio muestra "Qué sigue"). Los errores de consola los vigila fixtures.js.
const { test, expect } = require('./fixtures');

const ORIGIN = 'http://dash-e2e.localhost:8811';
const OWNER = { username: 'owner-e2e', password: 'e2e-only-owner-pass' };
const VIEWER = { username: 'viewer-e2e', password: 'e2e-only-viewer-pass' };

async function login(page, creds = OWNER) {
  await page.goto(`${ORIGIN}/auth/login/?next=/dashboard/`);
  await page.fill('#username', creds.username);
  await page.fill('#password', creds.password);
  await Promise.all([
    page.waitForURL(/\/dashboard\/?$/),
    page.click('button[type="submit"]'),
  ]);
}

test.describe('dashboard: navegación por tareas', () => {
  test('menú agrupado por tareas', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await login(page);
    const nav = page.locator('aside nav');
    for (const label of ['Inicio', 'Publicar', 'Mensajes']) {
      await expect(nav.getByRole('link', { name: new RegExp(`^${label}`) })).toBeVisible();
    }
    const miSitio = nav.locator('[aria-labelledby="menu-group-mi_sitio"]');
    await expect(nav.locator('#menu-group-mi_sitio')).toHaveText('Mi sitio');
    await expect(miSitio.getByRole('link')).toHaveText(['Portada', 'Secciones']);
    const ajustes = nav.locator('[aria-labelledby="menu-group-ajustes"]');
    await expect(nav.locator('#menu-group-ajustes')).toHaveText('Ajustes');
    await expect(ajustes.getByRole('link')).toHaveText(['Marca']);
    await expect(nav.locator('a[aria-current="page"]')).toHaveCount(1);
    await expect(page.locator('h1')).toHaveCount(1);
  });

  test('viewer ve solo sus grupos', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await login(page, VIEWER);
    const nav = page.locator('aside nav');
    await expect(nav.getByRole('link', { name: 'Inicio' })).toBeVisible();
    await expect(nav.getByRole('link', { name: 'Publicar' })).toBeVisible();
    await expect(nav.getByRole('link', { name: /^Mensajes/ })).toHaveCount(0);
    await expect(nav.locator('#menu-group-mi_sitio')).toHaveCount(0);
    await expect(nav.locator('#menu-group-ajustes')).toHaveCount(0);
  });

  test('editar una sección marca Secciones', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await login(page);
    await page.goto(`${ORIGIN}/dashboard/sections/`);
    await page.locator('main a[href^="/dashboard/section/"][href$="/edit/"]').first().click();
    await expect(page).toHaveURL(/\/dashboard\/section\/\d+\/edit\//);
    const active = page.locator('aside nav a[aria-current="page"]');
    await expect(active).toHaveCount(1);
    await expect(active).toHaveText(/Secciones/);
  });

  test('inicio muestra qué sigue', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await login(page);
    const block = page.locator('section[aria-labelledby="next-steps-title"]');
    await expect(block.getByRole('heading', { name: 'Qué sigue' })).toBeVisible();
    const items = block.locator('li');
    expect(await items.count()).toBeGreaterThanOrEqual(1);
    expect(await items.count()).toBeLessThanOrEqual(3);
    await expect(block).toContainText('Sube tu logo');
    await expect(block.getByRole('link', { name: 'Ir' }).first()).toBeVisible();
  });

  test('móvil muestra el título de la pantalla', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 700 });
    await login(page);
    await expect(page.locator('#bottom-nav')).toBeVisible();
    await expect(page.locator('h1')).toBeVisible();
    await page.goto(`${ORIGIN}/dashboard/media/`);
    await expect(page.locator('h1')).toHaveText('Publicar');
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth);
    expect(overflow).toBe(false);
  });

  test('móvil navega con la barra inferior', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 700 });
    await login(page);
    const bar = page.locator('#bottom-nav');
    await expect(bar).toBeVisible();
    await expect(page.locator('aside')).toBeHidden();
    await expect(bar.locator('a[aria-current="page"]')).toHaveText(/Inicio/);
    for (const label of ['Inicio', 'Publicar', 'Mensajes']) {
      await expect(bar.getByRole('link', { name: new RegExp(label) }).first()).toBeVisible();
    }
    for (const el of await bar.locator('a, summary').all()) {
      if (!(await el.isVisible())) continue;
      const box = await el.boundingBox();
      expect(box.height).toBeGreaterThanOrEqual(48);
      expect(box.width).toBeGreaterThanOrEqual(48);
    }
    await bar.getByRole('link', { name: /Publicar/ }).click();
    await expect(page).toHaveURL(/\/dashboard\/media\//);
    await expect(bar.locator('a[aria-current="page"]')).toHaveText(/Publicar/);
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth);
    expect(overflow).toBe(false);
  });

  test('Más muestra el resto', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 700 });
    await login(page);
    const bar = page.locator('#bottom-nav');
    await bar.locator('summary').click();
    const more = page.locator('#bottom-more');
    for (const label of ['Portada', 'Secciones', 'Marca', 'Ver sitio', 'Cerrar sesión']) {
      await expect(more.getByRole('link', { name: label })).toBeVisible();
    }
    await page.keyboard.press('Escape');
    await expect(more).toBeHidden();
    await bar.locator('summary').click();
    await expect(more).toBeVisible();
    await page.mouse.click(180, 100);
    await expect(more).toBeHidden();
  });

  test('Más abierto no tapa la barra y queda marcado en sus pantallas', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 700 });
    await login(page);
    await page.goto(`${ORIGIN}/dashboard/portada/`);
    // El header fijo no cubre el título.
    const header = await page.locator('body > header').boundingBox();
    const title = await page.locator('main > div').first().boundingBox();
    expect(title.y).toBeGreaterThanOrEqual(header.y + header.height - 1);
    const summary = page.locator('#bottom-nav summary');
    const inactive = await page.locator('#bottom-nav > div > a').first()
      .evaluate((el) => getComputedStyle(el).color);
    expect(await summary.evaluate((el) => getComputedStyle(el).color)).not.toBe(inactive);
    // Tocar dos veces el mismo punto abre y cierra; no llega a "Cerrar sesión".
    const box = await summary.boundingBox();
    const [x, y] = [box.x + box.width / 2, box.y + box.height / 2];
    await page.mouse.click(x, y);
    await expect(page.locator('#bottom-more')).toBeVisible();
    await page.mouse.click(x, y);
    await expect(page.locator('#bottom-more')).toBeHidden();
    await expect(page).toHaveURL(/\/dashboard\/portada\//);
  });

  test('la barra funciona sin scripts externos', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 700 });
    await page.route(/cdn\.jsdelivr\.net|unpkg\.com/, (route) => route.abort());
    await login(page);
    await page.locator('#bottom-nav summary').click();
    const portada = page.locator('#bottom-more').getByRole('link', { name: 'Portada' });
    await expect(portada).toBeVisible();
    await portada.click();
    await expect(page).toHaveURL(/\/dashboard\/portada\//);
  });

  test('viewer ve su barra', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 700 });
    await login(page, VIEWER);
    const bar = page.locator('#bottom-nav');
    await expect(bar.getByRole('link', { name: 'Inicio' })).toBeVisible();
    await expect(bar.getByRole('link', { name: 'Publicar' })).toBeVisible();
    await expect(bar.getByRole('link', { name: /Mensajes/ })).toHaveCount(0);
    await bar.locator('summary').click();
    const more = page.locator('#bottom-more');
    await expect(more.getByRole('link', { name: 'Portada' })).toHaveCount(0);
    await expect(more.getByRole('link', { name: 'Cerrar sesión' })).toBeVisible();
  });

  test('en escritorio no hay barra inferior', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await login(page);
    await expect(page.locator('#bottom-nav')).toBeHidden();
    await expect(page.locator('aside nav')).toBeVisible();
  });
});
