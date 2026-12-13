# DECISIONES

> Decisiones del dueño que aún no son spec. Cada una se convierte en card o spec y se **borra de acá** al hacerlo; lo hecho vive en el histórico. Una entrada = fecha, qué se decidió, por qué, qué card la ejecuta.

## 2026-12-12 (tanda tras la ronda 19)

1. **Firma por lote.** Se agrega un endpoint de firma por lote; no se sube el límite de 30 firmas cada 10 min. *Por qué:* subir el límite abre la puerta a abuso de firmas; el lote resuelve la tanda de más de 30 fotos. → card nueva en la próxima ronda.
2. **Botón de borrar de Medios.** Se queda como está (visible en táctiles, `23ed749`). No se fuerza visible con cursor. → sin card.
3. **`MOD-01` 3b.** Se define solo la forma del selector de medios en Sección, Servicio y Portada. La unificación de las 6 subidas viejas va en 3c, no de una vez. → spec de 3b tras revisar la 3a.
4. **Borrado.** Se unifica en un solo camino durante la 3b (hoy hay señal y vista, con `_cloudinary_cleaned`). Antes se mide `public_id_in_use`, que usa `__regex`. → parte del spec de 3b.
5. **Este archivo.** `DECISIONES.md` existe para dejar decisiones del día y convertirlas en specs. La carpeta se sincroniza con Drive para escritorio.
6. **Siguiente tanda.** `MOD-01` 3b + `DASH-01`. Quedan para después `DASH-07`, `COMP-05`, `BIZ-02`.

## 2026-12-13 (hallazgo tras el deploy de la ronda 19)

- **Medios: decir dónde se usa una imagen.** Al intentar borrar una imagen, el aviso "Está en uso en tu sitio. Quítalo primero de la sección o el servicio donde se usa" no dice cuál sección o servicio la retiene. Tras `0028`, las 10 imágenes que los sitios ya usaban quedaron en el pool, cada una referenciada por una fila, y se confunden con imágenes de prueba sin uso. Mostrar "Usada en: Sección X / Servicio Y" en el aviso y en la ficha del asset. → parte del spec de `MOD-01` 3b (junto con el borrado unificado, decisión ④). Pendiente: confirmar con el dueño qué imagen intentaba borrar (si es de las 10 o un asset sin referencias, que sí sería bug).

## 2026-12-12 (dependencias)

- **Django 5.2.20** (`6ed00f6`): corrige 7 CVE de 5.2.19. Va en el deploy de la ronda 19.
