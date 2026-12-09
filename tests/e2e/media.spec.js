// MOD-01 parte 2a: pantalla Medios del dashboard (grilla, vacío, borrado, permisos).
//
// Usa el tenant `dash-e2e` (2 fotos y 1 video de YouTube) y `media-vacio-e2e`
// (sin medios); usuarios y medios los crea seed_e2e_tenants. Con la CSP real
// (#TOOL-09), fixtures.js falla ante cualquier error de consola.
const { test, expect } = require('./fixtures');

const DASH = 'http://dash-e2e.localhost:8811';
const EMPTY = 'http://media-vacio-e2e.localhost:8811';
const OWNER = { username: 'owner-e2e', password: 'e2e-only-owner-pass' };
const VIEWER = { username: 'viewer-e2e', password: 'e2e-only-viewer-pass' };
const EMPTY_OWNER = { username: 'owner-vacio-e2e', password: 'e2e-only-owner-pass' };

async function login(page, origin, user) {
  await page.goto(`${origin}/auth/login/?next=/dashboard/media/`);
  await page.fill('#username', user.username);
  await page.fill('#password', user.password);
  await Promise.all([
    page.waitForURL(/\/dashboard\/media\/?$/),
    page.click('button[type="submit"]'),
  ]);
}

test.describe('medios', () => {
  // El borrado cambia los datos del tenant: en serie y al final.
  test.describe.configure({ mode: 'serial' });

  test('medios vacío muestra el estado vacío', async ({ page }) => {
    await login(page, EMPTY, EMPTY_OWNER);
    await expect(page.getByText('Todavía no tienes medios')).toBeVisible();
    await expect(page.getByText('Las fotos que subas aparecerán aquí')).toBeVisible();
    await expect(page.locator('#media-uploader')).toHaveCount(1);
  });

  test('medios lista fotos y videos', async ({ page }) => {
    await login(page, DASH, OWNER);
    const tiles = page.locator('main ul > li');
    await expect(tiles).toHaveCount(3);
    await expect(page.getByText('Video', { exact: true })).toBeVisible();
    await expect(page.locator('img[src*="img.youtube.com"]')).toHaveCount(1);
  });

  test('viewer ve medios sin borrar', async ({ page }) => {
    await login(page, DASH, VIEWER);
    await expect(page.locator('main ul > li').first()).toBeVisible();
    await expect(page.getByRole('button', { name: /Borrar/ })).toHaveCount(0);
    await expect(page.locator('#media-uploader')).toHaveCount(0);
  });

  test('borrar un medio pide confirmación y lo quita', async ({ page }) => {
    await login(page, DASH, OWNER);
    const tiles = page.locator('main ul > li');
    const before = await tiles.count();
    // El video de YouTube no toca Cloudinary: el borrado funciona sin red.
    const video = tiles.filter({ hasText: 'Video' }).first();
    const dialogs = [];
    page.on('dialog', (d) => { dialogs.push(d.message()); d.accept(); });
    await video.getByRole('button', { name: /Borrar/ }).click({ force: true });
    await expect(page.getByText('Medio borrado.')).toBeVisible();
    await expect(tiles).toHaveCount(before - 1);
    expect(dialogs).toEqual(['¿Borrar este medio? No se puede deshacer.']);
  });
});
