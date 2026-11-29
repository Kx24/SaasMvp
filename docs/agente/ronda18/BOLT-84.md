# BOLT-84 — `MOD-01` parte 2b de 3: subida múltiple con progreso y videos por URL

> Segunda card de la parte 2. Depende de `BOLT-83` (pantalla Medios, `#media-uploader`, CSP con
> `api.cloudinary.com`; `blob:` ya está desde `CONS-15`). Llena el uploader sobre los endpoints JSON de la parte 1, que
> **no cambian**.

## Decisiones del dueño (2026-11-29)

- **Subida múltiple con progreso por archivo.**
- **Cupo:** si el plan deja 3 fotos y se eligen 8, se suben las 3 primeras (en el orden de
  selección) y las otras 5 quedan marcadas **"Sin cupo en tu plan"**. Nadie pierde lo que sí cabía.
  El servidor sigue siendo la autoridad: un 403 de `confirmar` o de `firma` también marca
  "Sin cupo".
- **Video por URL** de YouTube o Vimeo (solo embed). Sin texto alternativo ni título en esta
  parte: van en `DASH-02`.

## Contexto verificado (2026-11-29)

- **Flujo de la parte 1** (`apps/website/views/media.py`, todo POST form-encoded con CSRF):
  1. `media_upload_signature`: devuelve `signature`, `timestamp`, `api_key`, `cloud_name`,
     `folder`, `public_id`, `allowed_formats` y `upload_url`. Responde 403 por cupo y 429 por rate
     limit (30 firmas cada 10 min).
  2. El navegador sube a `upload_url` con un `FormData`: `file` más **exactamente** esos parámetros
     firmados (`api_key`, `timestamp`, `signature`, `folder`, `public_id`, `allowed_formats`).
     Cloudinary responde JSON con `public_id` **completo** (`<folder>/<id>`).
  3. `media_upload_confirm` con `public_id=<el de la respuesta de Cloudinary>`:
     - 201 si lo crea, 200 si ya existía (idempotente).
     - 400 con `{"error"}` si el archivo es de más de 10 MB, el formato no es válido o no se
       encontró.
     - 403 por cupo.
     - En éxito el JSON trae `id`, `kind` y `thumbnail_url`.
- **Video:** `media_embed_add` con `url=`:
  - 201 si lo crea; 200 si el video ya existía.
  - 400 con `{"error"}` si la URL no sirve; 403 si se llegó al tope de embeds.
  - El JSON trae `embed_url` y `thumbnail_url` (este último `None` en Vimeo).
- Topes: `settings.MEDIA_MAX_IMAGE_MB = 10` y formatos `jpg, jpeg, png, webp, heic`
  (`ALLOWED_FORMATS` en `media.py`).
- **Chrome no muestra HEIC:** la vista previa local de una HEIC es un ícono genérico hasta que
  `confirmar` devuelve `thumbnail_url` (`f_auto`, que la convierte).
- `templates/dashboard/base.html:15-16` carga Alpine 3.16.2 (`defer`) y htmx en `<head>`. **No hay
  bloque para scripts propios**: agrega `{% block extra_head %}{% endblock %}` **antes** de la línea
  de Alpine. El script del uploader va ahí, sin `defer`, para que su `alpine:init` se registre
  antes de que Alpine arranque.
- **CSP real en E2E** (`TOOL-09`):
  - `connect-src` ya incluye `api.cloudinary.com` (`BOLT-83`) e `img-src` incluye `blob:`
    (`CONS-15`).
  - La build estándar de Alpine sigue necesitando `'unsafe-eval'` (`SEC-20`), pero **escribe la
    lógica como `Alpine.data('mediaUploader', …)`** en un archivo estático, no como objeto inline
    en `x-data`. Así queda lista para la build CSP de Alpine.
- **Progreso de subida:** `fetch` no expone progreso de subida; usa `XMLHttpRequest` con
  `upload.onprogress` solo para el paso a Cloudinary.

## Contrato visual

El uploader vive en `#media-uploader` (solo para `edit_content`) y tiene dos pestañas
accesibles: **"Fotos"** y **"Video por URL"**.

| Estado | Qué ve la persona | Verificación |
|---|---|---|
| Inicial (fotos) | Zona punteada "Arrastra fotos aquí o **elige desde tu equipo**", formatos y "máx. 10 MB por foto", cupo restante ("Te quedan 3"). En móvil, un solo botón grande "Elegir fotos" (abre la galería del teléfono) | `e2e: uploader muestra el cupo restante` |
| Sin cupo al entrar | Zona deshabilitada con "Llegaste al tope de tu plan. Borra una foto para subir otra." | `e2e: uploader sin cupo queda deshabilitado` |
| Cola | Una fila por archivo: miniatura (`blob:`; ícono genérico si es HEIC), nombre truncado, tamaño y estado | (parte de los e2e de abajo) |
| Cargando | Fila con barra de progreso (`role="progressbar"` y `aria-valuenow`) y "Subiendo 45 %". Como máximo 3 en paralelo; las demás "En espera". El botón "Elegir" sigue activo | `e2e: subida múltiple muestra progreso y termina` |
| Éxito | La fila pasa a "Lista" con un check, y la miniatura real (`thumbnail_url`) aparece **al inicio de la grilla** sin recargar. El contador "N de M" sube. Al terminar la tanda, un resumen: "5 fotos subidas" (o "3 subidas, 5 sin cupo") | mismo e2e |
| Sin cupo (tanda) | Las que exceden el cupo quedan en "Sin cupo en tu plan" sin pedir firma (el navegador conoce el restante). Un 403 del servidor marca igual esa y las siguientes | `e2e: tanda mayor al cupo sube hasta el cupo` |
| Error por archivo | Una foto de más de 10 MB o un formato no permitido se marca **antes de subir** ("Supera 10 MB", "Formato no permitido"), sin pedir firma. Un 400 o 429 del servidor, o una falla de red, muestran el mensaje del servidor (o "Se cortó la conexión") con un botón **"Reintentar"**. Las demás siguen | `e2e: error de un archivo no detiene la tanda y permite reintentar` |
| Salir a mitad | Si quedan subidas en curso, `beforeunload` advierte | a mano en el PR |
| Video: inicial | Campo "Pega el enlace de YouTube o Vimeo" + "Agregar" | `e2e: agregar video por URL lo suma a la grilla` |
| Video: cargando | Botón deshabilitado con "Agregando…" | mismo e2e |
| Video: éxito | El video aparece al inicio de la grilla con su insignia, el campo se limpia y aparece "Video agregado". Si ya existía (200): "Ese video ya estaba en tus medios" | mismo e2e |
| Video: error | Mensaje del servidor bajo el campo (`aria-describedby`), el campo conserva el texto y recibe el foco | `e2e: video con URL inválida muestra el error` |
| Sin permiso | `viewer` y `editor` sin `edit_content`: no ven `#media-uploader`. Ya lo cubre `BOLT-83`, y aquí no debe romperse | `e2e: viewer ve medios sin borrar` (de `BOLT-83`, sigue verde) |

- **375 px:** las pestañas ocupan el ancho, el botón "Elegir fotos" mide al menos 44 px de alto, la
  cola es una lista de una columna y nada se corta. **≥ 1024 px:** la zona de arrastre al lado de
  la cola o encima de la grilla, según el espacio, sin tapar la grilla.
- **Teclado y lectores:**
  - Las pestañas funcionan con flechas (`role="tablist"`) y la zona de arrastre se activa con
    Enter/Espacio.
  - Una región `aria-live="polite"` anuncia "3 de 5 subidas" y el resumen final.
  - "Reintentar" es un `button`.
  - El foco no salta al insertar miniaturas en la grilla.
- **Marca:** el botón principal usa `bg-primary-a11y`; el resto, neutros. Sin hex.
- **CSP:** solo `'self'` y `api.cloudinary.com` para las conexiones; nada de `eval` propio.

## Qué hacer

1. `static/js/dashboard/media_upload.js`: registra
   `Alpine.data('mediaUploader', (config) => ({…}))` dentro de `document.addEventListener('alpine:init', …)`.
   - `config` viene de atributos `data-*` del contenedor: URLs de firma, confirmar y embed;
     restante del cupo (`null` = sin tope); tope en MB; formatos.
   - La cola es un arreglo de `{file, name, size, status, progress, error, previewUrl}`.
   - Concurrencia 3.
   - Revoca cada `previewUrl` (`URL.revokeObjectURL`) al terminar.
   - CSRF: lee el token del `{% csrf_token %}` del contenedor y lo manda como `X-CSRFToken`.
2. `templates/dashboard/partials/media_uploader.html` con el markup del contrato, incluido desde
   `media.html` dentro de `#media-uploader`.
   - `media.html` agrega `data-remaining` y el resto de `data-*` (calculados en `dashboard_media`
     con `limit_for`/`usage_for` y `settings.MEDIA_MAX_IMAGE_MB`).
   - Las miniaturas nuevas usan el **mismo markup** que `partials/media_tile.html`: clona un
     `<template>` en el DOM, no armes HTML con strings concatenados.
3. Bloque `extra_head` en `dashboard/base.html` (ver "Contexto"); `media.html` carga ahí
   `{% static 'js/dashboard/media_upload.js' %}`.

## No tocar

- Los endpoints JSON de la parte 1 y su contrato de respuesta. Si algo falta, repórtalo como
  hallazgo, no lo cambies.
- La CSP (ya ajustada en `BOLT-83`).
- `GalleryItem` y las subidas actuales.
- `templates/components/` y `templates/themes/ranchocachimba/`.
- Sin dependencias npm ni pip nuevas, y sin librerías de subida.

## Tests de rojo

- `apps.website.tests.test_media_uploader` (archivo nuevo, Django). Debe fallar contra el código
  actual.
  - Quien tiene `edit_content` recibe el uploader con `data-remaining` correcto (con tope, sin tope,
    y 0 al llegar al tope), las URLs de firma, confirmar y embed resueltas con `reverse`, y el
    script `js/dashboard/media_upload.js`.
  - El `viewer` no recibe ni el uploader ni el script.
- **E2E** `tests/e2e/media.spec.js` (se extiende el de `BOLT-83`) con los nombres exactos del
  contrato. **Sin red:**
  - `page.route` intercepta `**/dashboard/media/firma/`, `https://api.cloudinary.com/**`,
    `**/dashboard/media/confirmar/`, `**/dashboard/media/embed/` y `https://res.cloudinary.com/**`.
    Esta última responde con una imagen PNG de 1×1 para que no haya errores de consola.
  - Usa archivos generados en el test (`setInputFiles` con buffers).
  - El "archivo de más de 10 MB" se simula con un buffer de 10 MB + 1 byte.
  - La CSP real sigue activa: si falta `api.cloudinary.com` en `connect-src`, la subida tiene que
    fallar.

## DoD

- [ ] Subida múltiple con progreso por archivo, concurrencia 3, cupo respetado del lado del
      navegador y del servidor, errores por archivo con "Reintentar", HEIC con vista previa genérica
      y miniatura real al confirmar.
- [ ] Video por URL con sus estados de éxito, duplicado y error.
- [ ] Cada fila del contrato visual con su verificación en verde (o anotada para el PR).
- [ ] `npx playwright test` en verde (CSP real, cero errores de consola); axe sin violaciones en
      Medios con el uploader visible.
- [ ] Lógica en `Alpine.data` dentro de un archivo estático, no en `x-data` inline.
- [ ] Cierre documental (ver `_CIERRE.md`):
  - `MOD-01` se **acota**: parte 2 completa; falta la parte 3 (migrar `Section.image`,
    `background_image`, `Service.image` y `GalleryItem` al pool, unificar las 6 subidas y quitar la
    entrada "Galería").
  - Anota `MOD-01 (parte)` en el histórico.
- [ ] En `revisar_humano`:
  - "Probar a mano en desarrollo, desde el celular, una tanda de 10 fotos (incluida una HEIC) contra
    Cloudinary real y un video de YouTube y uno de Vimeo. Es el DoD de `MOD-01`."
  - "El rate limit de 30 firmas cada 10 min corta una tanda de más de 30 fotos. Decidir si se sube
    o si se agrega un endpoint de firma por lote."
