# Ronda 18 — estado

Rama `agent/ronda18` · generado por `orchestrate.py` (no editar a mano).

| Card | Maestra | Título | Estado | Tests | Costo USD |
|---|---|---|---|---|---|
| `BOLT-83` | `MOD-01` | MOD-01 parte 2a: pantalla Medios, borrado y CSP | ✅ DONE | 1026 | 1.17 |
| `BOLT-84` | `MOD-01` | MOD-01 parte 2b: subida múltiple con progreso y videos por URL | ✅ DONE | 1031 | 1.68 |

## Revisar a mano en el PR

- `BOLT-83`: CSP de producción ampliada (`connect-src` api.cloudinary.com, `img-src` img.youtube.com).
- `BOLT-83`: Borrado definitivo en Cloudinary: probar a mano en desarrollo con una imagen real.
- `BOLT-83`: Contradicción en el spec: el texto dice que `delete_content` es de `_EDIT` y `_ADMIN`, pero en el código es solo `_ADMIN`. Se implementó lo que pide el contrato visual: el editor no ve el botón de borrar y su POST es rechazado.
- `BOLT-83`: El botón de borrar se oculta hasta el hover con `lg:opacity-0` (≥1024 px). Una tablet horizontal de 1024 px o más no lo vería hasta pasar el cursor o enfocarlo, aunque el spec pedía que fuera visible siempre en pantallas táctiles.
- `BOLT-83`: La pantalla no muestra aviso de módulo apagado: `@module_required('media')` responde 404.
- `BOLT-83`: El dev no volvió a correr la suite completa tras arreglar la lista congelada URL_NAMES. El gate sí la corrió en verde (1026).
- `BOLT-84`: Probar a mano en desarrollo, desde el celular, una tanda de 10 fotos (incluida una HEIC) contra Cloudinary real y un video de YouTube y uno de Vimeo. Es el DoD de MOD-01.
- `BOLT-84`: El rate limit de 30 firmas cada 10 min corta una tanda de más de 30 fotos. Decidir si se sube o si se agrega un endpoint de firma por lote.
- `BOLT-84`: Correr `npm run build:css` y revisar a 375 px y a 1024 px o más: botón "Elegir fotos" de 44 a 48 px, pestañas a ancho completo, cola de una columna y zona de arrastre sin tapar la grilla.
- `BOLT-84`: Probar a mano el aviso de beforeunload al salir con subidas en curso.
- `BOLT-84`: Textos visibles al cliente que escribió el dev: "Sin cupo en tu plan", "Se cortó la conexión", "Video agregado", "Ese video ya estaba en tus medios" y el resumen de la tanda.

## Hallazgos incidentales

- `BOLT-84`: static/css/output.css está en .gitignore, no lo compila el gatekeeper y ya le faltaban clases del tile de 2a (lg:opacity-0, xl:grid-cols-5). Hay que correr `npm run build:css` antes de revisar el diseño. El dev usó h-11/h-12 porque min-h-11/min-h-12 no estaban compiladas.
- `BOLT-84`: El aviso "Alcanzaste el límite…" de media.html se renderiza solo al cargar. Tras una tanda que llena el cupo no aparece, aunque la zona de subida sí pasa a "Llegaste al tope".
- `BOLT-84`: Quedan sin cubrir con test de Playwright el beforeunload (el spec lo deja "a mano en el PR") y las vistas de 375 px y 1024 px.
