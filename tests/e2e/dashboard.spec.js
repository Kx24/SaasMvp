// DASH-05: el dashboard con login real contra el servidor E2E (#TOOL-01).
//
// Usuario `owner-e2e` del tenant `dash-e2e`: lo crea seed_e2e_tenants (solo con
// DEBUG=True, contraseña de desarrollo). Cubre: login, que las pantallas del
// menú carguen sin errores de consola (con la CSP real, #TOOL-09) y a11y (mismas reglas que a11y.spec.js)
// en el inicio y en Secciones.
const { test, expect } = require('./fixtures');
const AxeBuilder = require('@axe-core/playwright').default;

const ORIGIN = 'http://dash-e2e.localhost:8811';
const OWNER = { username: 'owner-e2e', password: 'e2e-only-owner-pass' };

async function login(page) {
  // `next` explícito: no depende del destino por defecto del login.
  await page.goto(`${ORIGIN}/auth/login/?next=/dashboard/`);
  await page.fill('#username', OWNER.username);
  await page.fill('#password', OWNER.password);
  await Promise.all([
    page.waitForURL(/\/dashboard\/?$/),
    page.click('button[type="submit"]'),
  ]);
}

async function axeSummary(page) {
  await page.waitForTimeout(1000);
  const results = await new AxeBuilder({ page })
    .options({ preload: false }) // ver a11y.spec.js (#TOOL-09)
    .withTags(['wcag2a', 'wcag2aa'])
    .analyze();
  return results.violations.map((v) => ({
    id: v.id,
    impact: v.impact,
    help: v.help,
    nodes: v.nodes.length,
    targets: v.nodes.slice(0, 3).map((n) => n.target.join(' ')),
  }));
}

test.describe('dashboard', () => {
  test('login con credenciales malas no entra', async ({ page }) => {
    await page.goto(`${ORIGIN}/auth/login/`);
    await page.fill('#username', OWNER.username);
    await page.fill('#password', 'incorrecta');
    await page.click('button[type="submit"]');
    await expect(page).not.toHaveURL(/\/dashboard/);
  });

  // PERF-01: sin `next`, el dueño entra directo a su panel.
  test('login sin next entra directo al dashboard', async ({ page }) => {
    await page.goto(`${ORIGIN}/auth/login/`);
    await page.fill('#username', OWNER.username);
    await page.fill('#password', OWNER.password);
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL(/\/dashboard\/$/);
  });

  // Los errores de consola los vigila el fixture automático (fixtures.js, #TOOL-09).
  test('las pantallas del menú cargan sin errores de consola', async ({ page }) => {
    await login(page);

    const links = await page.locator('aside nav a.nav-item').evaluateAll((els) =>
      els.map((a) => ({ label: a.textContent.trim(), href: a.getAttribute('href') })));
    const labels = links.map((l) => l.label);
    // DASH-01: Inicio, Publicar, Mensajes, Mi sitio (Portada, Secciones) y Ajustes (Marca).
    for (const expected of ['Inicio', 'Publicar', 'Mensajes', 'Portada', 'Secciones', 'Marca']) {
      expect(labels.some((l) => l.startsWith(expected)), `falta ${expected} en ${labels}`).toBe(true);
    }

    for (const link of links) {
      const response = await page.goto(`${ORIGIN}${link.href}`);
      expect(response.status(), `${link.label} (${link.href})`).toBe(200);
      await expect(page.locator('main')).toBeVisible();
    }
  });

  // CONS-15: la vista previa usa URL.createObjectURL (blob:). Con la CSP real,
  // si img-src no permite blob: el navegador la bloquea y fixtures.js falla
  // por el "Refused to load the image" de la consola.
  test('galería: la vista previa de la imagen elegida se muestra', async ({ page }) => {
    await login(page);
    await page.goto(`${ORIGIN}/dashboard/gallery/`);
    const png = Buffer.from(
      'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==',
      'base64');
    await page.locator('input[type="file"][name="image"]').setInputFiles(
      { name: 'preview.png', mimeType: 'image/png', buffer: png });
    const preview = page.locator('img[src^="blob:"]');
    await expect(preview).toBeVisible();
    await expect.poll(() => preview.evaluate((img) => img.naturalWidth)).toBeGreaterThan(0);
  });

  test('el contador de mensajes sin leer aparece en el menú', async ({ page }) => {
    await login(page);
    await expect(page.locator('aside nav a[href="/dashboard/contacts/"] .badge-primary')).toBeVisible();
  });

  test('a11y: inicio del dashboard sin violaciones WCAG2A/AA', async ({ page }) => {
    await login(page);
    const summary = await axeSummary(page);
    expect(summary, JSON.stringify(summary, null, 2)).toEqual([]);
  });

  test('a11y: pantalla de secciones sin violaciones WCAG2A/AA', async ({ page }) => {
    await login(page);
    await page.goto(`${ORIGIN}/dashboard/sections/`);
    const summary = await axeSummary(page);
    expect(summary, JSON.stringify(summary, null, 2)).toEqual([]);
  });

  test('a11y: mensajes y marca sin violaciones WCAG2A/AA', async ({ page }) => {
    await login(page);
    for (const path of ['/dashboard/contacts/', '/dashboard/branding/']) {
      await page.goto(`${ORIGIN}${path}`);
      const summary = await axeSummary(page);
      expect(summary, `${path} ${JSON.stringify(summary, null, 2)}`).toEqual([]);
    }
  });

  // DASH-10: sin scroll horizontal en móvil.
  for (const [name, path] of [['inicio', '/dashboard/'], ['mensajes', '/dashboard/contacts/']]) {
    test(`${name} sin scroll horizontal a 375 px`, async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 812 });
      await login(page);
      await page.goto(`${ORIGIN}${path}`);
      const width = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(width).toBeLessThanOrEqual(375);
    });
  }

  test('a11y: marca sin violaciones WCAG2A/AA', async ({ page }) => {
    await login(page);
    await page.goto(`${ORIGIN}/dashboard/branding/`);
    const summary = await axeSummary(page);
    expect(summary, JSON.stringify(summary, null, 2)).toEqual([]);
  });

  test('a11y: pantalla de medios sin violaciones WCAG2A/AA', async ({ page }) => {
    await login(page);
    await page.goto(`${ORIGIN}/dashboard/media/`);
    const summary = await axeSummary(page);
    expect(summary, JSON.stringify(summary, null, 2)).toEqual([]);
  });
});
