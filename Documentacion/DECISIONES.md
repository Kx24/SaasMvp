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

## 2026-12-13 (paquete rápido: home de andesscale.com)

Origen: análisis UI/UX del 2026-12-13 (la home se siente genérica y de plantilla), corregido el mismo día tras revisar cada punto contra el código y `MASTER_PLAN_Y_ARQUITECTURA.md` (raíz del repo). Alcance: ~1 h de código + ajustes de contenido del dueño; sin rediseño, sin tocar Servelec ni Rancho Cachimba (en pausa). Verificar en el navegador a 375 y 1280 px (con scroll, por las animaciones de entrada) y con `check_tenant_setup andesscale`. Preferir utilidades Tailwind sobre `style=""`.

**Principio:** la home no publica ninguna cifra ni promesa sin respaldo en el plan o en un contrato.

1. **Quitar las cifras del mock del hero.** `templates/themes/andesscale/components/hero.html:105-117` muestra "2.4k usuarios / +32% / 99.9% uptime", inventadas (el uptime es una afirmación que no se puede respaldar). El componente es exclusivo de andesscale. Quitar las cifras: mock sin números o sin mock. **No** poner todavía una captura real del dashboard: `DASH-01`/`DASH-02` cambian esas pantallas este trimestre y la captura quedaría vieja; va después de `DASH-02`.
2. **Quitar "< 24 h" de "Sobre nosotros".** `templates/components/about.html` (bloque `<dl>`, rama `stripe`) presenta "< 24 h" como "dato verificable del modelo comercial", pero ese tiempo de respuesta no está en el plan (§4.4) ni en ningún contrato. Componente compartido, pero inocuo: el `<dl>` está solo en la rama `stripe` y hoy solo andesscale la usa (Servelec usa `blocks`). Ajustar la grilla de 3 a 2 columnas. "1 pago / Sin suscripción mensual" y "12 meses de mantención incluida" sí están decididos (§4.4) y se quedan donde están.
3. **Dueño, desde el dashboard (sin código):** dejar un solo "Destacado" (dato `Service.is_featured`, toggle en Servicios; no decide qué servicios se muestran) y cambiar el título de la `Section` `about` para que no repita el eyebrow fijo "Sobre nosotros".
4. **Bloqueado: "12 meses de mantención" en el hero.** No se sube hasta que exista la cláusula de alcance de la mantención (incluido / no incluido / tope de horas), pendiente en el plan (§3.4 riesgo 5: sin alcance escrito "se vuelve soporte gratuito ilimitado"). Amplificar la promesa antes de acotarla aumenta ese riesgo; lo publicado en una oferta puede llegar a exigirse (confirmar alcance con abogado). "Pago único, sin suscripción mensual" sí puede destacarse ya.

**Descartado de la versión anterior:** captura del dashboard en el hero ahora (queda obsoleta con `DASH-01`/`02`); "respuesta en menos de 24 h" en cualquier parte de la home (sin respaldo); mover las cifras de `about.html` al hero (duplicaba contenido y obligaba a tocar el componente compartido).

**Fuera del paquete (propuesta, no entra al trimestre):** sección "Proyectos" con Servelec y capturas reales; reemplazar la franja de tecnologías (`tech_stack.html`) por beneficios; captura real del dashboard tras `DASH-02`; rediseño de la home por componentes con verificación en vivo. Evaluar tras `DASH-02`, junto con `COMP-04`/`COMP-05`.

**Deuda anotada en `COMP-04`:** textos fijos en español en el componente compartido `about.html` (eyebrow "Sobre nosotros" y las cifras comerciales de la rama `stripe`); pasarlos a datos de la sección cuando se migre el componente.

**Criterio de hecho:** la home no muestra ninguna cifra sin respaldo; un solo "Destacado"; título de "Sobre nosotros" sin repetir el eyebrow; suite en verde y `ruff` limpio.

## 2026-12-12 (dependencias)

- **Django 5.2.20** (`6ed00f6`): corrige 7 CVE de 5.2.19. Va en el deploy de la ronda 19.
