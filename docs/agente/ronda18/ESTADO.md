# Ronda 18 — estado

Rama `agent/ronda18` · generado por `orchestrate.py` (no editar a mano).

| Card | Maestra | Título | Estado | Tests | Costo USD |
|---|---|---|---|---|---|
| `BOLT-83` | `MOD-01` | MOD-01 parte 2a: pantalla Medios, borrado y CSP | ✅ DONE | 1026 | 1.17 |
| `BOLT-84` | `MOD-01` | MOD-01 parte 2b: subida múltiple con progreso y videos por URL | ⏳ TODO |  |  |

## Revisar a mano en el PR

- `BOLT-83`: CSP de producción ampliada (`connect-src` api.cloudinary.com, `img-src` img.youtube.com).
- `BOLT-83`: Borrado definitivo en Cloudinary: probar a mano en desarrollo con una imagen real.
- `BOLT-83`: Contradicción en el spec: el texto dice que `delete_content` es de `_EDIT` y `_ADMIN`, pero en el código es solo `_ADMIN`. Se implementó lo que pide el contrato visual: el editor no ve el botón de borrar y su POST es rechazado.
- `BOLT-83`: El botón de borrar se oculta hasta el hover con `lg:opacity-0` (≥1024 px). Una tablet horizontal de 1024 px o más no lo vería hasta pasar el cursor o enfocarlo, aunque el spec pedía que fuera visible siempre en pantallas táctiles.
- `BOLT-83`: La pantalla no muestra aviso de módulo apagado: `@module_required('media')` responde 404.
- `BOLT-83`: El dev no volvió a correr la suite completa tras arreglar la lista congelada URL_NAMES. El gate sí la corrió en verde (1026).
