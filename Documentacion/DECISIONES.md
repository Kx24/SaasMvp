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

- **Medios: decir dónde se usa una imagen.** Al intentar borrar una imagen, el aviso "Está en uso en tu sitio. Quítalo primero de la sección o el servicio donde se usa" no dice cuál sección o servicio la retiene. Tras `0028`, las 10 imágenes que los sitios ya usaban quedaron en el pool, cada una referenciada por una fila, y se confunden con imágenes de prueba sin uso. Mostrar "Usada en: Sección X / Servicio Y" en el aviso y en la ficha del asset. → parte del spec de `MOD-01` 3b (junto con el borrado unificado, decisión ④). Verificado en producción (2026-12-13): los 10 assets están referenciados cada uno por una fila, sin compartidos; la foto que no se podía borrar es casi seguro el asset 4 (fondo de la `Section` 4 de andesscale), así que el bloqueo es correcto y no hay bug.

## 2026-12-13 (paquete rápido: home de andesscale.com)

Origen: análisis UI/UX del 2026-12-13 (la home se siente genérica y de plantilla), corregido el mismo día tras revisar cada punto contra el código y `MASTER_PLAN_Y_ARQUITECTURA.md` (raíz del repo). Alcance: **el código del paquete está hecho, desplegado y verificado en producción el 2026-12-13** (cifras del hero `d09ec20`, "< 24 h" `9995860`; ver histórico); quedan los ajustes de contenido del dueño y el punto bloqueado; sin rediseño, sin tocar Servelec ni Rancho Cachimba (en pausa). Verificar en el navegador a 375 y 1280 px (con scroll, por las animaciones de entrada) y con `check_tenant_setup andesscale`. Preferir utilidades Tailwind sobre `style=""`.

**Principio:** la home no publica ninguna cifra ni promesa sin respaldo en el plan o en un contrato.

1. **Dueño, desde el dashboard (sin código), pendiente al 2026-12-13:** dejar un solo "Destacado" (dato `Service.is_featured`, toggle en Servicios; no decide qué servicios se muestran; hoy hay 2) y reemplazar el contenido de la `Section` `about` por el texto elegido el 2026-12-13 (opción 1 adaptada: sin absolutos ni promesas sin respaldo):
   - **Título:** Tecnología cerca de tu negocio
   - **Subtítulo:** Más que una página web, una plataforma para crecer
   - **Descripción** (línea en blanco entre párrafos): "Desde Puerto Montt construimos herramientas digitales para empresas de todo Chile que quieren profesionalizarse sin complicarse. Entregamos sitios seguros desde su base y que tú mismo puedes administrar, pensados para ordenar tu operación y hacer crecer tu negocio." / "Nuestro trabajo no termina el día que publicamos. Te acompañamos en cada etapa: sabes qué estamos haciendo, aprendes a usar tu plataforma y tienes a quién recurrir cuando necesitas resolver algo o seguir evolucionando."
   - Se quitó "rápidos" hasta medir la carga en caliente (6,5 s en móvil en frío), y "siempre" / "total" / "exactamente" porque la mantención no tiene alcance escrito.
2. **Bloqueado: "12 meses de mantención" en el hero.** No se sube hasta que exista la cláusula de alcance de la mantención (incluido / no incluido / tope de horas), pendiente en el plan (§3.4 riesgo 5: sin alcance escrito "se vuelve soporte gratuito ilimitado"). Amplificar la promesa antes de acotarla aumenta ese riesgo; lo publicado en una oferta puede llegar a exigirse (confirmar alcance con abogado). "Pago único, sin suscripción mensual" sí puede destacarse ya.

**Descartado de la versión anterior:** captura del dashboard en el hero ahora (queda obsoleta con `DASH-01`/`02`); "respuesta en menos de 24 h" en cualquier parte de la home (sin respaldo); mover las cifras de `about.html` al hero (duplicaba contenido y obligaba a tocar el componente compartido).

**Fuera del paquete (propuesta, no entra al trimestre):** sección "Proyectos" con Servelec y capturas reales; reemplazar la franja de tecnologías (`tech_stack.html`) por beneficios; captura real del dashboard tras `DASH-02`; rediseño de la home por componentes con verificación en vivo. Evaluar tras `DASH-02`, junto con `COMP-04`/`COMP-05`.

**Deuda anotada en `COMP-04`:** textos fijos en español en el componente compartido `about.html` (eyebrow "Sobre nosotros" y las cifras comerciales de la rama `stripe`); pasarlos a datos de la sección cuando se migre el componente.

**Criterio de hecho:** la home no muestra ninguna cifra sin respaldo; un solo "Destacado"; título de "Sobre nosotros" sin repetir el eyebrow; suite en verde y `ruff` limpio.

## 2026-12-13 (modelo de negocio: a decidir)

Detalle y fuentes en [`MODELO_NEGOCIO.md`](MODELO_NEGOCIO.md) §7–§8. Nada de esto está decidido; se listan para convertirlos en decisiones o cards:

1. **Mantención: una sola promesa.** Esencial dice "2 meses de garantía" y "Hosting por 1 año"; la home y `MASTER_PLAN` §4.4 dicen "12 meses de mantención". Elegir una y alinear `setup_plans.py`, la home y el contrato.
2. **Cláusulas de contrato** de mantención (incluido / no incluido / tope de horas) y reubicación (export estático por defecto, piso de precio). Desbloquea destacar la mantención en el hero.
3. **`renewal_price`:** su `help_text` dice "mensual" y los valores son el 10 % del precio; con renovación anual negociada, decidir si es precio anual de referencia, piso, o se quita.
4. **Beneficios de los planes sin respaldo** (WhatsApp, Google Analytics, soporte telefónico, email corporativo, SEO avanzado, backup diario con restore sin ensayar) y el subdominio `tunegocio.andesscale.cl` (la plataforma está en `.com`): corregir el texto o implementarlos.
5. **Cupo de Medios:** sale de `Client.max_images`, no del plan (andesscale: 100 contra 500 de Enterprise). Decidir cuál manda y si se sincroniza al asignar el plan.
6. **Precios finales** de los planes (hoy con el comentario "Ajustar según tu pricing") y si se publican en la web.

## 2026-12-12 (dependencias)

- **Django 5.2.20** (`6ed00f6`): corrige 7 CVE de 5.2.19. Va en el deploy de la ronda 19.
