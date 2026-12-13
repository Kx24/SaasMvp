# MODELO DE NEGOCIO — AndesScale

> Foto del modelo **tal como está hoy** (2026-12-13, actualizada con las decisiones del mismo día), armada solo con lo que ya existe: decisiones del dueño, `MASTER_PLAN_Y_ARQUITECTURA.md` (§3 y §4), el código (`apps/orders/management/commands/setup_plans.py`, `apps/orders/models.py::Plan`, `apps/tenants/modules.py`) y lo que publica la home de andesscale.com. No agrega estrategia nueva. Cada punto dice si está **decidido**, es **propuesta** o está **abierto**. Lo abierto se resuelve en [`DECISIONES.md`](DECISIONES.md).

---

## 1. Qué vende AndesScale

- **Sitios web autoadministrables para pymes chilenas** sobre una plataforma propia multi-tenant (un despliegue sirve a todos los clientes). El cliente edita textos, fotos, videos y servicios desde su dashboard, y recibe los contactos de su formulario. — *Decidido y en producción.*
- **Automatizaciones y scripts a medida** (conectar sistemas, reportes, tareas repetitivas), con el mismo esquema de cobro que los sitios. — *Decidido como oferta (§4.4); sin producto empaquetado todavía.*
- **Ángulo propuesto:** automatización que maneja datos personales de forma segura por diseño; la Ley 21.719 como atributo silencioso que cierra con el cliente sofisticado, no como gancho de miedo (§3.1, §3.2). — *Propuesta; no validada con clientes.*
- **Ubicación y mercado:** Puerto Montt y el resto de Chile (título y SEO del sitio). — *Decidido.*

## 2. Cómo cobra (decidido 2026-09-21, `MASTER_PLAN` §4.4)

- **Pago único** que cubre creación del sitio + **12 meses de mantención**.
- **Renovación anual negociada** según el servicio entregado. **No es suscripción mensual** y no hay cobro automático.
- **Renovación (decidido 2026-12-13, `BIZ-02`):** dos tarifas anuales por plan, **pago único con descuento** o **2–3 cuotas manuales** (al renovar, a 30 y a 60 días). Un valor negociado con un cliente va en `Client.custom_renewal_fee` (hoy `monthly_fee`). Escala en §3.
- **Mantención (decidido 2026-12-13, `BIZ-03`):** 12 meses en todos los planes; soporte correctivo + cambios menores, tope de 2 h mensuales no acumulables, con exclusiones. Borrador en [`BORRADOR_CLAUSULAS.md`](BORRADOR_CLAUSULAS.md), pendiente de abogado.
- Si el cliente no renueva: **export estático** del frontend + descarga de sus medios, sin costo; el formulario deja de funcionar. Migrar el backend o desplegarlo aparte se cotiza como desarrollo a medida, **piso 15 UF** (decidido 2026-12-13).
- Cobro sugerido por proyecto: 50 % al firmar, 50 % contra entrega (§3.3). — *Propuesta.*
- Medio de pago: Mercado Pago integrado en el código; el checkout **todavía no está probado en producción** (`PAY-01`, sigue en sandbox local).

## 3. Planes que existen en el código

Sembrados con `setup_plans` en producción; vinculados a mano a cada tenant (`Client.plan`, FK desde `BIZ-04`).

| Plan | Precio (CLP, pago único) | Renovación cuotas / pago único (CLP/año) | Servicios | Imágenes | Almacenamiento | Temas | Extras (campos) |
|---|---|---|---|---|---|---|---|
| Esencial (`essential`) | 150.000 | 96.000 / 80.000 | 10 | 30 | 50 MB | default | — |
| Pro (`pro`) | 250.000 | 120.000 / 100.000 | 20 | 100 | 200 MB | default, servelec | dominio propio, analytics, soporte prioritario |
| Enterprise (`enterprise`) | 450.000 | 180.000 / 150.000 | 100 | 500 | 1000 MB | default, servelec | lo de Pro + white-label |

- Desde 2026-11-22 **no se venden "páginas"**: un plan = **módulos activables + cuotas de medios y servicios** (`DEUDA-11`, `MOD-00`). — *Decidido.*
- Video solo como embed de YouTube/Vimeo; límite por **cantidad** de archivos (`MOD-01`). — *Decidido.*
- Los precios llevan el comentario `# Ajustar según tu pricing` en `setup_plans.py`: **no hay precio final validado con el mercado**. — **Decidido 2026-12-13:** son **tarifario base interno**; no se publican en la home (se mantiene el llamado a cotizar) hasta validar con los primeros 3–5 clientes reales, después del trimestre.
- **Escala de renovación decidida (2026-12-13), implementada con `BIZ-02` (`BOLT-88`):**

  | Plan | Precio inicial | Renovación en cuotas (CLP/año) | Renovación pago único (CLP/año) |
  |---|---|---|---|
  | Esencial (sin dominio .cl) | 150.000 | 96.000 (ej. 3 × 32.000) | 80.000 |
  | Pro (con dominio .cl) | 250.000 | 120.000 (ej. 3 × 40.000) | 100.000 |
  | Enterprise (con dominio .cl) | 450.000 | 180.000 (ej. 3 × 60.000) | 150.000 |
- **Cupos (decidido 2026-12-13):** manda `Plan.max_images`/`max_services`; los de `Client` pasan a override opcional (vacío = el del plan), calculado en lectura y sin sincronizar.
- Tenants en producción: `andesscale` (Enterprise, sitio propio), `servelec` (Pro), `ranchocachimba` (Pro, trabajo en pausa).

## 4. Ofertas de entrada propuestas (`MASTER_PLAN` §3.5) — *propuesta, no lanzada*

1. **Auditoría de Fugas Operativas** — ~US$150–300, 3–5 días, diagnóstico pagado.
2. **Automatización de un Flujo Crítico** — ~US$800–1.500, 2 semanas.
3. **Fundación de Datos Segura** — ~US$2.000–4.000, 3–4 semanas.

Métrica de decisión propuesta: si la auditoría no convierte a la automatización en ≥ 25–30 %, revisar el cliente objetivo antes de construir la tercera. El trimestre actual (nov 2026 – feb 2027) es **sin captar clientes**, así que estas ofertas no se han probado.

## 5. Costos de operación (compartidos entre todos los tenants)

| Servicio | Situación conocida |
|---|---|
| Render (hosting) | Plan **Hobby**, ~US$7/mes desde 2026-11-25 (antes Pro ~US$29,78). Límites a vigilar: 1 miembro, 2 dominios, 5 GB. |
| Neon (Postgres) | Base de producción. Free: 0,5 GB + 100 CU-hora/mes; pago por uso sin piso. |
| Cloudinary (medios) | Free: 25 créditos/mes compartidos; las transformaciones se agotan antes que el almacenamiento. Sin alerta automática de consumo (`OPS-04`). |
| Zoho Mail (correo transaccional) | ~US$1/usuario/mes. |
| Mercado Pago | Sin costo fijo; comisión por cobro (≈ 2,3–3,2 % + IVA según plazo). |
| Dominio `.cl` | ~$11.828 CLP/año por cliente cuando el plan lo incluye; gestión manual. |

El costo es casi fijo y se reparte entre clientes: la ventaja de margen frente a un hosting por cliente (§4.1). Las cifras de proveedores son de `MASTER_PLAN` §4.1 (2026-09) y del registro de Render (2026-11-25); revisar antes de cotizar.

## 6. Qué promete hoy la home de andesscale.com (2026-12-13)

- "1 pago · Sin suscripción mensual" y "12 meses · De mantención incluida" (bloque "Sobre nosotros").
- Sin cifras inventadas: se quitaron "2.4k usuarios / +32 % / 99.9 % uptime" (`d09ec20`) y "< 24 h de respuesta" (`9995860`), porque no tienen respaldo.
- Principio vigente: **la home no publica ninguna cifra ni promesa sin respaldo en el plan o en un contrato** (`DECISIONES.md`).

## 7. Inconsistencias detectadas

> **2026-12-13:** 1–7 quedaron decididas. 1–5 **cerradas** con `BIZ-02` ([`BOLT-88`](../docs/agente/ronda20/BOLT-88.md), falta desplegar: `setup_plans --force`); 6–7, con el borrador de `BIZ-03` (abogado). La 8 sigue abierta (corrección postergada por el dueño).

1. **Garantía vs. mantención:** la lista de beneficios del Plan Esencial dice "2 meses de garantía" y "Hosting por 1 año", mientras la home y §4.4 dicen "12 meses de mantención incluida".
2. **`renewal_price` dice "mensual":** el `help_text` es "Precio mensual de renovación (futuro)" y los valores son el 10 % del precio. Con el modelo vigente (renovación anual negociada) no está decidido si es un precio anual de referencia, un piso, o sobra.
3. **Subdominio `.cl` vs. dominio real `.com`:** Esencial promete "tunegocio.andesscale.cl"; la plataforma vive en `andesscale.com`.
4. **Cupo efectivo ≠ cupo del plan:** el límite de Medios sale de `Client.max_images` (`apps/tenants/modules.py`), no de `Plan.max_images`. `andesscale` es Enterprise (500 imágenes en el plan) y su pantalla Medios muestra un cupo de 100.
5. **Beneficios sin verificar en el código:** "Integración WhatsApp", "Google Analytics", "Soporte telefónico", "Integración email corporativo", "SEO avanzado". "Backup diario" depende de Neon y el restore no está ensayado (`DB-02`).
6. **"Mantención" sin alcance escrito:** riesgo alto según §3.4 (se vuelve soporte gratuito ilimitado). Bloquea destacarla en el hero.
7. **"Descarga/reubicación" sin soporte técnico:** no existe un sitio autocontenido descargable; hay que acotarlo por contrato (export estático del frontend por defecto) (§4.5).
8. **`MASTER_PLAN` §4.1 desactualizado:** dice Render Pro y Postgres "sin confirmar"; hoy es Render Hobby y Neon.

## 8. Abierto (para decidir)

- Si `/checkout/<plan>/` se oculta mientras no se publiquen precios (hoy es pública y muestra precio y beneficios).
- Google Analytics sin banner de consentimiento de cookies (junto con `LEY-00`).
- Si el checkout de Mercado Pago se activa en producción (`PAY-01`).
- Cuál de las ofertas de entrada (§4) se valida primero, cuando termine el trimestre sin captación.
- Plazo de respuesta de la mantención (el borrador de `BIZ-03` no fija ninguno).

---

**Fuentes:** `MASTER_PLAN_Y_ARQUITECTURA.md` §3–§4 (raíz del repo) · `apps/orders/management/commands/setup_plans.py` · `apps/orders/models.py::Plan` · `apps/tenants/modules.py` · home de producción revisada el 2026-12-13 · `KANBAN_PROYECTO.md`.
