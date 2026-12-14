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
    await expect(page.getByRole('button', { name: 'Abrir menú' })).toBeVisible();
    await expect(page.locator('h1')).toBeVisible();
    await page.goto(`${ORIGIN}/dashboard/media/`);
    await expect(page.locator('h1')).toHaveText('Publicar');
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth);
    expect(overflow).toBe(false);
  });

  test('el menú móvil se abre y se cierra con teclado', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 700 });
    await login(page);
    const button = page.getByRole('button', { name: 'Abrir menú' });
    await button.click();
    const aside = page.locator('#dashboard-sidebar');
    await expect(aside.getByRole('link', { name: 'Publicar' })).toBeInViewport();
    await expect(button).toHaveAttribute('aria-expanded', 'true');
    await page.keyboard.press('Escape');
    await expect(button).toHaveAttribute('aria-expanded', 'false');
    await expect(button).toBeFocused();
    // El fondo también lo cierra.
    await button.click();
    await expect(button).toHaveAttribute('aria-expanded', 'true');
    await expect(aside.getByRole('link', { name: 'Publicar' })).toBeInViewport();
    await page.mouse.click(360, 400);
    await expect(button).toHaveAttribute('aria-expanded', 'false');
    await expect(button).toBeFocused();
  });
});
