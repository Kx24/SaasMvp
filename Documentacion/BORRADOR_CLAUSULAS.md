# BORRADOR — Cláusulas de mantención y fin de servicio (`BIZ-03`)

> **Borrador para revisión legal, no es texto vigente.** Términos decididos por el dueño el
> 2026-12-13. No se publica ni se destaca en el hero ("12 meses de mantención") hasta que un abogado
> lo revise junto con el contrato de encargo de `LEY-07`. Contexto: [`MODELO_NEGOCIO.md`](MODELO_NEGOCIO.md).

---

## Cláusula 1 — Mantención incluida

1.1. El precio del plan incluye **doce (12) meses de hosting y mantención**, contados desde la
publicación del sitio.

1.2. La mantención comprende únicamente:
  a) **soporte correctivo**: corrección de fallas del sitio o de la plataforma atribuibles a
     AndesScale;
  b) **cambios menores de contenido o configuración** que el cliente no pueda hacer desde su panel.

1.3. **Tope:** hasta **dos (2) horas mensuales** de trabajo, en conjunto, para lo descrito en
1.2 a) y b). Las horas **no son acumulables**: las no usadas en un mes no pasan al siguiente.

1.4. **Quedan excluidos** de la mantención, y se cotizan por separado:
  a) desarrollo de nuevas secciones, páginas o módulos;
  b) rediseño gráfico;
  c) redacción de textos, producción de fotografías o de material audiovisual;
  d) soporte derivado del mal uso, la divulgación o la pérdida de credenciales por parte del
     cliente o de sus usuarios.

1.5. Canal: las solicitudes se reciben por correo electrónico. *(Pendiente: plazo de respuesta;
hoy no hay ninguno comprometido y la home no publica uno.)*

## Cláusula 2 — Renovación

2.1. Al vencer los doce meses, el servicio puede renovarse por períodos anuales, en una de dos
modalidades:
  a) **pago único** al renovar, con descuento;
  b) **dos o tres cuotas** cobradas manualmente (al renovar, a 30 y a 60 días), sin cargo
     automático ni suscripción mensual.

2.2. La tarifa de renovación es la vigente del plan contratado, salvo un valor distinto acordado por
escrito con el cliente. *(Tarifario base interno en `setup_plans.py`; no publicado.)*

## Cláusula 3 — Fin de servicio y reubicación

3.1. Si el cliente no renueva, tiene derecho, sin costo adicional, a recibir:
  a) una **exportación estática** del frontend de su sitio (archivos HTML, CSS y JavaScript);
  b) la **descarga de sus archivos multimedia** (imágenes y documentos subidos).

3.2. El cliente declara conocer que en la exportación estática **el formulario de contacto y toda
función dinámica dejan de operar**, por no existir un servidor (backend) que los procese. La
exportación **no incluye** el backend ni el panel de administración.

3.3. Si el cliente solicita migrar el backend, el panel de administración o un despliegue
independiente de la plataforma, el trabajo se cotiza como **desarrollo a medida**, con un **piso
mínimo de quince (15) UF**.

3.4. *(Pendiente, une con `LEY-07`: plazo para pedir la exportación, y devolución o supresión de los
datos personales —mensajes del formulario— al terminar el servicio.)*

---

## Para el abogado

- ¿El tope de 1.3 queda suficientemente acotado para que la "mantención" publicada en una oferta
  no se exija como soporte ilimitado?
- Redacción de 3.2 frente a la Ley 19.496 (protección al consumidor), si el cliente es una persona
  natural o una micro empresa.
- Integración con el contrato de encargo (art. 15 bis, Ley 21.719) de `LEY-07`.
