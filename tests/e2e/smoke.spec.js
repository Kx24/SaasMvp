// #TOOL-01: smoke E2E multi-tenant.
//
// Cubre los 3 tenants que pide el kanban -- home 200, hero visible,
// navbar/footer, y el mecanismo de contacto real de cada uno (difiere
// por tema, no es el mismo formulario en los 3):
//   - andesscale: formulario multi-step (fetch/AJAX, components/contact_multistep.html)
//   - servelec:   formulario simple (POST clásico, partials/contact_form.html)
//   - ranchocachimba: sin formulario todavía (#RC-07) -- el contacto es WhatsApp
//
// Toda la suite corre con la CSP de producción y falla ante errores de
// consola (fixtures.js, #TOOL-09).
//
// Cada tenant navega directo a su propio subdominio *.localhost (resuelve
// a 127.0.0.1 por RFC 6761, sin tocar /etc/hosts) para que
// TenantMiddleware lo resuelva contra db_e2e.sqlite3 (sembrada por
// apps/tenants/management/commands/seed_e2e_tenants.py). Un override del
// header Host (extraHTTPHeaders) no funciona: Chromium lo rechaza con
// ERR_INVALID_ARGUMENT.
const { test, expect } = require('./fixtures');
const fs = require('fs');
const path = require('path');

const PORT = 8811;

const ALL_TENANTS = [
  { slug: 'andesscale', host: 'andesscale.localhost', contactFlow: 'multistep' },
  // TOOL-09: tema real de andesscale.com (el slug `andesscale` usa themes/default).
  { slug: 'andesscale-e2e', host: 'andesscale-e2e.localhost', contactFlow: 'multistep', alpineUi: true },
  { slug: 'servelec-e2e', host: 'servelec-e2e.localhost', contactFlow: 'simple' },
  { slug: 'ranchocachimba-e2e', host: 'ranchocachimba-e2e.localhost', contactFlow: 'whatsapp' },
];

// En develop todavía no existe templates/ranchocachimba/ (esa branch no
// tiene el trabajo de Rancho Cachimba, en pausa aparte). seed_e2e_tenants
// igual crea el Client -- render_tenant_template cae al fallback genérico
// (templates/landing/home.html), que no tiene ni el layout ni el
// WhatsApp de RC, así que el smoke de ese tenant no aplica todavía acá.
// Se salta con un motivo explícito, no un test en rojo permanente; en
// cuanto RC se mergee a esta branch, el chequeo de filesystem lo vuelve
// a incluir solo.
const RANCHOCACHIMBA_THEME_EXISTS = fs.existsSync(
  path.join(__dirname, '../../templates/ranchocachimba')
);

const TENANTS = ALL_TENANTS.filter(
  (t) => t.slug !== 'ranchocachimba-e2e' || RANCHOCACHIMBA_THEME_EXISTS
);

for (const tenant of TENANTS) {
  test.describe(`smoke: ${tenant.slug}`, () => {
    test.use({
      baseURL: `http://${tenant.host}:${PORT}`,
    });

    test('home responde 200 y muestra hero, navbar y footer', async ({ page }) => {
      const response = await page.goto('/');

      expect(response.status()).toBe(200);
      await expect(page.locator('#hero')).toBeVisible();
      await expect(page.locator('nav').first()).toBeVisible();
      await expect(page.locator('footer')).toBeVisible();
    });

    if (tenant.contactFlow === 'simple') {
      test('formulario de contacto envía (POST clásico, servelec/themes-default)', async ({ page }) => {
        await page.goto('/');

        const section = page.locator('#contacto');
        await section.locator('input[name="name"]').fill('Playwright E2E');
        await section.locator('input[name="email"]').fill('e2e@playwright.test');
        await section.locator('textarea[name="message"]').fill(
          'Mensaje de prueba enviado por la suite Playwright de #TOOL-01.'
        );

        await section.locator('input[name="accept_privacy"]').check();

        await Promise.all([
          page.waitForURL('**/'),
          section.locator('button[type="submit"]').click(),
        ]);

        // Post/Redirect/Get clásico: vuelve a home con un mensaje flash.
        expect(new URL(page.url()).pathname).toBe('/');
      });
    }

    if (tenant.contactFlow === 'simple') {
      // COMP-03: la validacion HTML5 (consentimiento required) bloquea el
      // envio; el boton no debe quedar deshabilitado en "Enviando...".
      test('enviar sin consentimiento deja el boton habilitado (COMP-03)', async ({ page }) => {
        await page.goto('/');

        const section = page.locator('#contacto');
        await section.locator('input[name="name"]').fill('Playwright E2E');
        await section.locator('input[name="email"]').fill('e2e@playwright.test');
        await section.locator('textarea[name="message"]').fill('Mensaje de prueba COMP-03.');

        const button = section.locator('button[type="submit"]');
        await button.click();

        await expect(button).toBeEnabled();
        await expect(button.getByText('Enviando...')).toBeHidden();
        expect(new URL(page.url()).pathname).toBe('/');
      });
    }

    if (tenant.contactFlow === 'multistep') {
      test('formulario multi-step envía (fetch/AJAX, andesscale)', async ({ page }) => {
        await page.goto('/');

        const section = page.locator('#contacto');
        await section.getByText('Consulta general', { exact: false }).click();

        await section.locator('#ms-name').fill('Playwright E2E');
        await section.locator('#ms-email').fill('e2e@playwright.test');
        await section.getByRole('button', { name: 'Continuar' }).click();

        await section.locator('#ms-message').fill(
          'Mensaje de prueba enviado por la suite Playwright de #TOOL-01.'
        );

        await section.locator('input[name="accept_privacy"]').check();

        const [response] = await Promise.all([
          page.waitForResponse((res) => res.url().includes('/contact/submit/')),
          section.getByRole('button', { name: 'Enviar mensaje' }).click(),
        ]);

        expect(response.status()).toBe(200);
        await expect(section.getByText('¡Listo!')).toBeVisible();
      });
    }

    if (tenant.alpineUi) {
      // TOOL-09: los tres síntomas de CONS-14 (Alpine muerto por la CSP).
      test('menú móvil cerrado al cargar, abre y cierra con Escape', async ({ page }) => {
        await page.setViewportSize({ width: 375, height: 812 });
        await page.goto('/');

        const toggle = page.locator('button[aria-controls="mobile-menu"]');
        const menu = page.locator('#mobile-menu');
        await expect(menu).toBeHidden();
        await expect(toggle).toHaveAttribute('aria-expanded', 'false');

        await toggle.click();
        await expect(menu).toBeVisible();
        await expect(toggle).toHaveAttribute('aria-expanded', 'true');

        await page.keyboard.press('Escape');
        await expect(menu).toBeHidden();
      });

      test('una tarjeta de servicio abre su detalle', async ({ page }) => {
        await page.goto('/');

        const card = page.locator('#servicios [role="button"][aria-expanded]').first();
        await expect(card).toHaveAttribute('aria-expanded', 'false');
        await card.click();
        await expect(card).toHaveAttribute('aria-expanded', 'true');
      });

      test('el formulario multistep muestra un solo paso al cargar', async ({ page }) => {
        await page.goto('/');

        const section = page.locator('#contacto');
        await expect(section.getByText('¡Listo!')).toBeHidden();
        await expect(section.locator('#ms-message')).toBeHidden();
      });
    }

    if (tenant.contactFlow === 'whatsapp') {
      test('contacto vía WhatsApp disponible (sin formulario todavía, #RC-07)', async ({ page }) => {
        await page.goto('/');

        const whatsappLink = page.locator('#contacto a[href*="wa.me"]');
        await expect(whatsappLink).toBeVisible();
        await expect(whatsappLink).toHaveAttribute('href', /wa\.me\/\d+/);
      });
    }
  });
}
