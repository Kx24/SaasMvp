// UX-01: menú móvil de andesscale (navbar_stripe). <details> nativo: tiene que
// abrir sin esperar a Alpine, que viene de un CDN.
const { test, expect } = require('./fixtures');
const AxeBuilder = require('@axe-core/playwright').default;

test.use({
  baseURL: 'http://andesscale-e2e.localhost:8811',
  viewport: { width: 375, height: 812 },
});

const toggle = (page) => page.locator('#mobile-nav > summary');
const menu = (page) => page.locator('#mobile-menu');

test('abre y cierra con Alpine bloqueado', async ({ page }) => {
  await page.route(/cdn\.jsdelivr\.net/, (route) => route.abort());
  await page.goto('/');
  await expect(menu(page)).toBeHidden();
  await toggle(page).click();
  await expect(menu(page)).toBeVisible();
  await toggle(page).click();
  await expect(menu(page)).toBeHidden();
});

test('muestra las secciones y la cuenta, sin "Empezar ahora"', async ({ page }) => {
  await page.goto('/');
  await toggle(page).click();
  await expect(menu(page).getByRole('link')).toHaveText(
    ['Servicios', 'Nosotros', 'Contacto', 'Iniciar sesión']);
  await expect(menu(page).getByText('Cuenta', { exact: true })).toBeVisible();
});

test('cierra con Escape, tocando fuera y al elegir una sección', async ({ page }) => {
  await page.goto('/');
  await toggle(page).click();
  await page.keyboard.press('Escape');
  await expect(menu(page)).toBeHidden();
  await expect(toggle(page)).toBeFocused();

  await toggle(page).click();
  await page.mouse.click(180, 780); // página oscurecida, bajo el panel
  await expect(menu(page)).toBeHidden();

  await toggle(page).click();
  await menu(page).getByRole('link', { name: 'Contacto' }).click();
  await expect(menu(page)).toBeHidden();
  await expect(page).toHaveURL(/#contacto$/);
});

test('Iniciar sesión muestra carga al tocarlo y se limpia al volver', async ({ page }) => {
  await page.goto('/');
  await toggle(page).click();
  const link = menu(page).getByRole('link', { name: 'Iniciar sesión' });
  // Primer toque sin navegar: Playwright no puede mirar una página que se está yendo.
  await page.evaluate(() => document.addEventListener('click', (e) => e.preventDefault(), { once: true }));
  await link.click();
  await expect(link).toHaveAttribute('aria-busy', 'true');
  await expect(link.locator('.animate-spin')).toBeVisible();
  await link.click();
  await expect(page).toHaveURL(/\/auth\/login\/$/);

  await toggle(page).click();
  await expect(menu(page).locator('a[aria-current="page"]')).toHaveText('Iniciar sesión');

  await page.goBack();
  await expect(menu(page)).toBeHidden();
  await expect(page.locator('#mobile-menu [aria-busy]')).toHaveCount(0);
});

for (const width of [320, 375, 430]) {
  test(`a ${width}px: cabe, zonas de toque de 44px y sin fallos de accesibilidad`, async ({ page }) => {
    await page.setViewportSize({ width, height: 700 });
    await page.goto('/');
    await toggle(page).click();
    await page.waitForTimeout(400); // fin de las transiciones antes de medir contraste
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    for (const target of [toggle(page), ...await menu(page).getByRole('link').all()]) {
      const box = await target.boundingBox();
      expect(box.height).toBeGreaterThanOrEqual(44);
      expect(box.width).toBeGreaterThanOrEqual(44);
    }
    const results = await new AxeBuilder({ page })
      .include('nav')
      .options({ preload: false })
      .withTags(['wcag2a', 'wcag2aa'])
      .analyze();
    expect(results.violations.map((v) => [v.id, v.nodes.map((n) => n.target.join(' '))])).toEqual([]);
  });
}

test('en escritorio no aparece y se mantiene "Empezar ahora"', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto('/');
  await expect(toggle(page)).toBeHidden();
  await expect(page.locator('nav').first().getByRole('link', { name: 'Empezar ahora' })).toBeVisible();
});
