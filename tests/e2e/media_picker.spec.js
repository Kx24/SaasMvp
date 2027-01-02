// BOLT-91 (MOD-01 3b-3): selector de medios (modal con la grilla del pool).
//
// Tenant `picker-e2e` (3 fotos activas + 1 inactiva, owner y viewer): lo siembra
// seed_e2e_tenants, aparte de `dash-e2e` porque media.spec.js borra medios allí.
// `media-vacio-e2e` (sin medios) cubre el estado vacío. Con la CSP real, fixtures.js
// falla ante cualquier error de consola.
const { test, expect } = require('./fixtures');

const PICKER = 'http://picker-e2e.localhost:8811';
const EMPTY = 'http://media-vacio-e2e.localhost:8811';
const OWNER = { username: 'owner-picker-e2e', password: 'e2e-only-owner-pass' };
const VIEWER = { username: 'viewer-picker-e2e', password: 'e2e-only-viewer-pass' };
const EMPTY_OWNER = { username: 'owner-vacio-e2e', password: 'e2e-only-owner-pass' };

async function login(page, origin, user) {
  await page.goto(`${origin}/auth/login/?next=/dashboard/sections/`);
  await page.fill('#username', user.username);
  await page.fill('#password', user.password);
  await Promise.all([
    page.waitForURL(/\/dashboard\/sections\/?$/),
    page.click('button[type="submit"]'),
  ]);
}

async function openAboutEditor(page) {
  await page.locator('a[href*="/dashboard/section/"][href$="/edit/"]').first().click();
  await page.waitForURL(/\/dashboard\/section\/\d+\/edit\/$/);
}

const openButton = (page) => page.getByRole('button', { name: 'Elegir de tus fotos' }).first();
const dialog = (page) => page.getByRole('dialog');

test.describe('selector de medios', () => {
  // El último test guarda una asignación: en serie y al final.
  test.describe.configure({ mode: 'serial' });

  test('selector: el botón abre el modal', async ({ page }) => {
    await login(page, PICKER, OWNER);
    await openAboutEditor(page);
    await expect(dialog(page)).toBeHidden();
    await openButton(page).click();
    await expect(dialog(page)).toBeVisible();
    await expect(dialog(page)).toHaveAttribute('aria-modal', 'true');
    const labelledBy = await dialog(page).getAttribute('aria-labelledby');
    await expect(page.locator(`#${labelledBy}`)).toHaveText(/Elegir imagen/);
    // Escape cierra y el foco vuelve al botón que lo abrió.
    await page.keyboard.press('Escape');
    await expect(dialog(page)).toBeHidden();
    await expect(openButton(page)).toBeFocused();
  });

  test('selector: Escape cierra aunque las fotos sigan cargando', async ({ page }) => {
    await login(page, PICKER, OWNER);
    await openAboutEditor(page);
    let release;
    const held = new Promise((resolve) => { release = resolve; });
    await page.route('**/dashboard/media/pool/*', async (route) => { await held; await route.continue(); });
    await openButton(page).click();
    await expect(dialog(page)).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(dialog(page)).toBeHidden();
    await expect(openButton(page)).toBeFocused();
    // Al terminar la carga, el foco no vuelve al modal cerrado.
    const loaded = page.waitForResponse(/\/dashboard\/media\/pool\//);
    release();
    await loaded;
    await expect(openButton(page)).toBeFocused();
  });

  test('selector: muestra la grilla del pool', async ({ page }) => {
    await login(page, PICKER, OWNER);
    await openAboutEditor(page);
    // Se retrasa la respuesta para ver el estado de carga (esqueleto + confirmar deshabilitado).
    await page.route('**/dashboard/media/pool/*', async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 600));
      await route.continue();
    });
    await openButton(page).click();
    await expect(dialog(page).locator('[data-picker-skeleton] li')).toHaveCount(8);
    await expect(page.getByRole('button', { name: 'Usar esta imagen' })).toBeDisabled();
    // 3 activas: la inactiva no se ofrece.
    const thumbs = dialog(page).locator('[data-picker-grid] button[aria-pressed]');
    await expect(thumbs).toHaveCount(3);
    await expect(thumbs.first()).toHaveAttribute('aria-pressed', 'false');
    await expect(page.getByRole('button', { name: 'Usar esta imagen' })).toBeDisabled();
    // El foco entró al diálogo y Tab no se escapa de él.
    for (let i = 0; i < 12; i += 1) {
      await page.keyboard.press('Tab');
      const inside = await page.evaluate(
        () => document.querySelector('[role="dialog"]').contains(document.activeElement));
      expect(inside).toBe(true);
    }
  });

  test('selector: pool vacío ofrece ir a Medios', async ({ page }) => {
    await login(page, EMPTY, EMPTY_OWNER);
    await openAboutEditor(page);
    await openButton(page).click();
    await expect(dialog(page).getByText('Aún no tienes imágenes en Medios')).toBeVisible();
    const link = page.getByRole('link', { name: 'Ir a Medios' });
    await expect(link).toHaveAttribute('href', '/dashboard/media/');
    await expect(page.getByRole('button', { name: 'Usar esta imagen' })).toBeDisabled();
  });

  test('selector: error de carga permite reintentar', async ({ page }) => {
    await login(page, PICKER, OWNER);
    await openAboutEditor(page);
    await page.route('**/dashboard/media/pool/*', (route) => route.fulfill({ status: 500, body: '{}' }));
    await openButton(page).click();
    await expect(dialog(page).getByText('No pudimos cargar tus imágenes')).toBeVisible();
    await page.unroute('**/dashboard/media/pool/*');
    await page.getByRole('button', { name: 'Reintentar' }).click();
    await expect(dialog(page).locator('[data-picker-grid] button[aria-pressed]')).toHaveCount(3);
    await expect(dialog(page).getByText('No pudimos cargar tus imágenes')).toBeHidden();
  });

  test('selector: elegir una imagen actualiza la vista previa', async ({ page }) => {
    await login(page, PICKER, OWNER);
    await openAboutEditor(page);
    await openButton(page).click();
    const thumbs = dialog(page).locator('[data-picker-grid] button[aria-pressed]');
    await expect(thumbs).toHaveCount(3);
    await thumbs.nth(1).click();
    await expect(thumbs.nth(1)).toHaveAttribute('aria-pressed', 'true');
    await expect(thumbs.nth(0)).toHaveAttribute('aria-pressed', 'false');
    const confirm = page.getByRole('button', { name: 'Usar esta imagen' });
    await expect(confirm).toBeEnabled();
    await confirm.click();
    await expect(dialog(page)).toBeHidden();
    await expect(page.getByText('Se guardará al pulsar Guardar').first()).toBeVisible();
    await expect(page.locator('[data-picker-preview] img').first()).toBeVisible();
    await expect(page.locator('input[name="image_media_id"]')).not.toHaveValue('');
  });

  test('selector: en 375 px el modal ocupa la pantalla con 3 columnas', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 800 });
    await login(page, PICKER, OWNER);
    await openAboutEditor(page);
    await openButton(page).click();
    await expect(dialog(page).locator('[data-picker-grid] button[aria-pressed]')).toHaveCount(3);
    const box = await dialog(page).boundingBox();
    expect(box.width).toBeGreaterThanOrEqual(374);
    expect(box.height).toBeGreaterThanOrEqual(799);
    const cols = await dialog(page).locator('[data-picker-grid]').evaluate(
      (el) => getComputedStyle(el).gridTemplateColumns.split(' ').length);
    expect(cols).toBe(3);
    // Los botones quedan visibles abajo sin scroll de página.
    await expect(page.getByRole('button', { name: 'Usar esta imagen' })).toBeInViewport();
  });

  test('selector: en escritorio el modal es centrado con 5 columnas', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await login(page, PICKER, OWNER);
    await openAboutEditor(page);
    await openButton(page).click();
    await expect(dialog(page).locator('[data-picker-grid] button[aria-pressed]')).toHaveCount(3);
    const box = await dialog(page).boundingBox();
    expect(box.width).toBeLessThanOrEqual(768);
    const cols = await dialog(page).locator('[data-picker-grid]').evaluate(
      (el) => getComputedStyle(el).gridTemplateColumns.split(' ').length);
    expect(cols).toBe(5);
  });

  test('selector: viewer no ve el selector', async ({ page }) => {
    await page.goto(`${PICKER}/auth/login/?next=/dashboard/sections/`);
    await page.fill('#username', VIEWER.username);
    await page.fill('#password', VIEWER.password);
    await Promise.all([
      page.waitForURL(/\/dashboard\/sections\/?$/),
      page.click('button[type="submit"]'),
    ]);
    await expect(page.getByRole('button', { name: 'Elegir de tus fotos' })).toHaveCount(0);
    const response = await page.goto(`${PICKER}/dashboard/media/pool/`);
    expect(response.status()).toBe(403);
  });

  test('selector: guardar asigna la imagen del pool', async ({ page }) => {
    await login(page, PICKER, OWNER);
    await openAboutEditor(page);
    await openButton(page).click();
    const thumbs = dialog(page).locator('[data-picker-grid] button[aria-pressed]');
    await expect(thumbs).toHaveCount(3);
    await thumbs.nth(0).click();
    await page.getByRole('button', { name: 'Usar esta imagen' }).click();
    await Promise.all([
      page.waitForURL(/\/dashboard\/sections\/?$/),
      page.getByRole('button', { name: 'Guardar cambios' }).click(),
    ]);
    await expect(page.getByText(/actualizada correctamente/)).toBeVisible();
    await openAboutEditor(page);
    await expect(page.locator('#current-image-thumb')).toHaveAttribute('src', /e2e-pick-/);
  });
});
