// #DS-03: accesibilidad AA (WCAG 2.1 A + AA) -- argumento comercial real
// con colegios/municipalidades (uno de los públicos de Rancho Cachimba).
//
// Corre axe-core contra las páginas reales servidas por Django (mismo
// servidor E2E de #TOOL-01, no un mock) para los 2 temas que existen en
// develop (servelec, andesscale) más el login (compartido por todos los
// tenants). ranchocachimba no existe en esta branch (ver smoke.spec.js).
const { test, expect } = require('./fixtures');
const AxeBuilder = require('@axe-core/playwright').default;

const PORT = 8811;

const PAGES = [
  { name: 'servelec home', host: 'servelec-e2e.localhost', path: '/' },
  { name: 'andesscale home', host: 'andesscale.localhost', path: '/' },
  { name: 'andesscale tema real (TOOL-09)', host: 'andesscale-e2e.localhost', path: '/' },
  { name: 'solicitud de derechos (LEY-02)', host: 'servelec-e2e.localhost', path: '/privacidad/solicitud/' },
  { name: 'login (compartido)', host: 'servelec-e2e.localhost', path: '/auth/login/' },
];

// preload: false (#TOOL-09): con la CSP real, axe descarga por fetch las hojas
// cross-origin (Google Fonts) para su regla css-orientation-lock y connect-src lo
// bloquea. Es tráfico de la herramienta, no de la página: se apaga esa precarga.
for (const target of PAGES) {
  test(`a11y: ${target.name} sin violaciones WCAG2A/AA`, async ({ page }) => {
    await page.goto(`http://${target.host}:${PORT}${target.path}`);
    // Varios temas usan .fade-up (opacity 0->1, 0.6s) en casi toda sección;
    // sin esperar, axe mide el contraste a mitad de la transición y reporta
    // decenas de falsos positivos que no existen en la página asentada.
    await page.waitForTimeout(1000);
    // Bajo carga el timeout fijo no alcanza (animation-delay + 0.6s): espera a
    // que terminen todas las animaciones CSS finitas antes de medir.
    await page.evaluate(() => Promise.all(
      document.getAnimations()
        .filter((a) => Number.isFinite(a.effect.getComputedTiming().endTime))
        .map((a) => a.finished.catch(() => null)),
    ));

    const results = await new AxeBuilder({ page })
      .options({ preload: false }) // antes de withTags: options() reemplaza runOnly
      .withTags(['wcag2a', 'wcag2aa'])
      .analyze();

    const summary = results.violations.map((v) => ({
      id: v.id,
      impact: v.impact,
      help: v.help,
      nodes: v.nodes.length,
      targets: v.nodes.slice(0, 3).map((n) => n.target.join(' ')),
    }));

    expect(summary, JSON.stringify(summary, null, 2)).toEqual([]);
  });
}

// BOLT-91: pantallas del dashboard con selector de medios (Secciones, Servicios, Portada),
// también con el modal abierto. Tenant `picker-e2e` (lo siembra seed_e2e_tenants).
const PICKER_ORIGIN = 'http://picker-e2e.localhost:' + PORT;

async function pickerLogin(page) {
  await page.goto(PICKER_ORIGIN + '/auth/login/?next=/dashboard/');
  await page.fill('#username', 'owner-picker-e2e');
  await page.fill('#password', 'e2e-only-owner-pass');
  await Promise.all([
    page.waitForURL(/\/dashboard\/?$/),
    page.click('button[type="submit"]'),
  ]);
}

async function pickerAxe(page) {
  await page.waitForTimeout(1000);
  const results = await new AxeBuilder({ page })
    .options({ preload: false })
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

const PICKER_SCREENS = [
  { name: 'editar sección', path: '/dashboard/sections/', link: 'a[href*="/dashboard/section/"][href$="/edit/"]' },
  { name: 'editar servicio', path: '/dashboard/sections/', link: 'a[href*="/dashboard/service/"][href$="/edit/"]' },
  { name: 'portada', path: '/dashboard/portada/', link: null },
];

for (const screen of PICKER_SCREENS) {
  test(`a11y: ${screen.name} con selector de medios sin violaciones WCAG2A/AA`, async ({ page }) => {
    await pickerLogin(page);
    await page.goto(PICKER_ORIGIN + screen.path);
    if (screen.link) {
      await page.locator(screen.link).first().click();
      await page.waitForURL(/\/edit\/$/);
    }
    await expect(page.getByRole('button', { name: 'Elegir de tus fotos' }).first()).toBeVisible();
    let summary = await pickerAxe(page);
    expect(summary, JSON.stringify(summary, null, 2)).toEqual([]);

    // Con el modal abierto y la grilla cargada.
    await page.getByRole('button', { name: 'Elegir de tus fotos' }).first().click();
    await expect(
      page.getByRole('dialog').locator('[data-picker-grid] button[aria-pressed]')).toHaveCount(3);
    summary = await pickerAxe(page);
    expect(summary, JSON.stringify(summary, null, 2)).toEqual([]);
  });
}
