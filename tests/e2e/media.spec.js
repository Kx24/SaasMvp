// MOD-01 partes 2a y 2b: pantalla Medios del dashboard (grilla, vacío, borrado, permisos,
// subida múltiple con progreso y video por URL).
//
// Usa el tenant `dash-e2e` (2 fotos y 1 video de YouTube) y `media-vacio-e2e`
// (sin medios); usuarios y medios los crea seed_e2e_tenants. Con la CSP real
// (#TOOL-09), fixtures.js falla ante cualquier error de consola.
const { test, expect } = require('./fixtures');
const AxeBuilder = require('@axe-core/playwright').default;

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

  // ---------- MOD-01 3b-1: "Usada en…" (seed: la primera foto la usa "Quiénes somos") ----------
  test('medios: ficha sin uso no muestra "Usada en"', async ({ page }) => {
    await login(page, DASH, OWNER);
    const tiles = page.locator('main ul > li');
    const free = tiles.filter({ hasNotText: 'Usada en' });
    await expect(free).toHaveCount(2); // foto sin uso + video
    await expect(page.getByText('Usada en:')).toHaveCount(1);
  });

  test('medios: ficha en uso dice dónde se usa', async ({ page }) => {
    await login(page, DASH, OWNER);
    const line = page.getByText('Usada en: Sección «Quiénes somos»');
    await expect(line).toBeVisible();
    await expect(line).toHaveAttribute('title', 'Usada en: Sección «Quiénes somos»');
    for (const size of [{ width: 375, height: 800 }, { width: 1280, height: 800 }]) {
      await page.setViewportSize(size);
      await expect(line).toBeVisible();
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth > document.documentElement.clientWidth);
      expect(overflow, `scroll horizontal a ${size.width}px`).toBe(false);
    }
  });

  test('borrar en uso explica dónde', async ({ page }) => {
    await login(page, DASH, OWNER);
    const tiles = page.locator('main ul > li');
    const before = await tiles.count();
    const url = page.url();
    const button = tiles.filter({ hasText: 'Usada en' }).getByRole('button', { name: /Borrar/ });
    const alerts = [];
    page.on('dialog', (d) => { alerts.push(d.message()); d.dismiss(); });
    const sheet = page.getByRole('dialog', { name: 'Esta foto se está usando' });

    for (const size of [{ width: 375, height: 700 }, { width: 1280, height: 800 }]) {
      await page.setViewportSize(size);
      await expect(sheet).toBeHidden();
      await button.focus();
      await page.keyboard.press('Enter');
      await expect(sheet).toBeVisible();
      await expect(sheet.getByText('Sección «Quiénes somos»')).toBeVisible();
      const box = await sheet.boundingBox();
      if (size.width < 1024) {
        expect(Math.abs(box.y + box.height - size.height)).toBeLessThan(2); // hoja abajo
        expect(box.width).toBeGreaterThan(size.width - 2);
      } else {
        expect(Math.abs(box.y + box.height / 2 - size.height / 2)).toBeLessThan(2); // centrada
      }
      const inside = () => sheet.evaluate((el) => el.contains(document.activeElement));
      expect(await inside()).toBe(true);
      // Lo de atrás queda inerte: con Tab no se llega a la grilla ni al menú.
      for (let i = 0; i < 4; i += 1) {
        await page.keyboard.press('Tab');
        expect(await page.evaluate(() => {
          const a = document.activeElement;
          return a === document.body || !!a.closest('dialog');
        })).toBe(true);
      }
      const results = await new AxeBuilder({ page }).options({ preload: false })
        .withTags(['wcag2a', 'wcag2aa']).analyze();
      expect(results.violations.map((v) => v.id)).toEqual([]);
      await page.keyboard.press('Escape');
      await expect(sheet).toBeHidden();
      await expect(button).toBeFocused();
    }
    expect(alerts).toEqual([]); // sin confirm()
    expect(page.url()).toBe(url);
    await expect(tiles).toHaveCount(before);

    // Tocar fuera también cierra; "Cambiar" lleva a la pantalla de esa sección.
    await button.click({ force: true });
    await page.mouse.click(5, 5);
    await expect(sheet).toBeHidden();
    await button.click({ force: true });
    await sheet.getByRole('link', { name: /Cambiar/ }).click();
    await expect(page).toHaveURL(/\/dashboard\/section\/\d+\/edit\/$/);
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

  // ---------- MOD-01 parte 2b: uploader (todo sin red) ----------
  // Dentro del describe en serie: el borrado de arriba cambia los datos del mismo tenant.
const PNG_1X1 = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==',
  'base64');
const CORS = { 'access-control-allow-origin': '*' };
const json = (route, status, body, headers = {}) => route.fulfill({
  status, contentType: 'application/json', headers, body: JSON.stringify(body),
});
const photo = (name, type = 'image/png', size = 0) => ({
  name, mimeType: type, buffer: size ? Buffer.alloc(size) : PNG_1X1,
});
const png = (route) => route.fulfill({ status: 200, contentType: 'image/png', body: PNG_1X1 });

// Abre Medios como owner fijando data-remaining ('' = sin tope) para no depender del
// plan sembrado. Se parchea en cuanto el parser inserta el contenedor, antes de que
// Alpine (defer) lo inicialice; la respuesta y su CSP real no se tocan.
async function openMedia(page, remaining) {
  if (remaining !== undefined) {
    await page.addInitScript((value) => {
      new MutationObserver((_, observer) => {
        const el = document.getElementById('media-uploader');
        if (el) {
          el.dataset.remaining = value;
          observer.disconnect();
        }
      }).observe(document, { childList: true, subtree: true });
    }, String(remaining));
  }
  await login(page, DASH, OWNER);
  // Con la página ya parseada (y Alpine listo) los conteos de la grilla son confiables.
  await expect(page.locator('#media-uploader [role=tablist]')).toBeVisible();
  await page.waitForLoadState('load');
}

// Simula firma, Cloudinary, confirmar y miniaturas. `state` expone contadores.
async function mockUploads(page, opts = {}) {
  const state = { signs: 0, batches: 0, maxBatch: 0, uploads: 0, confirms: 0, inFlight: 0, maxInFlight: 0 };
  await page.route('**/dashboard/media/firma/', (route) => {
    state.signs += 1;
    return json(route, 200, {
      signature: 'sig', timestamp: 1, api_key: 'key', cloud_name: 'demo',
      folder: 'tenants/dash-e2e/media', public_id: `id${state.signs}`,
      allowed_formats: 'jpg,jpeg,png,webp,heic',
      upload_url: 'https://api.cloudinary.com/v1_1/demo/image/upload',
    });
  });
  await page.route('**/dashboard/media/firma-lote/', (route) => {
    const count = parseInt(new URLSearchParams(route.request().postData() || '').get('count'), 10);
    state.batches += 1;
    state.maxBatch = Math.max(state.maxBatch, count);
    if (opts.maxSigns !== undefined && state.signs >= opts.maxSigns) {
      return json(route, 403, { error: 'Llegaste al tope de tu plan.' });
    }
    const signatures = [];
    for (let i = 0; i < count; i += 1) {
      state.signs += 1;
      signatures.push({
        signature: 'sig', timestamp: Math.floor(Date.now() / 1000), api_key: 'key', cloud_name: 'demo',
        folder: 'tenants/dash-e2e/media', public_id: `id${state.signs}`,
        allowed_formats: 'jpg,jpeg,png,webp,heic',
        upload_url: 'https://api.cloudinary.com/v1_1/demo/image/upload',
      });
    }
    return json(route, 200, { signatures });
  });
  await page.route('https://api.cloudinary.com/**', async (route) => {
    if (route.request().method() === 'OPTIONS') {
      return route.fulfill({ status: 204, headers: { ...CORS, 'access-control-allow-headers': '*' } });
    }
    state.uploads += 1;
    state.inFlight += 1;
    state.maxInFlight = Math.max(state.maxInFlight, state.inFlight);
    await new Promise((r) => setTimeout(r, 400));
    state.inFlight -= 1;
    return json(route, 200, { public_id: `tenants/dash-e2e/media/id${state.uploads}` }, CORS);
  });
  await page.route('**/dashboard/media/confirmar/', (route) => {
    state.confirms += 1;
    if (opts.failConfirm && opts.failConfirm(state.confirms)) {
      return json(route, 400, { error: 'No se encontró el archivo subido.' });
    }
    return json(route, 201, {
      id: 1000 + state.confirms, kind: 'image',
      thumbnail_url: `https://res.cloudinary.com/demo/image/upload/n${state.confirms}.png`,
    });
  });
  await page.route('https://res.cloudinary.com/**', png);
  return state;
}

test.describe('uploader de medios', () => {
  // El uploader mandaba X-CSRFToken vacío (this.$el era el input, no la raíz) y Django
  // respondía 403. Los mocks de arriba no lo veían: aquí se mira la cabecera y un 403 real.
  test('firma y confirmar viajan con el token', async ({ page }) => {
    await openMedia(page, '');
    await mockUploads(page);
    const tokens = [];
    page.on('request', (req) => {
      if (/\/dashboard\/media\/(firma-lote|confirmar)\/$/.test(req.url())) {
        tokens.push(req.headers()['x-csrftoken'] || '');
      }
    });
    await page.locator('#media-uploader input[type=file]').setInputFiles([photo('uno.png')]);
    await expect(page.getByText('1 foto subida').first()).toBeVisible();
    expect(tokens).toHaveLength(2);
    tokens.forEach((token) => expect(token).not.toBe(''));
  });

  test('un 403 sin motivo no se muestra como falta de cupo', async ({ page }) => {
    await openMedia(page, '');
    await page.route('**/dashboard/media/firma-lote/', (route) => route.fulfill({
      status: 403, contentType: 'text/html', body: '<h1>Forbidden</h1>',
    }));
    await page.locator('#media-uploader input[type=file]').setInputFiles([photo('uno.png')]);
    await expect(page.getByText('Recarga la página.')).toBeVisible();
    await expect(page.getByText('Sin cupo en tu plan')).toHaveCount(0);
  });

  // Usa el video ya sembrado: el alta es idempotente y no altera la grilla que otros tests
  // cuentan en paralelo.
  test('video por URL pasa el CSRF del servidor real', async ({ page }) => {
    await openMedia(page, '');
    await page.route('https://img.youtube.com/**', png);
    await page.getByRole('tab', { name: 'Video por URL' }).click();
    await page.locator('#media-video-url').fill('https://www.youtube.com/watch?v=dQw4w9WgXcQ');
    const [response] = await Promise.all([
      page.waitForResponse('**/dashboard/media/embed/'),
      page.getByRole('button', { name: 'Agregar' }).click(),
    ]);
    expect([200, 201]).toContain(response.status());
  });

  test('uploader muestra el cupo restante', async ({ page }) => {
    await openMedia(page, 3);
    const uploader = page.locator('#media-uploader');
    await expect(uploader.getByText('Te quedan 3')).toBeVisible();
    await expect(uploader.getByText(/máx\. 10 MB por foto/)).toBeVisible();
    await expect(uploader.getByRole('tab', { name: 'Fotos' })).toHaveAttribute('aria-selected', 'true');
    await expect(uploader.getByRole('tab', { name: 'Video por URL' })).toBeVisible();
    await expect(uploader.getByRole('button', { name: /Elegir fotos/ })).toBeVisible();
  });

  test('uploader sin cupo queda deshabilitado', async ({ page }) => {
    await openMedia(page, 0);
    const uploader = page.locator('#media-uploader');
    await expect(uploader.getByText('Llegaste al tope de tu plan. Borra una foto para subir otra.')).toBeVisible();
    await expect(uploader.getByRole('button', { name: /Elegir fotos/ })).toBeHidden();
  });

  test('subida múltiple muestra progreso y termina', async ({ page }) => {
    const state = await mockUploads(page);
    await openMedia(page, '');
    const tiles = page.locator('#media-grid > li');
    const before = await tiles.count();
    await page.locator('#media-uploader input[type=file]').setInputFiles(
      [1, 2, 3, 4, 5].map((n) => photo(`foto-${n}.png`)));

    const bar = page.locator('#media-uploader [role=progressbar]').first();
    await expect(bar).toBeVisible();
    await expect(bar).toHaveAttribute('aria-valuenow', /\d+/);
    await expect(page.getByText(/Subiendo \d+ %/).first()).toBeVisible();
    await expect(page.getByText('5 fotos subidas').first()).toBeVisible();
    await expect(tiles).toHaveCount(before + 5);
    await expect(page.locator('#media-counter')).toHaveText('7 de 100 fotos');
    await expect(page.locator('#media-uploader').getByText('Lista', { exact: true })).toHaveCount(5);
    expect(state.maxInFlight).toBeLessThanOrEqual(3);
    expect(state.signs).toBe(5);
  });

  test('tanda mayor al cupo sube hasta el cupo', async ({ page }) => {
    const state = await mockUploads(page);
    await openMedia(page, 3);
    const tiles = page.locator('#media-grid > li');
    const before = await tiles.count();
    await page.locator('#media-uploader input[type=file]').setInputFiles(
      [1, 2, 3, 4, 5, 6, 7, 8].map((n) => photo(`foto-${n}.png`)));
    await expect(page.getByText('3 subidas, 5 sin cupo').first()).toBeVisible();
    await expect(page.locator('#media-uploader').getByText('Sin cupo en tu plan', { exact: true })).toHaveCount(5);
    await expect(tiles).toHaveCount(before + 3);
    expect(state.signs).toBe(3);
  });

  test('subida de una tanda mayor a 30 no se corta', async ({ page }) => {
    const state = await mockUploads(page);
    await openMedia(page, '');
    const tiles = page.locator('#media-grid > li');
    const before = await tiles.count();
    await page.locator('#media-uploader input[type=file]').setInputFiles(
      Array.from({ length: 35 }, (_, n) => photo(`foto-${n + 1}.png`)));
    await expect(page.getByText('35 fotos subidas').first()).toBeVisible({ timeout: 30000 });
    await expect(tiles).toHaveCount(before + 35);
    await expect(page.locator('#media-uploader').getByText('Demasiados intentos')).toHaveCount(0);
    expect(state.signs).toBe(35);
    expect(state.batches).toBeLessThanOrEqual(3);
    expect(state.maxBatch).toBeLessThanOrEqual(20);
  });

  test('error de un archivo no detiene la tanda y permite reintentar', async ({ page }) => {
    const state = await mockUploads(page, { failConfirm: (n) => n === 1 });
    await openMedia(page, '');
    const tiles = page.locator('#media-grid > li');
    const before = await tiles.count();
    await page.locator('#media-uploader input[type=file]').setInputFiles([
      photo('enorme.jpg', 'image/jpeg', 10 * 1024 * 1024 + 1),
      photo('animada.gif', 'image/gif'),
      photo('a.png'), photo('b.png'), photo('c.png'),
    ]);
    const uploader = page.locator('#media-uploader');
    await expect(uploader.getByText('Supera 10 MB')).toBeVisible();
    await expect(uploader.getByText('Formato no permitido')).toBeVisible();
    await expect(uploader.getByText('No se encontró el archivo subido.')).toBeVisible();
    await expect(uploader.getByText('Lista', { exact: true })).toHaveCount(2);
    await expect(tiles).toHaveCount(before + 2);
    expect(state.signs).toBe(3); // las dos inválidas no pidieron firma

    const retry = uploader.getByRole('button', { name: 'Reintentar' });
    await expect(retry).toHaveCount(1);
    await retry.click();
    await expect(uploader.getByText('Lista', { exact: true })).toHaveCount(3);
    await expect(tiles).toHaveCount(before + 3);
  });

  test('agregar video por URL lo suma a la grilla', async ({ page }) => {
    let status = 201;
    await page.route('**/dashboard/media/embed/', async (route) => {
      await new Promise((r) => setTimeout(r, 400));
      return json(route, status, {
        id: 2001, kind: 'embed', embed_url: 'https://www.youtube.com/embed/abc',
        thumbnail_url: 'https://res.cloudinary.com/demo/image/upload/yt.png',
      });
    });
    await page.route('https://res.cloudinary.com/**', png);
    await openMedia(page);
    const tiles = page.locator('#media-grid > li');
    const before = await tiles.count();
    const uploader = page.locator('#media-uploader');
    await uploader.getByRole('tab', { name: 'Video por URL' }).click();
    const field = uploader.getByLabel('Pega el enlace de YouTube o Vimeo');
    await field.fill('https://youtu.be/abc');
    await uploader.getByRole('button', { name: 'Agregar' }).click();
    await expect(uploader.getByRole('button', { name: 'Agregando…' })).toBeDisabled();
    await expect(uploader.getByText('Video agregado')).toBeVisible();
    await expect(tiles).toHaveCount(before + 1);
    await expect(tiles.first().getByText('Video', { exact: true })).toBeVisible();
    await expect(field).toHaveValue('');

    status = 200;
    await field.fill('https://youtu.be/abc');
    await uploader.getByRole('button', { name: 'Agregar' }).click();
    await expect(uploader.getByText('Ese video ya estaba en tus medios')).toBeVisible();
    await expect(tiles).toHaveCount(before + 1);
  });

  test('video con URL inválida muestra el error', async ({ page }) => {
    await page.route('**/dashboard/media/embed/', (route) =>
      json(route, 400, { error: 'Ese enlace no es de YouTube ni de Vimeo.' }));
    await openMedia(page);
    const uploader = page.locator('#media-uploader');
    await uploader.getByRole('tab', { name: 'Video por URL' }).click();
    const field = uploader.getByLabel('Pega el enlace de YouTube o Vimeo');
    await field.fill('https://ejemplo.com/video');
    await uploader.getByRole('button', { name: 'Agregar' }).click();
    await expect(uploader.getByText('Ese enlace no es de YouTube ni de Vimeo.')).toBeVisible();
    await expect(field).toHaveValue('https://ejemplo.com/video');
    await expect(field).toBeFocused();
    await expect(field).toHaveAttribute('aria-describedby', 'media-video-error');
  });

  test('pestañas se cambian con las flechas', async ({ page }) => {
    await openMedia(page);
    await page.getByRole('tab', { name: 'Fotos' }).focus();
    await page.keyboard.press('ArrowRight');
    const video = page.getByRole('tab', { name: 'Video por URL' });
    await expect(video).toHaveAttribute('aria-selected', 'true');
    await expect(video).toBeFocused();
  });
});
});
