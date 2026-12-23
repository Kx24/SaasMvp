# BOLT-92 — `MOD-01` 3b-4: firma por lote para tandas de más de 30 fotos

> Cuarta card de la 3b. Sin migraciones. Toca el uploader de Medios (JS) sin cambiar lo que ve la
> persona, salvo que una tanda grande ya no se corta.

## Contexto verificado (2026-12-13)

- `media_upload_signature` (`apps/website/views/media.py:74-107`): una firma por request, rate
  limit `media_sign` de 30 cada 600 s (`SIGNATURE_LIMIT`, `SIGNATURE_PERIOD`), verifica cupo.
- `static/js/dashboard/media_upload.js`: por archivo, firma → XHR a Cloudinary → confirmar; 3 en
  paralelo. Una tanda de más de 30 fotos recibe 429 desde la foto 31.
- La confirmación (`media_upload_confirm`) vuelve a verificar cupo, formato y peso: es la autoridad.

## Decisiones del dueño (2026-12-12)

- Se agrega un **endpoint de firma por lote**; **no se sube** el límite de 30 firmas / 10 min.

### Decisiones de planificación (2026-12-13)

- `POST /dashboard/media/firma-lote/` con `count` (1–20). Devuelve
  `min(count, cupo restante)` juegos de parámetros firmados, cada uno con su `public_id` propio.
  Con cupo 0 → 403 como hoy.
- **Cada request de lote suma 1** al mismo limitador `media_sign` (30 cada 10 min): el techo pasa a
  30 requests, pero el total de archivos sigue acotado por el cupo del plan y por confirmar.
- El endpoint de una firma se queda (compatibilidad y reintentos).
- El JS pide firmas en lotes de hasta 20 para los archivos en cola y las consume en orden; si una
  firma vence o falla, el reintento pide una firma individual.

## Qué hacer

1. Vista `media_upload_signature_batch` + ruta `dashboard/media/firma-lote/`, mismos decoradores
   que la de una firma. Reutilizar la construcción de parámetros (extraer `_signed_params(client)`).
2. `media_upload.js`: usar el lote; mantener 3 subidas en paralelo, progreso y "Reintentar".
3. Actualizar el comentario de cabecera del JS (los 3 pasos).

## Contrato visual (UI)

| Estado | Qué ve la persona | Verificación |
|---|---|---|
| Tanda de 35 fotos con cupo | Las 35 suben con su progreso; ninguna termina en "Demasiados intentos" | `e2e: subida de una tanda mayor a 30 no se corta` |
| Tanda mayor al cupo | Igual que hoy: sube hasta el cupo y el resto "Sin cupo en tu plan" | `e2e: tanda mayor al cupo sube hasta el cupo` (existente) |
| Error de un archivo | Igual que hoy: no detiene la tanda, permite reintentar | `e2e: error de un archivo no detiene la tanda y permite reintentar` (existente) |

## No tocar

`templates/themes/ranchocachimba/`, `.env`, `SIGNATURE_LIMIT`/`SIGNATURE_PERIOD`,
`media_upload_confirm`.

## Tests de rojo

- `apps.website.tests.test_media_signature_batch` — devuelve `count` firmas válidas
  (`api_sign_request` verificable) con `public_id` distintos y carpeta del tenant; recorta al cupo
  restante; 403 sin cupo; `count` fuera de 1–20 → 400; cada request suma 1 al limitador y la 31.ª
  da 429; `viewer` → 403.

## DoD

Tests de rojo en verde; `gatekeeper.py --strict`; `npx playwright test` en verde. A mano en el PR:
tanda de más de 30 fotos contra Cloudinary real en desarrollo.

## Cierre documental

`MOD-01`: firma por lote hecha; borrar de `DECISIONES.md` la decisión ① (firma por lote).
