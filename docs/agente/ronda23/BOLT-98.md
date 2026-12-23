# BOLT-98 — `MOD-01`: explicar en la propia foto por qué no se puede borrar

## Contexto verificado (2026-12-23)
`apps/website/views/media.py::media_delete` bloquea un medio en uso y muestra un `messages.error`
arriba de la página, que en el celular no se ve. `media_usages_map`
(`apps/core/cloudinary_utils.py`) da solo rótulos, sin enlace.

## Decisiones del dueño (2026-12-23)
Se sigue bloqueando. Un panel sobre la foto dice dónde se usa y enlaza para cambiarla.

## Contrato visual
| Estado | Qué ve la persona | Verificación |
|---|---|---|
| Foto en uso, toca borrar | Sin `confirm()` ni recarga: hoja (abajo en móvil, centrada en escritorio) "Esta foto se está usando" con cada lugar y un enlace "Cambiar" a su pantalla de edición | `e2e: borrar en uso explica dónde` |
| Foto libre | Igual que hoy: confirmación y borrado | `e2e` existente |
| Teclado | Foco dentro de la hoja; Escape cierra y devuelve el foco al botón | `e2e` |
| Sin permiso de borrar | Sin botón | `e2e` existente |

El bloqueo del servidor no cambia (sigue siendo la defensa). Los enlaces se construyen solo con
objetos del tenant del request.

## Qué hacer
Extender el mapa de usos con la URL de edición de cada lugar (sin romper a sus otros llamadores);
plantilla y JS de la hoja; `npm run build:css`.

## Tests de rojo
`apps.website.tests.test_media_usage_links`: cada tipo de uso trae su URL; no aparecen objetos de
otro tenant; más las filas e2e en `tests/e2e/media.spec.js`.

## DoD
Contrato en verde, gate estricto.

## Decisión (desbloqueo, 2026-12-23)
- **No corras `npm`.** `static/css/output.css` se recompila solo (hay un proceso en modo watch fuera de tu sesión).
- Playwright: usa exactamente `npx playwright test`, sin `cd` ni prefijos. Si el entorno lo deniega, **no es un bloqueo**: el gate del orquestador lo corre y te devuelve el detalle. Termina con `RESULTADO: LISTO`.
