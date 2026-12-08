# BOLT-85 — `MOD-01` parte 3a de 4: el pool referencia lo que el sitio ya usa (expandir, sin cambiar lo visible)

> **Dependencia:** la ronda 18 (`BOLT-83`, `BOLT-84`) debe estar mergeada en `develop` antes de crear
> `agent/ronda19`. Sin UI nueva: esta card no cambia nada de lo que ve una persona.
>
> **Por qué la parte 3 se parte en 3a / 3b / 3c** (decisión de planificación, 2026-12-08):
> - **3a (esta):** esquema aditivo + migración de datos + guardas de borrado. Reversible.
> - **3b (ronda 20, spec después de ver esta):** todas las subidas y lecturas del dashboard pasan
>   por el pool; selector de medios en las pantallas de Sección, Servicio y Portada.
> - **3c (cierre):** se retiran los `CloudinaryField` viejos (migración destructiva, solo con 3b
>   estable en producción).

## Contexto verificado (2026-12-08)

- `Section.image` y `Section.background_image` (`apps/website/models.py:82-91`), `Service.image`
  (`:211`) y `GalleryItem.image` (`:~520`) son `CloudinaryField` propios. `MediaAsset`
  (`:777`) no tiene dueño; su docstring ya anuncia que en la parte 3 los demás apuntarán a él.
- **Peligro real:** `apps/core/signals_cloudinary.py` conecta `post_delete` en `Section`, `Service` y
  `GalleryItem` (`register_cloudinary_signals`, líneas ~125-165) y llama a `delete_from_cloudinary`
  con el `public_id` de **cada** `CloudinaryField` de la fila. `MediaAsset` **no** está conectado,
  pero `BOLT-83` (`media_delete`) también llama a `delete_from_cloudinary`. Si el pool y un
  `GalleryItem` comparten un `public_id`, borrar cualquiera de los dos **destruye la imagen del
  otro** en Cloudinary, sin posibilidad de recuperarla.
- **Cupo:** `_usage_media` (`apps/tenants/modules.py:165`) cuenta `MediaAsset` del tenant y
  `limit_for` usa `Client.max_images` (transitorio, compartido con la galería). Migrar las imágenes
  existentes al pool **inflaría el uso** y podría dejar a un tenant sobre su tope sin haber subido
  nada.
- Precedente de migración de datos con `get_or_create` y reversa: `0021_migrate_gallery_type_to_owner_fks.py`.
- Última migración de `website`: `0026_mediaasset`.
- Un `CloudinaryField` guarda el `public_id` como cadena; los tests existentes asignan cadenas tipo
  `f'{slug}/gallery/marca'` directo al campo (`apps/tenants/tests_theme_hero_features.py:37`).
  **Verifica contra la base de desarrollo** cómo queda el valor crudo (con o sin versión/extensión)
  antes de decidir cómo copiarlo: la migración debe copiar **el mismo valor**, no reinterpretarlo.

## Decisiones (planificación, 2026-12-08)

- **Expandir/contraer:** los campos viejos **se quedan** y siguen siendo la fuente de lo que dibuja
  el sitio. Esta card agrega referencias, no cambia lecturas. Nada visible cambia.
- **Un `MediaAsset` por `(client, public_id)`:** si dos filas del mismo tenant usan la misma
  imagen, comparten el asset (no se duplica).
- **Referencias nuevas (todas `null=True`, `on_delete=SET_NULL`):** `Section.image_media`,
  `Section.background_media`, `Service.image_media`, `GalleryItem.media`, todas hacia `MediaAsset`
  con `related_name='+'` (no se navega al revés; el conteo de uso se hace con consultas).
- **`MediaAsset.legacy_import`** (`BooleanField`, `default=False`): los assets creados por esta
  migración llevan `True` y **no cuentan** en `_usage_media` hasta la parte 3b. Así ningún tenant
  queda sobre su cupo por la migración. (La 3b decide el cupo definitivo; ver "Pendiente de tu
  decisión" en el cierre.)
- **Regla de borrado compartida:** una imagen de Cloudinary se borra **solo si ninguna otra fila de
  la base la referencia**. La regla vive en una función única y la usan las señales y `media_delete`.
- **`media_delete` rechaza borrar un medio en uso:** si alguna `Section`, `Service` o `GalleryItem`
  lo referencia, no borra y muestra "Está en uso en tu sitio. Quítalo primero de la sección o el
  servicio donde se usa." (sin lenguaje técnico). Un medio sin usos se borra como hoy.

## Qué hacer

1. **`apps/core/cloudinary_utils.py`:** función `public_id_in_use(public_id, exclude=None)` que
   devuelve `True` si **cualquier** modelo con `CloudinaryField` (`Section.image`,
   `Section.background_image`, `Service.image`, `GalleryItem.image`, `MediaAsset.image`,
   `ClientSettings.logo/logo_footer/favicon`, `SEOConfig.og_image`) guarda ese `public_id`,
   **en cualquier tenant** (las imágenes seed pueden repetirse entre tenants), ignorando la fila
   `exclude=(modelo, pk)`. Una sola consulta por modelo. No importes modelos de `apps.website` a
   nivel de módulo (evita ciclos): importa dentro de la función.
2. **`apps/core/signals_cloudinary.py`:** `delete_cloudinary_assets_on_delete` salta el borrado de un
   `public_id` si `public_id_in_use(public_id, exclude=(sender, instance.pk))` es `True`. Registra
   `logger.info` con el motivo. Conecta también `MediaAsset` (hoy no está): al borrar la fila por
   el admin o en cascada (`Client` borrado) se limpia el asset **si nadie más lo usa**. Verifica que
   `media_delete` no llame dos veces a Cloudinary para el mismo asset (la señal y la vista): déjalo
   en **un solo** lugar y apóyate en la señal o en la vista, no en ambos.
3. **Modelos:** los cuatro campos de referencia y `MediaAsset.legacy_import`. Migración
   `0027_…`.
4. **`apps/tenants/modules.py::_usage_media`:** excluye `legacy_import=True`.
5. **Migración de datos `0028_…`** (separada del esquema, con reversa):
   - Para cada `Section`, `Service` y `GalleryItem` con imagen, busca o crea el `MediaAsset`
     `kind='image'`, `client=<el de la fila>`, `image=<mismo valor>`, `legacy_import=True` y
     `is_active=True`, y guarda la referencia.
   - Idempotente: correrla dos veces no duplica assets ni referencias.
   - Salta filas sin imagen y registra cuántas.
   - Reversa: borra **solo** los `MediaAsset` con `legacy_import=True` **que ningún** `Section`,
     `Service` ni `GalleryItem` referencie fuera de esta migración, y limpia las referencias. **No
     llama a Cloudinary** (la reversa de una migración nunca destruye archivos).
   - No importa el modelo real: usa `apps.get_model`, como `0021`.
6. **`apps/website/views/media.py::media_delete`:** aplica la regla "en uso" de las decisiones. Si
   usa `ProtectedError`, el borrado queda atómico; si prefieres una consulta previa, que sea una
   sola función reutilizable.
7. **Test de invariante** que seguirá valiendo en 3b: tras la migración, todo `Section.image`,
   `Section.background_image`, `Service.image` y `GalleryItem.image` no vacío tiene su referencia
   `*_media` y `str(asset.image) == str(campo_viejo)`.

## No tocar

- Las lecturas: `get_image_url`, `get_background_image_url`, los templates y los template tags
  (`get_gallery`, `get_hero_images`). El sitio sigue dibujando desde los campos viejos.
- Las subidas del dashboard (las 6 que llaman `cloudinary.uploader.upload`): son la 3b.
- Retirar los `CloudinaryField` viejos: es la 3c.
- `templates/themes/ranchocachimba/` y `.env`.
- Sin dependencias nuevas.

## Tests de rojo

- `apps.website.tests.test_media_pool_migration` (nuevo; usa `MigrationExecutor` o llama directo a
  la función de migración con el registro real de apps; sigue el estilo de los tests de migración
  de datos del repo si existe alguno, y si no, prueba la función `migrate_forward` importándola):
  - Hacia adelante: crea `Section`, `Service` y `GalleryItem` con imagen, corre la migración y cada
    uno tiene su `*_media` con el mismo `public_id`; el asset es del mismo `client` y
    `legacy_import=True`.
  - Dos `GalleryItem` del mismo tenant con la misma imagen comparten **un** asset.
  - Dos tenants con el mismo `public_id` (imagen seed) tienen **un asset cada uno**.
  - Idempotencia: segunda corrida sin cambios.
  - Filas sin imagen quedan sin referencia y sin error.
  - Reversa: quita los assets importados y no toca los creados por la subida normal
    (`legacy_import=False`).
- `apps.core.tests.test_cloudinary_shared_delete` (nuevo, con `delete_from_cloudinary` simulada):
  - Borrar un `GalleryItem` cuya imagen también usa un `MediaAsset` **no** llama a Cloudinary.
  - Borrar el **último** que usa una imagen sí llama una vez.
  - `public_id_in_use` cuenta entre tenants y respeta `exclude`.
  - Borrar un `MediaAsset` importado (`legacy_import`) que una `Section` aún referencia: la vista
    lo rechaza y no llama a Cloudinary.
- `apps.website.tests.test_media_dashboard` (de `BOLT-83`): sigue verde; agrega un caso de borrado
  rechazado por "en uso".
- `apps.tenants.tests_modules` (o el módulo donde esté el test de `usage_for`): los assets
  `legacy_import` no suben el uso de `media`.

## DoD

- [ ] Migraciones `0027` y `0028` aplican en limpio y se revierten (`migrate website 0026`) sin
      error ni llamadas a Cloudinary.
- [ ] Ningún test existente cambia de resultado; `makemigrations --check` limpio.
- [ ] La regla "borrar solo si nadie más lo usa" vive en **una** función y la usan señales y vista.
- [ ] Los assets `legacy_import` no cuentan en el cupo.
- [ ] El sitio público renderiza **idéntico** (los tests de render de cada tema siguen verdes).
- [ ] Cobertura no baja de `scripts/gate_baseline.json`.

## Cierre documental

- `KANBAN_PROYECTO.md`: acota la fila de `MOD-01` ("parte 2 hecha en la ronda 18; falta 3b: subidas
  y lecturas por el pool y selector de medios; 3c: retirar campos viejos"). Anota la decisión de
  `legacy_import`.
- `historico/KANBAN_HISTORICO.md`: fila `MOD-01 (parte 3a)`.
- **Revisar a mano en el PR:** ensayar `0028` en una rama de Neon con datos reales **antes** de
  desplegar (`DB-02`/`OPS-07`): cuántos assets se crearon y que ninguno tenga `public_id` vacío.
- **Pendiente de tu decisión (para la 3b):** ¿el cupo de medios cuenta también las imágenes que ya
  estaban en el sitio, o solo las subidas desde ahora?
