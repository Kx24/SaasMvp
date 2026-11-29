# BOLT-83 — `MOD-01` parte 2a de 3: pantalla "Medios", borrado y CSP

> Primera de dos cards de la parte 2 (`BOLT-83` pantalla + borrado, `BOLT-84` subida múltiple y
> videos). Esta card deja la pantalla **sin subida**: muestra la grilla y permite borrar. Los
> endpoints JSON de la parte 1 (`BOLT-82`) no cambian.

## Decisiones del dueño (2026-11-29)

- **Alcance de la parte 2:** grilla de fotos y videos, subida múltiple con progreso por archivo,
  video por URL y borrado. El texto alternativo y el título se editan en `DASH-02`, no ahora.
- **Menú:** entrada nueva **"Medios"**, justo antes de "Galería". Conviven hasta la parte 3, en
  la que la Galería pasa a usar los Medios y su entrada desaparece.
- **Borrado definitivo:** con confirmación, se borra en Cloudinary y en la base, y se libera el
  cupo. Nada usa todavía un `MediaAsset`. El aviso "este medio se usa en…" llega en la parte 3.
- Siguen vigentes las decisiones del 2026-11-22: video solo como embed y límite por cantidad.

## Contexto verificado (2026-11-29)

- Endpoints de la parte 1: `apps/website/views/media.py` (`media_upload_signature`,
  `media_upload_confirm` y `media_embed_add`, todos POST con `edit_content`). Rutas en
  `apps/website/urls.py:63-65`.
- `MediaAsset` (`apps/website/models.py:777`):
  - `thumbnail_url()` usa el preset `thumbnail` (`f_auto`, 300×200) para imágenes,
    `img.youtube.com/vi/<id>/hqdefault.jpg` para YouTube y `None` para Vimeo.
  - `embed_url()`.
  - **Una HEIC se guarda como `heic`: siempre mostrarla con `thumbnail_url()`, nunca con la URL
    original.**
- Registro de módulos (`apps/tenants/modules.py:94`): el módulo `media` tiene `flag=None`, no tiene
  `menu` y su `limit_field='max_images'` se cuenta con `_usage_media` (solo imágenes). La galería
  usa el **mismo número de tope** con su propio conteo: es transitorio hasta la parte 3.
- `MenuEntry(label, url_name, icon, permiso, orden)`. La Galería usa el orden 50. Los íconos están
  en `templates/dashboard/partials/menu_icon.html` (`image` e `images` ya existen).
- Permisos (`apps/accounts/permissions.py`): `view_dashboard` lo tienen todos los roles;
  `edit_content` y `delete_content` son de `_EDIT` y `_ADMIN`. En plantillas se usa `dash_perms`
  (context processor).
- Patrón de borrado: `gallery_item_delete` en `apps/website/views/gallery.py:227`, con
  `tenant_object_or_404` y POST + redirect + `messages`. `delete_from_cloudinary` está en
  `apps/core/cloudinary_utils.py:610`.
- Pantalla de referencia de estilo: `templates/dashboard/gallery.html` (contador "N de M usadas",
  aviso ámbar de límite) y `partials/gallery_empty.html`.
- **CSP** (`config/settings/security_headers.py:47`):
  - `connect-src` no permite `https://api.cloudinary.com`, así que la subida de `BOLT-84` moriría
    en producción.
  - `img-src` no permite `blob:` ni `https://img.youtube.com`.
  - **Hallazgo:** la vista previa de la Galería actual (`partials/gallery_upload_area.html:36`,
    `URL.createObjectURL`) ya está bloqueada en producción por la falta de `blob:`. Esta card la
    arregla de paso.
- El E2E corre con la CSP real y falla ante cualquier error de consola (`tests/e2e/fixtures.js`,
  `TOOL-09`). El tenant `dash-e2e` y el usuario `owner-e2e` se crean en
  `apps/tenants/management/commands/seed_e2e_tenants.py`.

## Contrato visual

| Estado | Qué ve la persona | Verificación |
|---|---|---|
| Vacío | Ícono, "Todavía no tienes medios", una frase de para qué sirven y (si puede editar) "Las fotos que subas aparecerán aquí" | `e2e: medios vacío muestra el estado vacío` |
| Con medios | Grilla de miniaturas cuadradas (`object-cover`), las más nuevas primero. El video lleva una insignia "Video" y un ícono de play; Vimeo, sin miniatura, muestra un recuadro neutro con el nombre del proveedor | `e2e: medios lista fotos y videos` |
| Contador | "N de M fotos" arriba a la derecha; en ámbar al llegar al tope, con "Borra una para subir otra". Sin tope: "N fotos" | `test_media_dashboard` (Django) |
| Cargando | No aplica en esta card (página renderizada en el servidor) | — |
| Borrar: confirmación | Botón "Borrar" (ícono de papelera con `aria-label="Borrar <título o tipo>"`) visible en hover y **siempre** en pantallas táctiles/móvil. Antes de enviar, un `confirm()` nativo: "¿Borrar este medio? No se puede deshacer." | `e2e: borrar un medio pide confirmación y lo quita` |
| Borrar: éxito | Vuelve a Medios con el mensaje "Medio borrado." y el contador baja | mismo e2e |
| Borrar: error | Si Cloudinary falla al borrar una imagen: **no** se borra de la base, mensaje "No pudimos borrar el archivo. Inténtalo de nuevo." | `test_media_dashboard` (Django) |
| Sin permiso | `viewer`: ve la grilla sin botones de borrar. `editor`: igual (borrar es `delete_content`). POST directo de ambos → rechazado | `e2e: viewer ve medios sin borrar` + Django |

- **375 px:** 2 columnas, botón de borrar siempre visible (no depende del hover), nada queda bajo la
  barra superior del dashboard. **≥ 1024 px:** 4 columnas (5 en `xl`).
- **Teclado:** cada botón de borrar es tabulable, tiene foco visible (`focus-visible:ring`) y un
  nombre accesible.
- **Marca:** solo tokens y clases neutras (`slate`, `amber`); sin hex (`COMP-06` cuenta
  `templates/components/`; aquí aplica la misma regla).
- **CSP:** sin hosts nuevos aparte de los tres de "Qué hacer", paso 4.

## Qué hacer

1. **Vista `dashboard_media`** (GET) en `apps/website/views/media.py`, con
   `@tenant_permission_required('view_dashboard')` y `@module_required('media')`, en la ruta
   `dashboard/media/` con nombre `dashboard_media`.
   - Lista los `MediaAsset` activos de `request.client`, ordenados por `-created_at`.
   - Pasa `media_used = usage_for(client, 'media')`, `media_limit = limit_for(client, 'media')` y
     `media_at_limit`.
   - Template nuevo: `templates/dashboard/media.html`, que extiende `dashboard/base.html`, con un
     parcial por miniatura en `templates/dashboard/partials/media_tile.html`.
   - Deja un contenedor vacío con `id="media-uploader"` arriba de la grilla, **solo** si
     `dash_perms.edit_content`. Lo llena `BOLT-84`.
2. **Vista `media_delete`** (`dashboard/media/<int:asset_id>/borrar/`, solo POST) con
   `@tenant_permission_required('delete_content')` y `@module_required('media')`.
   - Usa `tenant_object_or_404(request, MediaAsset, id=asset_id)`.
   - Para una imagen, `delete_from_cloudinary(str(asset.image))`:
     - Si **lanza** una excepción: no borra de la base, registra el error en el log, muestra
       `messages.error` y redirige.
     - Si Cloudinary responde `not found`: se considera borrado.
   - Para un embed: solo la base.
   - En ambos casos termina con `messages.success('Medio borrado.')` y redirige a
     `dashboard_media`.
3. **Módulo** (`apps/tenants/modules.py`): agrega al módulo `media` el valor
   `menu=(MenuEntry('Medios', 'dashboard_media', 'media', 'view_dashboard', 45),)` y suma
   `dashboard_media` y `media_delete` a `url_names`. Agrega el ícono `media` (foto con un triángulo
   de play) en `menu_icon.html`.
4. **CSP** (`security_headers.py`):
   - `connect-src` + `https://api.cloudinary.com` (subida directa firmada, `BOLT-84`).
   - `img-src` + `blob:` (vistas previas locales; arregla la Galería actual) y
     `https://img.youtube.com` (miniaturas de YouTube).
   - Documenta las tres en el docstring del módulo.
5. **Seed E2E:**
   - En `dash-e2e`: 2 imágenes (`MediaAsset` con un `public_id` ficticio en la carpeta del tenant)
     y 1 embed de YouTube.
   - Usuario `viewer-e2e` (rol `viewer`, mismo tenant, contraseña solo de desarrollo, igual que
     `owner-e2e`).
   - Un tenant aparte `media-vacio-e2e` (tema `default`) con un `owner` propio para el estado
     vacío. Puede reutilizar la contraseña del owner.
   - Ajusta `apps/tenants/tests_seed_e2e.py` si cambia lo que afirma.

## No tocar

- Los endpoints JSON de la parte 1.
- `GalleryItem` y las 6 subidas actuales del dashboard (parte 3).
- `templates/components/`, `templates/themes/ranchocachimba/`, `render.yaml` y `.env`.
- Sin dependencias nuevas.

## Tests de rojo

`apps.website.tests.test_media_dashboard` (archivo nuevo). Sin red: parchea
`delete_from_cloudinary`. Debe fallar contra el código actual.

- La pantalla lista solo los medios del tenant (otro tenant con medios no aparece). El estado
  vacío se muestra cuando no hay ninguno. El contador muestra "N de M" y el aviso de tope.
- `viewer` y `editor` ven la pantalla pero **sin** el formulario de borrar. El `owner` lo ve.
  `#media-uploader` está presente solo para quien tiene `edit_content`.
- Borrar:
  - El `owner` borra (se llama a Cloudinary con el `public_id`, el asset desaparece y el cupo baja).
  - Un embed se borra sin llamar a Cloudinary.
  - Un error de Cloudinary deja el asset intacto.
  - Un asset de otro tenant da 404.
  - `editor`/`viewer` son rechazados.
  - GET da 405.
- El menú del dashboard muestra "Medios" antes de "Galería".
- La CSP (`apps.core.tests.test_security_headers`) incluye los tres valores nuevos.

E2E en `tests/e2e/media.spec.js` (archivo nuevo, con el `test` de `./fixtures`), con los nombres
exactos del contrato visual.

## DoD

- [ ] Pantalla Medios con la grilla, el contador, el estado vacío y el borrado definitivo, aislada
      por tenant y con los permisos del contrato.
- [ ] Cada fila del contrato visual con su verificación en verde.
- [ ] `npx playwright test` en verde (CSP real, cero errores de consola). axe sin violaciones en
      Medios: agrega la pantalla al chequeo de a11y de `dashboard.spec.js`.
- [ ] CSP con `api.cloudinary.com`, `blob:` e `img.youtube.com`, documentada.
- [ ] Cierre documental (ver `_CIERRE.md`):
  - `MOD-01` se **acota**: pantalla y borrado hechos; falta la subida múltiple (`BOLT-84`) y la
    parte 3.
  - Anota `MOD-01 (parte)` en el histórico.
  - Anota el hallazgo de la vista previa de la Galería como arreglado.
- [ ] En `revisar_humano`:
  - "CSP de producción ampliada (`connect-src` api.cloudinary.com, `img-src` blob: e
    img.youtube.com)."
  - "Borrado definitivo en Cloudinary: probar a mano en desarrollo con una imagen real."
