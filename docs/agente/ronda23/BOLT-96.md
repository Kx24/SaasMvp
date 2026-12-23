# BOLT-96 — `DASH-02a`: barra inferior en el celular

## Contexto verificado (2026-12-23)
- `templates/dashboard/base.html`: en móvil, header con hamburguesa y cajón lateral manejado por
  Alpine (cargado desde CDN): no responde hasta que ese script llega. El dueño lo reporta torpe y que
  "no funciona".
- `apps/accounts/context_processors.py::dashboard_menu` entrega `dash_menu` por grupos (`BOLT-93`).
- La plantilla carga `htmx` desde unpkg y ninguna plantilla usa atributos `hx-`.

## Decisiones del dueño (2026-12-23)
Barra inferior estilo Instagram: Inicio, Publicar, Mensajes y **Más**. Escritorio (≥1024 px) conserva
el menú lateral. Alcance de la ronda: navegación, Inicio y Publicar; las demás pantallas no.

## Contrato visual
| Estado | Qué ve la persona | Verificación |
|---|---|---|
| Móvil `owner` | Barra fija abajo: Inicio, Publicar, Mensajes (con contador), Más; la actual marcada | `e2e: móvil navega con la barra inferior` |
| "Más" abierto | Hoja desde abajo: Portada, Secciones, Marca, Ver sitio, Cerrar sesión | `e2e: Más muestra el resto` |
| Sin JavaScript externo | Los enlaces y "Más" funcionan con jsdelivr y unpkg bloqueados | `e2e: la barra funciona sin scripts externos` |
| `viewer` | Solo lo que su rol permite; sin huecos | `e2e: viewer ve su barra` |
| ≥1024 px | Sin barra inferior; menú lateral igual que hoy | `e2e` |

Objetivos táctiles de 48 px como mínimo, rótulo de texto bajo cada icono, `env(safe-area-inset-bottom)`,
el contenido no queda tapado por la barra, `aria-current="page"`, sin scroll horizontal a 375 px,
axe sin violaciones.

## Qué hacer
1. Parcial de barra inferior generado desde `dash_menu` (nada de listas fijas). "Más" con
   `<details>/<summary>` nativo (sin Alpine); Escape y toque fuera lo cierran como mejora opcional.
2. Quitar en móvil el botón hamburguesa y el cajón; el header móvil deja nombre del cliente y "Ver sitio".
3. Quitar el `<script>` de htmx de `dashboard/base.html` (sin uso hoy; volverá con `DASH-03`).
4. Actualizar los e2e que abren el cajón. Clases Tailwind: correr `npm run build:css`.

## No tocar
El contenido de Marca, Portada, Secciones y Mensajes; permisos; rutas;
`templates/themes/ranchocachimba/`.

## Tests de rojo
`apps.accounts.tests_dashboard_bottom_nav` (entradas de la barra y de "Más" por rol y módulo apagado) y
`tests/e2e/dashboard_nav.spec.js` con las filas del contrato.

## DoD
Contrato en verde, `npx playwright test` en verde, gate estricto.

## Decisión (desbloqueo, 2026-12-23)
- **No corras `npm`.** `static/css/output.css` se recompila solo (hay un proceso en modo watch fuera de tu sesión).
- Playwright: usa exactamente `npx playwright test`, sin `cd` ni prefijos. Si el entorno lo deniega, **no es un bloqueo**: el gate del orquestador lo corre y te devuelve el detalle. Termina con `RESULTADO: LISTO`.
- Hay trabajo de un intento anterior en `scripts/output/BOLT-96_BLOCKED_1797999937.patch`: léelo y reutiliza lo que sirva (no lo apliques con git).
