# BOLT-93 — `DASH-01`: navegación por tareas (Inicio · Publicar · Mensajes · Mi sitio · Ajustes)

> Sin migraciones. Cambia el menú lateral y el encabezado de página del dashboard; no cambia las
> pantallas por dentro (eso es `DASH-02`). Va después de `BOLT-91` (que quita "Galería" del menú)
> y antes de `BOLT-94` (`DASH-10`).

## Contexto verificado (2026-12-13)

- Registro de módulos: `apps/tenants/modules.py`. `MenuEntry(label, url_name, icon, permission,
  order)`; entradas hoy: Inicio (10), Marca (20), Portada (30), Secciones (40), Medios (45),
  Galería (50, se retira en `BOLT-91`), Mensajes (60).
- `apps/accounts/context_processors.py::dashboard_menu` arma `dash_menu` (módulo activo o
  `menu_visible_when_disabled`, y permiso del rol) y `unread_contacts`.
- `templates/dashboard/base.html:123-142`: lista plana con dos rótulos fijos, "Principal" (antes de
  la 1.ª entrada) y "Contenido" (antes de la 2.ª, por `forloop.counter == 2`), frágil ante cualquier
  cambio de orden.
- `base.html:170-175`: el título de página es un `<h2>` dentro de una barra `hidden lg:flex`; en
  móvil no hay título visible ni `h1` (solo `contacts.html:10` tiene `h1`, propio y duplicado con
  el bloque). El botón hamburguesa (`base.html:80`) no tiene `aria-label`.
- Servicios no tiene entrada: se gestiona desde Secciones.

## Decisiones del dueño

- **`DASH-01` (kanban):** navegación por tareas — Inicio (estado del sitio + qué sigue) · Publicar ·
  Mensajes · Mi sitio · Ajustes, **generada desde el registro**.
- `DASH-10` va junto con `DASH-01`, sin cambiar diseño ni flujos.

### Decisiones de planificación (2026-12-13) — confirmadas por el dueño el mismo día

Confirmado: "Publicar" apunta desde ya a Medios (no se espera a `DASH-02`); las reglas de "Qué sigue" sirven tal cual, filtradas por rol (`DASH-04`); Ajustes contiene solo Marca por ahora.

- `MenuEntry` gana el campo `group` con 5 valores fijos y ordenados: `inicio`, `publicar`,
  `mensajes`, `mi_sitio`, `ajustes` (constante `MENU_GROUPS` con su rótulo visible).
- Reparto: Inicio → `dashboard`; **Publicar → `dashboard_media`** (rótulo "Publicar"; la pantalla
  conserva su contenido y su título pasa a "Publicar", con subtítulo "Tus fotos y videos");
  Mensajes → `dashboard_contacts`; **Mi sitio → Portada, Secciones**; **Ajustes → Marca**.
- Render: los grupos de una sola entrada se muestran como enlace directo con el rótulo del grupo
  (Inicio, Publicar, Mensajes); los de varias, o los que en el futuro crecerán (Mi sitio, Ajustes),
  como rótulo + subentradas. Un grupo sin entradas visibles para el rol no se muestra.
- El estado "activo" también marca las rutas hijas (p. ej. `edit_section_dashboard` activa
  Secciones): `MenuEntry` gana `active_for: tuple[str, ...] = ()`.
- **Inicio · "Qué sigue"**: bloque nuevo con hasta 3 pasos, calculados en la vista con reglas
  simples, en este orden: sin logo → "Sube tu logo" (Marca); 0 medios → "Sube tus primeras fotos"
  (Publicar); mensajes nuevos → "Tienes N mensajes sin leer" (Mensajes); sitio en construcción
  (`mode_under_construction`) → "Tu sitio aún no es público" (solo texto). Sin pasos: "Todo al día".
  **Visibilidad por rol (`DASH-04`, `apps/accounts/permissions.py`):** cada paso exige un permiso y
  solo aparece si el rol lo tiene: logo → `manage_branding`; primeras fotos → `edit_content` (subir,
  no solo ver Medios); mensajes sin leer → `view_contacts`; sitio en construcción →
  `view_dashboard` (todos). Un `viewer` puede quedar solo con el aviso o con "Todo al día".
- **Encabezado:** un único `<h1>` por pantalla desde `{% block page_title %}`, visible también en
  móvil (barra de título bajo el header fijo; el subtítulo se oculta en móvil). Se borra el `h1`
  propio de `contacts.html`.

## Contrato visual (UI, obligatorio)

| Estado | Qué ve la persona | Verificación |
|---|---|---|
| Menú completo (`owner`) | Inicio · Publicar · Mensajes (con contador) · **Mi sitio**: Portada, Secciones · **Ajustes**: Marca | `e2e: menú agrupado por tareas` |
| Rol `viewer` | Solo lo que su rol permite; ningún grupo vacío | `e2e: viewer ve solo sus grupos` |
| Activo | La entrada de la pantalla actual resaltada, también en pantallas hijas (editar sección → Secciones) | `e2e: editar una sección marca Secciones` |
| Inicio con pendientes | Bloque "Qué sigue" con 1–3 pasos, cada uno enlaza a su pantalla | `e2e: inicio muestra qué sigue` |
| Inicio al día | "Todo al día" en el bloque, sin lista vacía | test de vista (Django) |
| Móvil, menú cerrado | Header fijo con botón "Abrir menú" (`aria-label`), nombre del cliente y "Ver sitio"; debajo, el `h1` de la pantalla | `e2e: móvil muestra el título de la pantalla` |
| Móvil, menú abierto | Cajón lateral con los mismos grupos; Escape o el fondo lo cierran y el foco vuelve al botón | `e2e: el menú móvil se abre y se cierra con teclado` |

En todos los estados: 375 px y ≥ 1024 px sin scroll horizontal; foco visible; rótulos de grupo como
`<p>` o `<h2>` con `id` y la lista con `aria-labelledby`; `aria-current="page"` en la entrada
activa; solo tokens (`primary`, `primary-a11y`) y utilidades Tailwind (sin `style=""` nuevos);
sin hosts nuevos en la CSP ni plugins de Alpine.

## Qué hacer

1. `modules.py`: `MENU_GROUPS`, campos `group` y `active_for` en `MenuEntry`; asignar grupo y
   rutas hijas a cada entrada (Medios pasa a rótulo "Publicar").
2. `context_processors.py`: `dash_menu` pasa a lista de grupos (`label`, `entries`) en el orden de
   `MENU_GROUPS`, sin grupos vacíos. Mantener `unread_contacts`.
3. `base.html`: render por grupos (sin `forloop.counter`), `aria-current`, `aria-label` del botón
   hamburguesa, `h1` único visible en móvil y escritorio.
4. `views` de Inicio: contexto `next_steps` con las reglas de arriba; bloque en
   `templates/dashboard/index.html`.
5. Títulos: `media.html` → "Publicar"; quitar el `h1` duplicado de `contacts.html`.
6. Actualizar `tests/e2e/dashboard.spec.js` ("las pantallas del menú cargan sin errores de
   consola" recorre el menú nuevo).

## No tocar

`templates/themes/ranchocachimba/`, `.env`, el contenido de cada pantalla (salvo título y el bloque
de Inicio), permisos (`apps/accounts/permissions.py`), rutas.

## Tests de rojo

- `apps.accounts.tests_dashboard_menu_groups` — orden de grupos; reparto de entradas; un
  `viewer` no recibe grupos vacíos; `active_for` marca la entrada padre; módulo apagado oculta su
  entrada salvo `menu_visible_when_disabled`.
- `apps.website.tests.test_dashboard_next_steps` — cada regla aparece y desaparece con su dato;
  máximo 3; filtrado por permiso con la tabla de roles de `DASH-04` (`viewer` no ve logo, fotos ni
  mensajes si su rol no los permite; `editor` no ve el logo); "Todo al día" sin pasos.
- `tests/e2e/dashboard_nav.spec.js` — filas del contrato visual.

## DoD

Tests de rojo en verde; `gatekeeper.py --strict`; `npx playwright test` en verde (CSP real, sin
errores de consola); axe sin violaciones en Inicio, Publicar, Mensajes, Secciones y Marca.

## Cierre documental

Card `DASH-01` al histórico; `docs/design-system.md`: patrón "menú por grupos desde el registro"
(cómo agregar una entrada a un grupo).
