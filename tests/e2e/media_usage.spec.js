// DASH-11: quitar una foto de donde se usa, desde el aviso de Publicar, hasta poder borrarla.
//
// Tenant `servicios-e2e`: una foto usada en "Contáctanos" y en el servicio "Urgencias". El borrado
// final no se confirma (llamaría a Cloudinary).
const { test, expect } = require('./fixtures');
const AxeBuilder = require('@axe-core/playwright').default;

const ORIGIN = 'http://servicios-e2e.localhost:8811';

test.use({ viewport: { width: 375, height: 700 }, hasTouch: true });

test('quitar la foto de cada lugar y llegar a borrarla', async ({ page, consoleErrors }) => {
  await page.goto(`${ORIGIN}/auth/login/?next=/dashboard/media/`);
  await page.fill('#username', 'owner-servicios-e2e');
  await page.fill('#password', 'e2e-only-owner-pass');
  await Promise.all([
    page.waitForURL(/\/dashboard\/media\/$/),
    page.click('button[type="submit"]'),
  ]);
  const trash = page.getByRole('button', { name: 'Borrar foto', exact: true }).first();
  const inUse = page.getByRole('dialog', { name: 'Esta foto se está usando' });
  const free = page.getByRole('dialog', { name: 'Esta foto ya no se usa' });
  const quitar = (name) => inUse.getByRole('button', { name: `Quitar ${name}` });

  // Si falla, la hoja se cierra para que el aviso se vea y se pueda tocar.
  await trash.tap();
  await page.route('**/quitar/', (route) => route.abort());
  await quitar('Servicio «Urgencias»').tap();
  await expect(inUse).toBeHidden();
  await expect(page.getByRole('alert')).toContainText('revisa tu conexión');
  await page.getByRole('button', { name: 'Cerrar aviso' }).tap();
  await page.unroute('**/quitar/');
  consoleErrors.length = 0; // htmx registra en consola el fallo provocado

  await trash.tap();
  for (const control of await inUse.locator('li a, li button').all()) {
    expect((await control.boundingBox()).height).toBeGreaterThanOrEqual(44);
  }
  if (process.env.SHOT) await page.screenshot({ path: `${process.env.SHOT}/en-uso.png` });
  await quitar('Servicio «Urgencias»').tap();
  await expect(quitar('Servicio «Urgencias»')).toHaveCount(0);
  await expect(inUse).toBeVisible();
  await quitar('Sección «Contáctanos»').tap();

  await expect(free).toBeVisible();
  await expect(free.getByRole('button', { name: 'Borrar foto' })).toBeVisible();
  const results = await new AxeBuilder({ page }).options({ preload: false })
    .withTags(['wcag2a', 'wcag2aa']).analyze();
  expect(results.violations.map((v) => v.id)).toEqual([]);
  if (process.env.SHOT) await page.screenshot({ path: `${process.env.SHOT}/libre.png` });
  await free.getByRole('button', { name: 'Conservar' }).tap();
  await expect(free).toBeHidden();
  await expect(trash).toBeFocused();

  // Quedó guardado: ya no dice dónde se usa.
  await page.reload();
  await expect(trash).toBeVisible();
  await expect(page.locator('#media-grid')).not.toContainText('Usada en');
});
