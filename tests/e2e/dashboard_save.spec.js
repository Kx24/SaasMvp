// DASH-12b: guardar a mano, "Guardando…" y aviso de cambios sin guardar en el celular.
//
// Sobre `picker-e2e`. Ningún test guarda de verdad: el POST se corta con una respuesta simulada.
const { test, expect } = require('./fixtures');
const AxeBuilder = require('@axe-core/playwright').default;

const ORIGIN = 'http://picker-e2e.localhost:8811';
const SERVICE = 'main a[href*="/dashboard/service/"][href$="/edit/"]';
const SECTION = 'main a[href*="/dashboard/section/"][href$="/edit/"]';

test.use({ viewport: { width: 375, height: 700 }, hasTouch: true });

const save = (page) => page.locator('[data-save-bar] button[type="submit"]');
const unsaved = (page) => page.locator('[data-save-status]');
const leave = (page) => page.getByRole('dialog', { name: '¿Salir sin guardar?' });

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/auth/login/?next=/dashboard/sections/`);
  await page.fill('#username', 'owner-picker-e2e');
  await page.fill('#password', 'e2e-only-owner-pass');
  await Promise.all([
    page.waitForURL(/\/dashboard\/sections\/$/),
    page.click('button[type="submit"]'),
  ]);
});

async function openService(page) {
  await page.locator(SERVICE).first().tap();
  await expect(page.locator('input[name="name"]')).toBeVisible();
}

test('guardar se ve sin desplazarse en todas las pantallas de edición', async ({ page }) => {
  const paths = [
    await page.locator(SERVICE).first().getAttribute('href'),
    await page.locator(SECTION).first().getAttribute('href'),
    '/dashboard/service/create/', '/dashboard/branding/'];
  for (const path of paths) {
    await page.goto(`${ORIGIN}${path}`);
    await expect(save(page), path).toBeInViewport({ ratio: 1 });
    const button = await save(page).boundingBox();
    const nav = await page.locator('#bottom-nav').boundingBox();
    expect(button.height, path).toBeGreaterThanOrEqual(44);
    expect(button.y + button.height, path).toBeLessThanOrEqual(nav.y);
    expect(await page.evaluate(
      () => document.documentElement.scrollWidth <= document.documentElement.clientWidth), path).toBe(true);
    const results = await new AxeBuilder({ page }).options({ preload: false })
      .withTags(['wcag2a', 'wcag2aa']).analyze();
    expect(results.violations, path).toEqual([]);
  }
});

test('los campos no provocan zoom y los colores de Marca caben', async ({ page }) => {
  for (const path of ['/dashboard/branding/', '/dashboard/portada/']) {
    await page.goto(`${ORIGIN}${path}`);
    const small = await page.locator('main input, main textarea, main select').evaluateAll((els) => els
      .filter((e) => !['hidden', 'file', 'checkbox', 'color'].includes(e.type))
      .filter((e) => parseFloat(getComputedStyle(e).fontSize) < 16).map((e) => e.name));
    expect(small, path).toEqual([]);
  }
  await page.goto(`${ORIGIN}/dashboard/branding/`);
  const card = await page.locator('fieldset').first().locator('xpath=..').boundingBox();
  for (const id of ['primary', 'secondary', 'accent']) {
    const picker = await page.locator(`#${id}-color`).boundingBox();
    const text = await page.locator(`#${id}-color-text`).boundingBox();
    expect(picker.width, id).toBeGreaterThanOrEqual(40);
    expect(text.x, id).toBeGreaterThanOrEqual(picker.x + picker.width);
    expect(text.x + text.width, id).toBeLessThanOrEqual(card.x + card.width + 1);
  }
});

test('avisa al salir con cambios y deja seguir editando', async ({ page }) => {
  await openService(page);
  await expect(unsaved(page)).toBeHidden();
  await page.fill('input[name="name"]', 'Otro nombre');
  await expect(unsaved(page)).toBeVisible();

  await page.locator('#bottom-nav').getByText('Mensajes').tap();
  await expect(leave(page)).toBeVisible();
  await page.getByRole('button', { name: 'Seguir editando' }).tap();
  await expect(leave(page)).toBeHidden();
  await expect(page.locator('input[name="name"]')).toHaveValue('Otro nombre');

  await page.locator('#bottom-nav').getByText('Mensajes').tap();
  await page.getByRole('button', { name: 'Salir sin guardar' }).tap();
  await expect(page).toHaveURL(/\/dashboard\/contacts\/$/);
});

test('sin cambios, o si se deshacen, se sale sin aviso', async ({ page }) => {
  await openService(page);
  const name = page.locator('input[name="name"]');
  const original = await name.inputValue();
  await name.fill('Otro nombre');
  await name.fill(original);
  await expect(unsaved(page)).toBeHidden();
  await page.locator('[data-save-bar]').getByRole('link', { name: 'Cancelar' }).tap();
  await expect(page).toHaveURL(/\/dashboard\/sections\/$/);
});

test('elegir una foto de Medios cuenta como cambio', async ({ page }) => {
  await openService(page);
  await page.getByRole('button', { name: 'Elegir de tus fotos' }).first().tap();
  await page.locator('[data-picker-grid] button[aria-pressed]').first().tap();
  await page.getByRole('button', { name: 'Usar esta imagen' }).tap();
  await expect(unsaved(page)).toBeVisible();
});

test('al guardar muestra "Guardando…" y no se puede enviar dos veces', async ({ page }) => {
  await openService(page);
  let posts = 0;
  let release;
  const wait = new Promise((resolve) => { release = resolve; });
  await page.route('**/dashboard/service/*/edit/', async (route) => {
    if (route.request().method() !== 'POST') return route.continue();
    posts += 1;
    await wait;
    return route.fulfill({ status: 200, contentType: 'text/html', body: '<html lang="es"><title>ok</title><p>guardado</p></html>' });
  });
  await page.fill('input[name="name"]', 'Nombre nuevo');
  // Se lee en el mismo paso: con la navegación pendiente Playwright ya no ve la página.
  const state = await save(page).evaluate((button) => {
    button.click();
    button.click();
    return { text: button.textContent.trim(), disabled: button.disabled };
  });
  expect(state).toEqual({ text: 'Guardando…', disabled: true });
  release();
  await expect(page.getByText('guardado')).toBeVisible();
  expect(posts).toBe(1);
});
