// #TOOL-09: `test` compartido por toda la suite E2E.
//
// Agrega un fixture automático que falla el test ante cualquier error de
// consola o excepción no atrapada de la página. El servidor E2E carga la CSP
// de producción (config.settings.e2e), así que un EvalError de Alpine, un
// "Refused to load/execute ..." de la CSP o un error de JS propio rompen la
// suite aquí y no en producción (CONS-14 pasó la suite entera en verde).
//
// Uso: `const { test, expect } = require('./fixtures');` en vez de
// '@playwright/test'. Un test que necesite un error esperado puede vaciar
// el arreglo: `test('...', async ({ page, consoleErrors }) => { ...; consoleErrors.length = 0; })`.
const base = require('@playwright/test');

// Errores que no vienen de nuestro código: fuentes y CDNs sin red. Los
// rechazos de la CSP NO calzan con estos patrones ("Refused to ...").
const IGNORED_CONSOLE = [
  /Failed to load resource/i,
  /ERR_(NAME_NOT_RESOLVED|INTERNET_DISCONNECTED|CONNECTION\w*)/i,
];

const test = base.test.extend({
  consoleErrors: [async ({ page }, use) => {
    const errors = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error' && !IGNORED_CONSOLE.some((re) => re.test(msg.text()))) {
        errors.push(`console: ${msg.text()}`);
      }
    });
    page.on('pageerror', (err) => errors.push(`pageerror: ${err}`));
    await use(errors);
    base.expect(errors, `errores de consola en ${page.url()}`).toEqual([]);
  }, { auto: true }],
});

module.exports = { test, expect: base.expect };
