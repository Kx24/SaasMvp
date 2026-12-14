# Ronda 22 — estado

Rama `agent/ronda22` · generado por `orchestrate.py` (no editar a mano).

| Card | Maestra | Título | Estado | Tests | Costo USD |
|---|---|---|---|---|---|
| `BOLT-93` | `DASH-01` | DASH-01: navegación por tareas (Inicio · Publicar · Mensajes · Mi sitio · Ajustes) | ✅ DONE | 1160 | 1.87 |
| `BOLT-94` | `DASH-10` | DASH-10: pulido responsive y a11y del dashboard | ⏳ TODO |  |  |

## Revisar a mano en el PR

- `BOLT-93`: Mirar el menú agrupado en escritorio y móvil: rótulos, enlaces directos de Inicio, Publicar y Mensajes, y el cajón con teclado.
- `BOLT-93`: Textos visibles al cliente: "Publicar" (antes Medios), subtítulo "Tus fotos y videos", títulos de Mensajes y el bloque "Qué sigue" con sus 4 reglas.
- `BOLT-93`: Cambios de contraste en Marca (placeholder del logo footer en text-white sobre fondo oscuro, contadores SEO en slate-500).
- `BOLT-93`: El paso "Sube tus primeras fotos" cuenta cualquier MediaAsset del tenant, no solo imágenes.

## Hallazgos incidentales

- `BOLT-93`: templates/dashboard/service_form.html tiene su propio <h1> duplicado, pero ninguna vista lo usa; no se tocó.
- `BOLT-93`: Quedan para BOLT-94 (DASH-10): el badge "--" de Inicio, el scroll horizontal a 375 px y el warning de `ambient-light-sensor`.
- `BOLT-93`: El dev no pudo correr `npm run build:css`. Usó solo clases Tailwind ya compiladas, pero conviene revisar que el CSS compilado en CI incluya las clases nuevas.
