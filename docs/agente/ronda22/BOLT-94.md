# BOLT-94 — `DASH-10`: pulido responsive y a11y del dashboard

> Sin migraciones. Arreglos puntuales encontrados con Playwright en producción (andesscale,
> 2026-12-13). No cambia diseño ni flujos. Va después de `BOLT-93` (que ya resuelve `h1` y
> `aria-label` del menú móvil en `base.html`).

## Contexto verificado (2026-12-13)

- **375 px:** `/dashboard/` y `/dashboard/contacts/` tienen scroll horizontal. En Inicio, la tarjeta
  "Acciones rápidas" (`templates/dashboard/index.html:82`) se sale ~18 px; en "Últimos contactos" el
  nombre se corta y la fecha queda pegada al nombre.
- **Marca:** los 3 `<input type="color">` (`templates/dashboard/branding.html:100,114,128`) no tienen
  `<label>` asociado (el texto "Color primario" es un `<p>`); su par de texto tampoco.
- **Medios:** el input de archivos del uploader no tiene etiqueta accesible.
- **Inicio:** el badge de "Contactos totales" muestra `--` cuando no hubo contactos hoy
  (`index.html:28-30`).
- **Permissions-Policy:** `config/settings/security_headers.py:91` incluye `ambient-light-sensor`,
  que Chrome ya no reconoce: aviso en la consola de todas las páginas.
- `/dashboard/gallery/` (404 en andesscale) no se toca aquí: la entrada sale del menú en `BOLT-91`.

## Decisiones del dueño

- `DASH-10` (kanban, 2026-12-13): ejecutar junto con `DASH-01`; no cambia el diseño ni el flujo;
  se verifica agregando estas pantallas a los tests e2e a 375 px.

### Decisiones de planificación (2026-12-13)

- Badge de contactos: con contactos hoy, "+N hoy"; **sin contactos hoy, el badge no se muestra**
  (no se reemplaza por otro texto).
- Colores: cada par (color + texto hex) queda dentro de un `<fieldset>` con `<legend>` "Color
  primario" (etc.); el selector lleva `aria-label="Color primario (selector)"` y el texto
  `aria-label="Color primario (código hexadecimal)"`.
- Input de archivos de Medios: `<label>` visible existente asociado por `for`/`id` o, si el input
  está oculto tras un botón, `aria-label="Elegir fotos para subir"`.

## Contrato visual (UI)

| Estado | Qué ve la persona | Verificación |
|---|---|---|
| Inicio a 375 px | Sin scroll horizontal; "Acciones rápidas" dentro del ancho | `e2e: inicio sin scroll horizontal a 375 px` |
| Mensajes a 375 px | Sin scroll horizontal; nombre truncado con elipsis y fecha en su propia línea o separada | `e2e: mensajes sin scroll horizontal a 375 px` |
| Inicio sin contactos hoy | Tarjeta "Contactos totales" con el número y sin badge | test de vista (Django) |
| Marca | Cada color se lee con su nombre en un lector de pantalla | `e2e: a11y: marca sin violaciones WCAG2A/AA` |
| Medios | El input de archivos tiene nombre accesible | `e2e: a11y: pantalla de medios sin violaciones WCAG2A/AA` (existente) |
| Consola | Sin aviso de `ambient-light-sensor` en ninguna página | `e2e: smoke` (falla ante errores de consola, `TOOL-09`) + test de cabecera |

Escritorio (≥ 1024 px) igual que hoy; solo utilidades Tailwind; sin hosts nuevos en la CSP.

## Qué hacer

1. `index.html`: corregir el desborde de "Acciones rápidas" (`min-w-0`, `flex-wrap` o `truncate`
   según corresponda); badge solo con contactos hoy.
2. `contacts.html`: fila de contacto con `min-w-0` + `truncate` en el nombre y fecha separada.
3. `branding.html`: `fieldset`/`legend` y `aria-label` de los colores.
4. `media.html`: nombre accesible del input de archivos.
5. `security_headers.py`: quitar `ambient-light-sensor`.
6. `tests/e2e/dashboard.spec.js`: casos a 375 px (`page.setViewportSize({ width: 375, height: 812 })`)
   que afirman `document.documentElement.scrollWidth <= 375` en Inicio y Mensajes; Marca en
   `a11y.spec.js`.

## No tocar

`templates/themes/ranchocachimba/`, `.env`, `base.html` salvo lo indispensable (lo resolvió
`BOLT-93`), Galería, el resto de `Permissions-Policy`.

## Tests de rojo

- `apps.core.tests.test_permissions_policy` — la cabecera `Permissions-Policy` no contiene
  `ambient-light-sensor` y conserva el resto.
- `apps.website.tests.test_dashboard_index_badge` — sin contactos hoy no aparece `--` ni el badge;
  con 2 contactos hoy aparece "+2 hoy".
- `tests/e2e/dashboard.spec.js` — casos de 375 px y a11y de Marca.

## DoD

Tests de rojo en verde; `gatekeeper.py --strict`; `npx playwright test` en verde; axe sin
violaciones en Inicio, Mensajes, Marca y Medios.

## Cierre documental

Card `DASH-10` al histórico.
