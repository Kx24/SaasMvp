# Ronda 21 — estado

Rama `agent/ronda21` · generado por `orchestrate.py` (no editar a mano).

| Card | Maestra | Título | Estado | Tests | Costo USD |
|---|---|---|---|---|---|
| `BOLT-89` | `MOD-01` | MOD-01 3b-1: borrado seguro en un solo camino y "Usada en…" | ✅ DONE | 1103 | 1.25 |
| `BOLT-90` | `MOD-01` | MOD-01 3b-2: el sitio público lee las imágenes desde el pool | ✅ DONE | 1114 | 1.62 |
| `BOLT-91` | `MOD-01` | MOD-01 3b-3: selector de medios (modal con la grilla del pool) | ⏳ TODO |  |  |
| `BOLT-92` | `MOD-01` | MOD-01 3b-4: firma por lote para tandas de más de 30 fotos | ⏳ TODO |  |  |

## Revisar a mano en el PR

- `BOLT-89`: Probar a mano contra Cloudinary real, después de desplegar: quitar la imagen de una Sección con un asset que comparte el archivo. La sección queda sin imagen y el asset sigue en Medios con su miniatura. Es la fila del contrato visual que no tiene e2e.
- `BOLT-89`: Revisar visualmente la franja "Usada en: …" (absolute inset-x-0 bottom-0, bg-white/90) sobre la miniatura en celular, por si tapa el badge o el botón de borrar.
- `BOLT-89`: Texto nuevo visible al cliente: "No se puede borrar: se usa en … Quítala primero desde ahí.".
- `BOLT-89`: Decisión del dev: release_cloudinary_file tiene un parámetro extra raise_on_error. delete_media_asset lo usa para conservar la fila si Cloudinary falla, como hacía antes media_delete.
- `BOLT-89`: Decisión del dev: un GalleryItem de una sección hero se etiqueta "Portada"; los demás, "Galería".
- `BOLT-89`: No se ejecutó gatekeeper con el informe del dev, pero el gate del orquestador sí pasó (strict, rojo confirmado y e2e). Avisar al dueño de no usar "Quitar imagen" en producción hasta desplegar.
- `BOLT-90`: DoD manual: capturas antes/después de las homes de andesscale, servelec y default en <slug>.localhost:8000 a 375 y 1280 px. Las imágenes ahora salen transformadas por preset (about 900x600 c_fill, service_card 600x400 c_fill), así que el recorte puede diferir del original.
- `BOLT-90`: Los templates de servicios y about pasan de la URL original a una con recorte c_fill (preset 'about' y 'service_card'). Mirar con los ojos si algún recorte corta mal las imágenes existentes.
- `BOLT-90`: Revisar que el cierre documental en el kanban (MOD-01: lecturas por el pool hechas) esté en el diff de Documentacion/KANBAN_PROYECTO.md. No lo pude inspeccionar en esta pasada.
- `BOLT-90`: No pude ejecutar git diff con Bash; revisé el diff con PowerShell y los tests con Read, no repetí la suite.

## Hallazgos incidentales

- `BOLT-89`: Al borrar un Client por cascada ya no se limpian en Cloudinary los archivos de sus MediaAsset, porque la señal dejó de cubrir MediaAsset. El spec lo pedía; falta decidir si se necesita una limpieza al dar de baja un tenant.
- `BOLT-89`: canonical_public_id quita todo lo que parezca extensión final. Un public_id con punto en el último segmento, sin extensión real, se normalizaría mal; es un caso improbable.
- `BOLT-89`: clear_image en Sección y Servicio solo actúa si el campo viejo `image` tiene valor. Si la imagen viene solo de `image_media`, no hay forma de quitarla desde ahí; es de la 3b siguiente.
- `BOLT-90`: El informe de fallo e2e del gate solo trae el log del servidor y no el nombre del test ni el error de Playwright, lo que dificulta diagnosticar fallos intermitentes.
- `BOLT-90`: No hay un test de render que verifique que el fondo del hero sale del pool. Solo se prueba get_background_image_url a nivel de modelo.
- `BOLT-90`: hero_section puede venir de otros caminos de contexto además de la vista home. No verifiqué que todos los caminos que lo arman usen select_related('background_media'); en ese caso habría una consulta extra por render, sin error.
