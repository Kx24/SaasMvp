// PERF-04: la malla animada de andesscale no debe competir con quien escribe.
// Cada cuadro empieza con clearRect: contarlo mide si la malla está dibujando.
const { test, expect } = require('./fixtures');

test.use({
  baseURL: 'http://andesscale-e2e.localhost:8811',
  viewport: { width: 390, height: 844 },
});

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    window.malla = { globalCanvas: 0, heroCanvas: 0, strokes: 0 };
    const proto = CanvasRenderingContext2D.prototype;
    const { clearRect, stroke } = proto;
    proto.clearRect = function (...args) { window.malla[this.canvas.id] += 1; return clearRect.apply(this, args); };
    proto.stroke = function (...args) { window.malla.strokes += 1; return stroke.apply(this, args); };
  });
});

const frames = (page, id) => page.evaluate((key) => window.malla[key], id);
async function framesDuring(page, id, ms = 600) {
  const before = await frames(page, id);
  await page.waitForTimeout(ms);
  return (await frames(page, id)) - before;
}

test('el login no carga la malla', async ({ page }) => {
  const scripts = [];
  page.on('request', (r) => { if (/\/js\/clients\//.test(r.url())) scripts.push(r.url()); });
  await page.goto('/auth/login/');
  await expect(page.locator('#username')).toBeVisible();
  await expect(page.locator('canvas')).toHaveCount(0);
  expect(scripts).toEqual([]);
});

test('la home la anima, con pocos trazos por cuadro', async ({ page }) => {
  await page.goto('/');
  await expect.poll(() => frames(page, 'heroCanvas')).toBeGreaterThan(5);
  expect(await framesDuring(page, 'globalCanvas')).toBeGreaterThan(5);
  // Antes: un trazo por línea (~290 por cuadro a este ancho).
  const perFrame = await page.evaluate(() => window.malla.strokes / (window.malla.globalCanvas + window.malla.heroCanvas));
  expect(perFrame).toBeLessThan(120);
});

test('se detiene al escribir y sigue al salir del campo', async ({ page }) => {
  await page.goto('/');
  await page.locator('#contacto').getByText('Consulta general', { exact: false }).click();
  await expect(page.locator('#ms-name')).toBeVisible(); // focus() no hace nada si sigue oculto
  await page.locator('#ms-name').focus();
  expect(await framesDuring(page, 'globalCanvas')).toBeLessThanOrEqual(1);
  await page.locator('#ms-name').blur();
  expect(await framesDuring(page, 'globalCanvas')).toBeGreaterThan(5);
});

test('la del hero se detiene cuando no se ve', async ({ page }) => {
  await page.goto('/');
  await expect.poll(() => frames(page, 'heroCanvas')).toBeGreaterThan(5);
  await page.locator('#contacto').scrollIntoViewIfNeeded();
  await expect.poll(() => framesDuring(page, 'heroCanvas', 300)).toBe(0);
});

test('con "reducir movimiento" se dibuja quieta', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/');
  await expect.poll(() => frames(page, 'globalCanvas')).toBeGreaterThan(0);
  await page.waitForTimeout(300);
  expect(await framesDuring(page, 'globalCanvas')).toBe(0);
});
