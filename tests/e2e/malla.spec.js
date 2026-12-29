// PERF-05: la malla de andesscale es un fondo quieto y nada ocupa el hilo principal
// con la página quieta. Un celular lento lo necesita para responder a los toques.
const { test, expect } = require('./fixtures');

test.use({
  baseURL: 'http://andesscale-e2e.localhost:8811',
  viewport: { width: 390, height: 844 },
});

// Solo transform y opacity se animan sin volver a pintar en el hilo principal.
const endlessAnimations = (page) => page.evaluate(() => document.getAnimations()
  .filter((a) => a.effect.getComputedTiming().iterations === Infinity)
  .map((a) => ({
    name: a.animationName,
    props: [...new Set(a.effect.getKeyframes().flatMap(Object.keys))]
      .filter((k) => !['offset', 'computedOffset', 'easing', 'composite'].includes(k)),
  })));

test('la home no dibuja por JavaScript ni repinta estando quieta', async ({ page }) => {
  await page.addInitScript(() => {
    window.frames_ = 0;
    const raf = window.requestAnimationFrame;
    window.requestAnimationFrame = (cb) => { window.frames_ += 1; return raf.call(window, cb); };
  });
  await page.goto('/');
  await expect(page.locator('[data-mesh]').first()).toBeVisible();
  await expect(page.locator('canvas')).toHaveCount(0);
  await page.waitForTimeout(800);
  const before = await page.evaluate(() => window.frames_);
  await page.waitForTimeout(600);
  expect(await page.evaluate(() => window.frames_) - before).toBe(0);

  const running = await endlessAnimations(page);
  expect(running.map((a) => a.name)).toContain('mesh-pulse');
  const repaint = running.filter((a) => a.props.some((p) => !['transform', 'opacity'].includes(p)));
  expect(repaint).toEqual([]);
});

for (const width of [390, 1440]) {
  test(`el pulso sale del logo y no ensancha la página (${width} px)`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto('/');
    const gap = await page.evaluate(() => {
      const center = (el) => {
        const r = el.getBoundingClientRect();
        return [r.left + r.width / 2, r.top + r.height / 2];
      };
      const [x, y] = center(document.querySelector('[data-mesh-pulse]'));
      const [lx, ly] = center(document.getElementById('logo-principal'));
      return Math.hypot(x - lx, y - ly);
    });
    expect(gap).toBeLessThan(12);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBe(0);
  });
}

test('el login no lleva malla', async ({ page }) => {
  await page.goto('/auth/login/');
  await expect(page.locator('#username')).toBeVisible();
  await expect(page.locator('[data-mesh], [data-mesh-pulse], canvas')).toHaveCount(0);
});

test('con "reducir movimiento" el pulso no se repite', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/');
  await expect(page.locator('[data-mesh]').first()).toBeVisible();
  expect(await endlessAnimations(page)).toEqual([]);
});
