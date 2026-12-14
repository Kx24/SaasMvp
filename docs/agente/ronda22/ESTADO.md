# Ronda 22 — estado

Rama `agent/ronda22` · generado por `orchestrate.py` (no editar a mano).

| Card | Maestra | Título | Estado | Tests | Costo USD |
|---|---|---|---|---|---|
| `BOLT-93` | `DASH-01` | DASH-01: navegación por tareas (Inicio · Publicar · Mensajes · Mi sitio · Ajustes) | ✅ DONE | 1160 | 1.87 |
| `BOLT-94` | `DASH-10` | DASH-10: pulido responsive y a11y del dashboard | ✅ DONE | 1164 | 0.68 |

## Revisar a mano en el PR

- `BOLT-93`: Mirar el menú agrupado en escritorio y móvil: rótulos, enlaces directos de Inicio, Publicar y Mensajes, y el cajón con teclado.
- `BOLT-93`: Textos visibles al cliente: "Publicar" (antes Medios), subtítulo "Tus fotos y videos", títulos de Mensajes y el bloque "Qué sigue" con sus 4 reglas.
- `BOLT-93`: Cambios de contraste en Marca (placeholder del logo footer en text-white sobre fondo oscuro, contadores SEO en slate-500).
- `BOLT-93`: El paso "Sube tus primeras fotos" cuenta cualquier MediaAsset del tenant, no solo imágenes.
- `BOLT-94`: Verificar en el navegador a 375 px que Inicio, Mensajes y Marca se ven bien: el truncado del nombre y la fecha separada en Mensajes, y el nuevo layout de fieldset en Marca.
- `BOLT-94`: Cambio de zona horaria en apps/website/views/branding.py: timezone.localdate() sustituye a timezone.now().date().
- `BOLT-94`: Cambio en Permissions-Policy (settings): solo se quitó ambient-light-sensor.
- `BOLT-94`: El test e2e de Marca quedó en dashboard.spec.js y no en a11y.spec.js como decía el spec; confirmar que está bien.
- `BOLT-94`: El input de archivos de Medios sigue con aria-hidden="true" y tabindex=-1 además del aria-label; axe pasó, pero conviene confirmarlo con un lector de pantalla.

## Hallazgos incidentales

- `BOLT-93`: templates/dashboard/service_form.html tiene su propio <h1> duplicado, pero ninguna vista lo usa; no se tocó.
- `BOLT-93`: Quedan para BOLT-94 (DASH-10): el badge "--" de Inicio, el scroll horizontal a 375 px y el warning de `ambient-light-sensor`.
- `BOLT-93`: El dev no pudo correr `npm run build:css`. Usó solo clases Tailwind ya compiladas, pero conviene revisar que el CSS compilado en CI incluya las clases nuevas.
- `BOLT-94`: Galería (/dashboard/gallery/) sigue sin tocarse, como pide el spec; la entrada del menú sale en BOLT-91.
- `BOLT-94`: El dev no vio rojo para Inicio a 375 px ni para a11y de Marca: esos tests pasaron antes del arreglo. El desborde de Inicio quizá ya estaba resuelto o depende de datos de producción.
