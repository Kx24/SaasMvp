# BOLT-97 — `DASH-02b`: Publicar e Inicio pensados para el celular

## Contexto verificado (2026-12-23)
`templates/dashboard/media.html` (+ `partials/media_uploader.html`, `media_tile*.html`) y
`index.html` son diseños de escritorio apilados. El dueño: "en pantalla pequeña es un desastre".
Va después de `BOLT-96`.

## Decisiones del dueño (2026-12-23)
Rehacer Publicar e Inicio con criterio móvil; grilla tipo Instagram. Las demás pantallas quedan igual.

## Contrato visual (375 px)
| Estado | Qué ve la persona | Verificación |
|---|---|---|
| Publicar | Botón principal "Elegir fotos" visible sin desplazarse; debajo, grilla de 3 columnas cuadradas con poco espacio; contador de cupo en una línea | `e2e: publicar en 375 px` |
| Vacío | Mensaje y el mismo botón; sin tabla ni bloques repetidos | `e2e` |
| Subiendo | Progreso por foto visible sin tapar la grilla ni quedar bajo la barra | `e2e: subida múltiple muestra progreso` |
| Error | Mensaje junto a la foto, con "Reintentar" | `e2e` existente |
| `viewer` | Grilla sin subir ni borrar | `e2e` existente |
| Inicio | "Qué sigue" primero; cifras en 2 columnas compactas; en móvil se ocultan "Acciones rápidas" (ya están en la barra) e "Información del sitio" | `e2e: inicio compacto en 375 px` |

En ≥1024 px no empeora. Solo utilidades Tailwind y tokens de marca (sin `style=""` nuevos ni hex),
objetivos táctiles de 44 px, sin scroll horizontal, axe sin violaciones.

## Qué hacer
Cambiar las plantillas nombradas; no cambiar endpoints ni la lógica de subida salvo lo necesario para
la presentación. El token CSRF se lee desde `this.$root` (no volver a `this.$el`). `npm run build:css`.

## Tests de rojo
`tests/e2e/dashboard_mobile.spec.js` (nuevo) con las filas nuevas; y un test de vista
`apps.website.tests.test_dashboard_mobile_layout` que falle sin el cambio.

## DoD
Contrato en verde, e2e de `media.spec.js` intactos y en verde, gate estricto.

## Decisión (desbloqueo, 2026-12-23)
- **No corras `npm`.** `static/css/output.css` se recompila solo (hay un proceso en modo watch fuera de tu sesión).
- Playwright: usa exactamente `npx playwright test`, sin `cd` ni prefijos. Si el entorno lo deniega, **no es un bloqueo**: el gate del orquestador lo corre y te devuelve el detalle. Termina con `RESULTADO: LISTO`.
- Hay trabajo de un intento anterior en `scripts/output/BOLT-97_BLOCKED_1798000206.patch`: léelo y reutiliza lo que sirva (no lo apliques con git).
