# BOLT-91 — `MOD-01` 3b-3: selector de medios (modal con la grilla del pool)

> Tercera card de la 3b. Sin migraciones. Depende de `BOLT-89` (borrado seguro) y `BOLT-90`
> (lecturas por el pool).

## Contexto verificado (2026-12-13)

- Edición de imagen hoy: input de archivo + "Quitar" en `templates/dashboard/edit_section.html`,
  `edit_service.html`/`service_form.html` y `portada.html` (fondo del hero); las vistas suben a
  Cloudinary a mano (`views/sections.py:67-81`, `views/services.py:38-52,87-101`,
  `views/branding.py:148-160`).
- Pool: `MediaAsset` (`kind='image'`, `is_active`), filtrado por `client`; la grilla de
  `dashboard/media.html` y `thumbnail_url()` ya existen. Uploader: `Alpine.data('mediaUploader')`
  en `static/js/dashboard/media_upload.js`.
- Menú: `MenuEntry('Galería', 'dashboard_gallery', …)` en `apps/tenants/modules.py:93`;
  `/dashboard/gallery/` da 404 en andesscale y la entrada se retira en la 3b (`DASH-10`).

## Decisiones del dueño (2026-12-12/13)

- **Selector = modal con la grilla del pool** (2026-12-13), en Sección (imagen y fondo), Servicio
  (imagen) y Portada (fondo).
- La 3b define solo la forma del selector; **las 6 subidas viejas se unifican en 3c**: el input de
  archivo actual se queda en esta card.
- Se retira la entrada "Galería" del menú.

### Decisiones de planificación (2026-12-13)

- **Una sola fuente por campo:** elegir del pool asigna `*_media` y libera el campo viejo
  (`release_cloudinary_file`, que no destruye porque el asset usa el archivo). Subir por el input
  viejo guarda el campo viejo y pone `*_media` en `None`. "Quitar" limpia los dos.
- **Datos del modal:** endpoint JSON `GET /dashboard/media/pool/?page=N` (24 por página, solo
  imágenes activas del tenant, más nuevas primero: `id`, `thumbnail_url`, `alt_text`, `title`).
  Permiso `edit_content` + `module_required('media')`. Si el tenant no tiene el módulo `media`, el
  botón no aparece.
- **Envío:** el modal escribe el `id` elegido en un `<input type="hidden" name="image_media_id">`
  (o `background_media_id`) del formulario existente; se guarda con el botón "Guardar" de siempre.
  La vista valida con `tenant_object_or_404(request, MediaAsset, id=…, kind='image',
  is_active=True)`: un id de otro tenant da 404.
- El modal es un componente compartido: `templates/components/dashboard/media_picker.html` +
  `Alpine.data('mediaPicker')` en `static/js/dashboard/media_picker.js` (sin plugins de Alpine
  nuevos, compatible con la CSP de producción).

## Contrato visual (UI, obligatorio)

| Estado | Qué ve la persona | Verificación |
|---|---|---|
| Disparador | Junto a la vista previa: botón "Elegir de Medios" (secundario) además del input de archivo | `e2e: selector: el botón abre el modal` |
| Cargando | Modal abierto con 8 tarjetas esqueleto; botón "Usar esta imagen" deshabilitado | `e2e: selector: muestra la grilla del pool` |
| Vacío | "Aún no tienes imágenes en Medios" + enlace "Ir a Medios" (abre `dashboard_media`) | `e2e: selector: pool vacío ofrece ir a Medios` |
| Elegida | Borde y check en la miniatura elegida; "Usar esta imagen" habilitado; al confirmar, el modal se cierra y la vista previa del formulario muestra la miniatura con el texto "Se guardará al pulsar Guardar" | `e2e: selector: elegir una imagen actualiza la vista previa` |
| Guardado | Tras "Guardar", mensaje de éxito habitual y la vista previa es la imagen elegida | `e2e: selector: guardar asigna la imagen del pool` |
| Error | Falla la carga del pool: "No pudimos cargar tus imágenes" + "Reintentar" dentro del modal | `e2e: selector: error de carga permite reintentar` |
| Más páginas | Botón "Cargar más" al final si hay otra página | a mano en el PR |
| Sin permiso | `viewer` no ve el botón (ni el formulario, como hoy) | `e2e: selector: viewer no ve el selector` |

En todos los estados:

- **375 px:** modal a pantalla completa, grilla de 3 columnas, botones fijos abajo; **≥ 1024 px:**
  modal centrado `max-w-3xl`, grilla de 5 columnas. Nada queda bajo el navbar fijo.
- **Teclado y foco:** `role="dialog"`, `aria-modal="true"`, título con `aria-labelledby`; el foco
  entra al primer elemento, queda atrapado dentro, Escape cierra y el foco vuelve al botón
  "Elegir de Medios". Cada miniatura es un `<button>` con `aria-pressed` y `alt` del asset.
- **Marca del tenant:** solo tokens (`primary`, `primary-a11y`); utilidades Tailwind, sin `style=""`.
- **CSP:** sin hosts nuevos (miniaturas desde `res.cloudinary.com`, ya permitido).

## Qué hacer

1. Endpoint `media_pool` en `apps/website/views/media.py` + ruta `dashboard/media/pool/`.
2. Componente `media_picker.html` + `media_picker.js` (cargado solo en las pantallas que lo usan).
3. Incluirlo en `edit_section.html` (imagen y fondo), `edit_service.html`/`service_form.html` y
   `portada.html`; la vista previa usa `get_image_url`/`get_background_image_url` (`BOLT-90`).
4. Vistas `sections.py`, `services.py` (crear y editar) y `branding.py`: leer
   `image_media_id`/`background_media_id`, validar por tenant, aplicar la regla "una sola fuente".
5. Quitar `MenuEntry('Galería', …)` de `modules.py` (no se borra el módulo ni sus rutas).
6. Agregar las pantallas con selector a `tests/e2e/a11y.spec.js`.

## No tocar

`templates/themes/ranchocachimba/`, `.env`, los inputs de archivo viejos (3c), la pantalla Medios
salvo lo de `BOLT-89`, las rutas de Galería.

## Tests de rojo

- `apps.website.tests.test_media_picker` — `media_pool` pagina 24, solo imágenes activas del
  tenant, 403 para `viewer`, 404 sin módulo; guardar una Sección/Servicio/Portada con
  `*_media_id` asigna el asset y libera el campo viejo sin destruir en Cloudinary; un id de otro
  tenant da 404; un embed se rechaza; subir por el input viejo pone `*_media` en `None`; el menú ya
  no tiene "Galería".
- `tests/e2e/media_picker.spec.js` — las filas del contrato visual.

## DoD

Tests de rojo en verde; `gatekeeper.py --strict`; `npx playwright test` en verde (con CSP real y
sin errores de consola); axe sin violaciones en Secciones, Servicios y Portada. A mano en el PR:
elegir una imagen del pool en una Sección de andesscale en local y verla en la home.

## Cierre documental

`MOD-01` 3b-3 hecho; `docs/design-system.md`: patrón nuevo "selector de medios" (componente,
parámetros, estados).
