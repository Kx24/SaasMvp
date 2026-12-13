# BOLT-90 — `MOD-01` 3b-2: el sitio público lee las imágenes desde el pool

> Segunda card de la 3b. Sin migraciones ni UI nueva del dashboard. Requisito de `BOLT-91`: sin
> esta, elegir una imagen en el selector no cambiaría nada en el sitio.

## Contexto verificado (2026-12-13)

- `Section.image_media`/`background_media` y `Service.image_media` existen desde `0027`
  (`apps/website/models.py:99-106`, `:230`), pero "las lecturas siguen en los campos viejos".
- `Section.get_image_url`, `get_background_image_url` y `Service.get_image_url`
  (`models.py:155-175`, `:293`) leen solo el campo viejo.
- Los templates públicos leen `X.image.url` directo (URL original, sin presets):
  `templates/components/about.html:56-58,147-150`, `components/services.html:59-64`,
  `landing/home.html:11-12,72-74,94-95`, `themes/andesscale/components/hero.html:82-85`,
  `themes/default/landing/home.html:22-23,89-91,105`. El fondo del hero llega como `bg_url` a
  `components/media_collection.html`/`media_item.html`.
- `MediaAsset.thumbnail_url` (`models.py:874`) ya usa `get_cloudinary_url` con preset.

## Decisiones de planificación (2026-12-13)

- **Orden de lectura:** `*_media` (si existe, está activo y es imagen) → campo viejo → nada. Así
  los sitios se ven igual mientras convivan los dos (los 10 assets `legacy_import` apuntan al mismo
  archivo que el campo viejo).
- Los templates dejan de usar `.image.url` y pasan a métodos del modelo con preset
  (`get_cloudinary_url`): de paso, el sitio público sirve imágenes optimizadas (`f_auto`), que es
  lo que pedía la parte 2 para HEIC.
- Métodos nuevos `has_image()` / `has_background_image()` para los `{% if %}`, porque
  `get_image_url` devuelve un placeholder.

## Qué hacer

1. `apps/website/models.py`: helper privado `_pool_or_field(media, field)` que devuelve el valor a
   pasar a `get_cloudinary_url`. `get_image_url`, `get_background_image_url`, `has_image`,
   `has_background_image` en `Section`; `get_image_url`, `has_image` en `Service`.
2. Templates de la lista de arriba: `{% if x.has_image %}` + `{{ x.get_image_url }}` con el preset
   adecuado (`about`, `service_card`, `hero`). Revisar `data-image` de `services.html`.
3. Vista o context processor que arma `bg_url` del hero: usar `get_background_image_url`.
4. `select_related('image_media', 'background_media')` donde se listan secciones y servicios en
   las vistas públicas (sin N+1).

## No tocar

`templates/themes/ranchocachimba/`, `.env`, templates del dashboard (la vista previa del
dashboard cambia en `BOLT-91`), `GalleryItem` (ya lee por `media`).

## Tests de rojo

- `apps.website.tests.test_pool_reads` — con `image_media` asignado y campo viejo distinto, la URL
  sale del asset; sin `image_media`, del campo viejo; con asset inactivo o embed, cae al campo
  viejo; `has_image` falso sin ninguno; la home de un tenant renderiza la imagen del asset (HTML
  contiene su `public_id`); número de consultas de la home acotado (`assertNumQueries`).

## DoD

Tests de rojo en verde; `gatekeeper.py --strict`; `npx playwright test` en verde. A mano en el PR:
las homes de andesscale, servelec y default en `http://<slug>.localhost:8000/` a 375 y 1280 px
se ven igual que antes (capturas antes/después).

## Cierre documental

`MOD-01` en el kanban: lecturas por el pool hechas.
