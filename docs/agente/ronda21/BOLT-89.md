# BOLT-89 — `MOD-01` 3b-1: borrado seguro en un solo camino y "Usada en…"

> Primera de cuatro cards de la 3b. Sin migraciones. Corrige un bug vivo en producción (abajo) y
> deja el borrado listo para que el selector (`BOLT-91`) cambie referencias sin riesgo.

## Contexto verificado (2026-12-13)

- **Bug vivo:** tras `website 0028` (desplegada 2026-12-13), cada imagen que el sitio usaba tiene un
  `MediaAsset` (`legacy_import=True`) con el **mismo** `public_id` que el campo viejo. Pero tres
  vistas destruyen el archivo en Cloudinary **sin** consultar `public_id_in_use`:
  - `apps/website/views/sections.py:59-65` (`clear_image` → `cloudinary.uploader.destroy`);
  - `apps/website/views/services.py:79-85` (`clear_image`, igual);
  - `apps/website/views/branding.py:154-156` (Portada: reemplazar `background_image` destruye el
    anterior).
  Quitar o reemplazar una imagen desde Secciones, Servicios o Portada borra el archivo que el asset
  de Medios sigue usando: la ficha queda rota. Además, reemplazar en `sections.py:68-78` y
  `services.py:88-98` no actualiza `image_media`, así que el asset viejo queda "en uso" para
  siempre y no se puede borrar.
- Hay dos caminos de borrado de un `MediaAsset`: la vista `media_delete`
  (`apps/website/views/media.py:218-243`) y la señal `post_delete`
  (`apps/core/signals_cloudinary.py:72`), coordinados con el atributo `_cloudinary_cleaned`.
- `public_id_in_use` (`apps/core/cloudinary_utils.py:652`) recorre 9 campos con `__regex` que
  tolera las dos formas guardadas (`<public_id>` y `image/upload/v123/<public_id>.jpg`). Hallazgo
  del ensayo de `0028`: los assets guardan la forma `image/upload/…` y 5 filas viejas la corta.
- `media_asset_in_use` (`cloudinary_utils.py:678`) responde sí/no; el aviso de `media_delete` no
  dice dónde se usa.

## Decisiones del dueño (2026-12-12/13)

- El borrado se unifica en **un solo camino** durante la 3b (decisión ④ de `DECISIONES.md`).
- El aviso de bloqueo y la ficha del asset dicen **dónde** se usa: "Usada en: Sección X / Servicio Y".
- El botón de borrar de Medios se queda como está.

### Decisiones de planificación (2026-12-13)

- **Normalizar al comparar, no en los datos:** función `canonical_public_id(value)` que quita
  `image/(upload|private|authenticated)/`, `v<n>/` y la extensión. Sin migración de datos.
- `public_id_in_use` se mide con un test que fija el número de consultas (una por campo de
  `_CLOUDINARY_FIELDS`, como máximo). Si se queda en eso, el `__regex` se mantiene.
- Un solo helper decide si un archivo se destruye: `release_cloudinary_file(public_id, exclude)`.
  Destruye solo si `public_id_in_use(..., exclude=...)` es `False`; si Cloudinary falla, registra y
  devuelve `False` sin lanzar.

## Qué hacer

1. `apps/core/cloudinary_utils.py`: `canonical_public_id()`, `release_cloudinary_file()` y
   `media_asset_usages(asset) -> list[str]`, con etiquetas en lenguaje del cliente:
   `Sección «<title o tipo>»`, `Fondo de «<title>»`, `Servicio «<name>»`, `Portada`, `Galería`.
   `media_asset_in_use` pasa a `bool(media_asset_usages(asset))`. Todo filtrado por el `client` del
   asset (las etiquetas nunca muestran filas de otro tenant).
2. Sustituir los tres `cloudinary.uploader.destroy` directos de `sections.py`, `services.py` y
   `branding.py` por `release_cloudinary_file(..., exclude=(Modelo, pk))`, llamándolo **después**
   de guardar la fila con el valor nuevo. Al quitar o reemplazar la imagen, poner también
   `image_media`/`background_media` en `None`.
3. Un solo camino para borrar un `MediaAsset`: función `delete_media_asset(asset)` (en
   `apps/website/media.py`) que verifica el uso, libera el archivo con `release_cloudinary_file` y
   borra la fila. La señal deja de cubrir `MediaAsset` y desaparece `_cloudinary_cleaned`.
   `media_delete` llama a la función.
4. `media_delete` bloqueado: el mensaje pasa a "No se puede borrar: se usa en <lista>. Quítala
   primero desde ahí." (lista con `media_asset_usages`, separadas por " · ").
5. `templates/dashboard/media.html`: en cada ficha con uso, una línea "Usada en: …" (texto pequeño,
   `text-slate-500`, truncado con `title` completo). Sin uso: nada.

## Contrato visual (UI)

| Estado | Qué ve la persona | Verificación |
|---|---|---|
| Ficha sin uso | Igual que hoy; sin línea "Usada en" | `e2e: medios: ficha sin uso no muestra "Usada en"` |
| Ficha en uso | "Usada en: Sección «Sobre nosotros»" bajo la miniatura; en 375 px se trunca sin desbordar | `e2e: medios: ficha en uso dice dónde se usa` |
| Borrar en uso | Mensaje de error con la lista de lugares; la ficha sigue ahí | `e2e: medios: borrar un medio en uso explica dónde se usa` |
| Quitar imagen de una sección | La sección queda sin imagen; el asset sigue en Medios con su miniatura | a mano en el PR (Cloudinary real) |

375 px y ≥ 1024 px sin scroll horizontal; solo tokens y utilidades Tailwind; sin hosts nuevos en la
CSP.

## No tocar

`templates/themes/ranchocachimba/`, `.env`, las subidas viejas (se unifican en 3c), el formulario
de Galería, `public_id_in_use` salvo el uso de `canonical_public_id`.

## Tests de rojo

- `apps.core.tests.test_cloudinary_release` — `release_cloudinary_file` no destruye si otra fila usa
  el archivo en forma corta o larga; destruye si nadie lo usa; un fallo de Cloudinary no lanza;
  `public_id_in_use` hace como máximo `len(_CLOUDINARY_FIELDS)` consultas.
- `apps.website.tests.test_media_usage_safe_clear` — quitar la imagen de una Sección y de un
  Servicio, y reemplazar el fondo de Portada, con un asset que comparte el `public_id`: Cloudinary
  **no** recibe `destroy` y `image_media` queda en `None`. (Hoy falla: es el bug.)
- `apps.website.tests.test_media_usages` — `media_asset_usages` con etiquetas exactas; filas de
  otro tenant no aparecen; `media_delete` en uso responde con la lista en el mensaje; borrar un
  asset sin uso llama a Cloudinary una sola vez y la señal no repite la llamada.

## DoD

Tests de rojo en verde con rojo confirmado; `gatekeeper.py --strict`; e2e del contrato en verde.

## Cierre documental

`KANBAN_PROYECTO.md`: `MOD-01` 3b-1 hecho; quitar de "Hallazgos menores" lo que se cierre. Anotar el
bug en el commit como hallazgo incidental, con el aviso al dueño de no usar "Quitar imagen" en
producción hasta desplegar esta card.
