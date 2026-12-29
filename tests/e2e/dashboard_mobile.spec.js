// DASH-02b: Publicar e Inicio en 375 px (grilla tipo Instagram, subida visible, Inicio compacto).
//
// Tenants sembrados: `picker-e2e` (3 fotos; en `dash-e2e` media.spec.js borra medios en
// paralelo), `media-vacio-e2e` (sin medios) y `dash-e2e` para Inicio. La subida
// se simula sin red, igual que media.spec.js. fixtures.js vigila los errores de consola.
const { test, expect } = require('./fixtures');
const AxeBuilder = require('@axe-core/playwright').default;

const DASH = 'http://dash-e2e.localhost:8811';
const EMPTY = 'http://media-vacio-e2e.localhost:8811';
const OWNER = { username: 'owner-e2e', password: 'e2e-only-owner-pass' };
const EMPTY_OWNER = { username: 'owner-vacio-e2e', password: 'e2e-only-owner-pass' };
const PICKER = 'http://picker-e2e.localhost:8811';
const PICKER_OWNER = { username: 'owner-picker-e2e', password: 'e2e-only-owner-pass' };
const VIEWPORT = { width: 375, height: 700 };

const PNG_1X1 = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==',
  'base64');
const CORS = { 'access-control-allow-origin': '*' };
const json = (route, status, body, headers = {}) => route.fulfill({
  status, contentType: 'application/json', headers, body: JSON.stringify(body),
});

async function login(page, origin, user, next) {
  await page.goto(`${origin}/auth/login/?next=${next}`);
  await page.fill('#username', user.username);
  await page.fill('#password', user.password);
  await Promise.all([
    page.waitForURL(new RegExp(`${next}?$`)),
    page.click('button[type="submit"]'),
  ]);
}

const noHorizontalScroll = (page) => page.evaluate(
  () => document.documentElement.scrollWidth <= document.documentElement.clientWidth);

test.describe('dashboard móvil (375 px)', () => {
  test.beforeEach(async ({ page }) => {
    await page.setViewportSize(VIEWPORT);
  });

  test('publicar en 375 px', async ({ page }) => {
    await login(page, PICKER, PICKER_OWNER, '/dashboard/media/');
    const button = page.getByRole('button', { name: /Elegir fotos/ });
    await expect(button).toBeInViewport({ ratio: 1 });
    const box = await button.boundingBox();
    expect(box.height).toBeGreaterThanOrEqual(44);

    const tiles = page.locator('#media-grid > li');
    await expect(tiles).toHaveCount(3);
    const boxes = [];
    for (let i = 0; i < 3; i += 1) boxes.push(await tiles.nth(i).boundingBox());
    // 3 columnas: las tres fichas comparten fila y son cuadradas.
    expect(Math.abs(boxes[0].y - boxes[2].y)).toBeLessThan(1);
    boxes.forEach((b) => expect(Math.abs(b.width - b.height)).toBeLessThan(1));
    expect(boxes[0].width).toBeLessThan(135);

    // El contador cabe en una línea.
    const counter = await page.locator('#media-counter').boundingBox();
    expect(counter.height).toBeLessThan(40);
    expect(await noHorizontalScroll(page)).toBe(true);

    // Objetivo táctil de borrar: 44 px.
    const del = await tiles.first().getByRole('button', { name: /Borrar/ }).boundingBox();
    expect(del.width).toBeGreaterThanOrEqual(44);
    expect(del.height).toBeGreaterThanOrEqual(44);

    const results = await new AxeBuilder({ page }).options({ preload: false })
      .withTags(['wcag2a', 'wcag2aa']).analyze();
    expect(results.violations).toEqual([]);
  });

  test('publicar vacío en 375 px', async ({ page }) => {
    await login(page, EMPTY, EMPTY_OWNER, '/dashboard/media/');
    await expect(page.getByText('Todavía no tienes medios')).toBeVisible();
    await expect(page.getByRole('button', { name: /Elegir fotos/ })).toBeVisible();
    await expect(page.locator('table')).toHaveCount(0);
    await expect(page.locator('#media-grid > li')).toHaveCount(0);
    expect(await noHorizontalScroll(page)).toBe(true);
  });

  test('publicar subida múltiple muestra progreso sin salirse de pantalla', async ({ page }) => {
    await page.route('**/dashboard/media/firma-lote/', (route) => {
      const count = parseInt(new URLSearchParams(route.request().postData() || '').get('count'), 10);
      const signatures = Array.from({ length: count }, (_, i) => ({
        signature: 'sig', timestamp: Math.floor(Date.now() / 1000), api_key: 'key', cloud_name: 'demo',
        folder: 'tenants/picker-e2e/media', public_id: `m${i}`,
        allowed_formats: 'jpg,jpeg,png,webp,heic',
        upload_url: 'https://api.cloudinary.com/v1_1/demo/image/upload',
      }));
      return json(route, 200, { signatures });
    });
    await page.route('https://api.cloudinary.com/**', async (route) => {
      if (route.request().method() === 'OPTIONS') {
        return route.fulfill({ status: 204, headers: { ...CORS, 'access-control-allow-headers': '*' } });
      }
      await new Promise((r) => setTimeout(r, 600));
      return json(route, 200, { public_id: 'tenants/picker-e2e/media/x' }, CORS);
    });
    let confirms = 0;
    await page.route('**/dashboard/media/confirmar/', (route) => {
      confirms += 1;
      return json(route, 201, {
        id: 3000 + confirms, kind: 'image',
        thumbnail_url: `https://res.cloudinary.com/demo/image/upload/m${confirms}.png`,
      });
    });
    await page.route('https://res.cloudinary.com/**', (route) =>
      route.fulfill({ status: 200, contentType: 'image/png', body: PNG_1X1 }));

    await login(page, PICKER, PICKER_OWNER, '/dashboard/media/');
    await expect(page.locator('#media-uploader [role=tablist]')).toBeVisible();
    await page.locator('#media-uploader input[type=file]').setInputFiles(
      Array.from({ length: 12 }, (_, n) => ({ name: `f${n}.png`, mimeType: 'image/png', buffer: PNG_1X1 })));

    const bar = page.locator('#media-uploader [role=progressbar]').first();
    await expect(bar).toBeVisible();
    // El progreso se ve entero, por encima de la barra inferior.
    await expect(bar).toBeInViewport({ ratio: 1 });
    const nav = await page.locator('#bottom-nav').boundingBox();
    const progress = await bar.boundingBox();
    expect(progress.y + progress.height).toBeLessThan(nav.y);
    // Una tanda larga no empuja la grilla: la cola tiene tope y scroll propio.
    // La cola queda debajo de la barra superior fija y dentro del ancho de pantalla.
    const header = await page.locator('header').first().boundingBox();
    const queue = await page.locator('#media-uploader ol').boundingBox();
    expect(queue.y).toBeGreaterThanOrEqual(header.y + header.height);
    expect(queue.height).toBeLessThanOrEqual(260);
    expect(queue.x + queue.width).toBeLessThanOrEqual(VIEWPORT.width);
    expect(await noHorizontalScroll(page)).toBe(true);
    await expect(page.getByText('12 fotos subidas').first()).toBeVisible();
    await expect(page.locator('#media-grid > li')).toHaveCount(15);
    // Las que terminaron ya están en la grilla: no se repiten en la cola.
    await expect(page.locator('#media-uploader ol > li:visible')).toHaveCount(0);
  });

  test('inicio compacto en 375 px', async ({ page }) => {
    await login(page, DASH, OWNER, '/dashboard/');
    const next = page.locator('section[aria-labelledby="next-steps-title"]');
    await expect(next).toBeVisible();
    await expect(next).toBeInViewport();

    const stats = page.locator('[data-section="stats"] > div');
    await expect(stats).toHaveCount(4);
    const a = await stats.nth(0).boundingBox();
    const b = await stats.nth(1).boundingBox();
    const c = await stats.nth(2).boundingBox();
    expect(Math.abs(a.y - b.y)).toBeLessThan(1); // 2 columnas
    expect(c.y).toBeGreaterThan(a.y);

    // DASH-12d: lo más usado, a un toque y sin bajar.
    for (const name of ['Publicar una foto', 'Agregar un servicio', /^Ver mensajes/]) {
      const link = page.locator('[data-section="shortcuts"]').getByRole('link', { name });
      await expect(link).toBeInViewport({ ratio: 1 });
      expect((await link.boundingBox()).height).toBeGreaterThanOrEqual(44);
    }
    await expect(page.getByRole('heading', { name: 'Información del sitio' })).toBeHidden();
    expect(await noHorizontalScroll(page)).toBe(true);

    const results = await new AxeBuilder({ page }).options({ preload: false })
      .withTags(['wcag2a', 'wcag2aa']).analyze();
    expect(results.violations).toEqual([]);
  });

  test('inicio en escritorio conserva accesos rápidos e información', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await login(page, DASH, OWNER, '/dashboard/');
    await expect(page.getByRole('heading', { name: 'Accesos rápidos' })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Información del sitio' })).toBeVisible();
    const stats = page.locator('[data-section="stats"] > div');
    const a = await stats.nth(0).boundingBox();
    const d = await stats.nth(3).boundingBox();
    expect(Math.abs(a.y - d.y)).toBeLessThan(1); // 4 columnas
  });
});
