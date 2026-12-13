# BOLT-88 — `BIZ-02`: renovación anual por plan, cupos desde el plan y beneficios con respaldo

> Card de modelo de datos + texto de planes. Dos migraciones (`orders 0005`, `tenants 0036`).
> Sin UI nueva: solo cambian campos del admin y la lista de beneficios que muestra `/checkout/<plan>/`.

## Contexto verificado (2026-12-13)

- `apps/orders/models.py:65` — `Plan.renewal_price`, `help_text="Precio mensual de renovación (futuro)"`.
  Se usa solo en `apps/orders/admin.py:57` y en `setup_plans.py` (10 % del precio).
- `apps/tenants/models.py:81` — `Client.monthly_fee = DecimalField(..., default=0.00)`, no nullable.
  Se usa solo en `apps/tenants/admin.py:330`.
- `apps/tenants/models.py:86-87` — `Client.max_images = IntegerField(default=100)`,
  `max_services = IntegerField(default=20)`. El comentario de la línea 62 ya anuncia que "que sigan
  al plan es otra card": es esta.
- `apps/tenants/modules.py:181` — `limit_for()` lee `getattr(client, module.limit_field)`
  (`max_services` en `services`, `max_images` en `gallery` y `media`). Galería: mínimo con
  `ClientSettings.gallery_images_limit`. `None` = sin límite; `<= 0` = sin cupo.
- `apps/orders/views_onboarding.py:214-215` copia `plan.max_services`/`plan.max_images` al crear el
  `Client` (segunda fuente de verdad).
- Producción: `andesscale` es Enterprise (`Plan.max_images = 500`) y su `Client.max_images` vale
  100, así que Medios muestra 100.
- `setup_plans.py` **no corre en `build.sh`** (solo `migrate`): sus cambios llegan a producción
  únicamente con `python manage.py setup_plans --force` en el shell de Render.
- `setup_plans.py --force` hace `Plan.objects.filter(slug=...).update(**plan_data)`: pisa lo
  editado a mano en el admin.
- Beneficios: `whatsapp_number` está en el dashboard de Marca (`templates/dashboard/branding.html:252`)
  y en los temas. `ClientSettings.google_analytics_id` (`apps/tenants/models.py:322`) se carga con
  `gtag` en los 3 temas y la CSP lo permite (`config/settings/security_headers.py:65-75`). Solo se
  edita en `/superadmin/`. `has_white_label`, `has_priority_support`, `has_analytics` y
  `has_custom_domain` **no tienen efecto en ningún template ni vista**.
- La lista de beneficios se muestra en `apps/orders/templates/orders/checkout.html:125`
  (`plan.get_features_list`).

## Decisiones del dueño (2026-12-13)

El dev no reabre nada de esta lista.

1. **Renovación: dos valores anuales por plan, sin lectura de suscripción.**
   - `renewal_price_installments`: renovación anual en **2 o 3 cuotas manuales** (al renovar, a 30 y
     a 60 días; sin cargo automático).
   - `renewal_price_upfront`: renovación anual en **un solo pago** al renovar, con descuento.
   - Escala inicial:

     | Plan | Precio inicial | Cuotas (CLP/año) | Pago único (CLP/año) |
     |---|---|---|---|
     | Esencial (sin dominio .cl) | 150.000 | 96.000 | 80.000 |
     | Pro (con dominio .cl) | 250.000 | 120.000 | 100.000 |
     | Enterprise (con dominio .cl) | 450.000 | 180.000 | 150.000 |

   - Todos los precios son **tarifario base interno**: no se publican en la home hasta validar con
     los primeros 3–5 clientes reales.
2. **`Client.monthly_fee` → `Client.custom_renewal_fee`**, `DecimalField(max_digits=10,
   decimal_places=2, null=True, blank=True, default=None)`. Override opcional cuando se negocia un
   valor distinto con un cliente. La migración convierte **todos los `0.00` en `NULL`** antes del
   cambio de nombre: un 0 no puede leerse como "renovación gratis".
3. **Cupos: el plan es la fuente de verdad.** `Client.max_images` y `Client.max_services` pasan a
   `IntegerField(null=True, blank=True, default=None)`: overrides opcionales. Cupo efectivo, siempre
   calculado en lectura, sin sincronizar nada:
   `client.max_images if client.max_images is not None else client.plan.max_images` (igual para
   `max_services`). Se borra la copia de `views_onboarding.py:214-215`.
4. **Beneficios: solo lo que tiene respaldo hoy.** Subdominio `tunegocio.andesscale.com`. Se quitan
   soporte telefónico, soporte prioritario, actualizaciones prioritarias, email corporativo, SEO
   avanzado, backup diario, "sin marca Andesscale", múltiples dominios, diseño 100 % personalizado,
   capacitación incluida, selección de temas premium, "2 meses de garantía" y "Hosting por 1 año".
   Mantención unificada: **12 meses** en todos los planes.

### Precisiones de planificación (2026-12-13, sobre las decisiones 3 y 4)

- **Regla de la migración de cupos:** con plan, un valor **menor o igual** al del plan pasa a `NULL`
  (el cupo efectivo sube o queda igual) y un valor **mayor** se conserva como override. Sin plan
  (`plan_id` nulo), el valor se conserva tal cual. Con "solo los iguales al plan", `andesscale`
  (100 contra 500) no se habría liberado, que es justo lo que pide la decisión. Con esta regla
  ningún cupo efectivo baja, así que la verificación previa de "nadie supera su tope" pasa a ser un
  **informe**: la migración imprime los tenants activos cuyo uso supera su cupo efectivo, sin
  abortar.
- **Sin plan y sin override:** el cupo efectivo cae a las constantes `DEFAULT_MAX_IMAGES = 100` y
  `DEFAULT_MAX_SERVICES = 20` (los defaults actuales), para que un tenant de desarrollo sin plan no
  quede de pronto sin límite ni sin cupo.
- **Lista final de beneficios** (texto exacto para `setup_plans.py`):
  - **Esencial:** "Sitio web profesional autoadministrable", "Diseño responsive",
    "Subdominio gratuito (tunegocio.andesscale.com)", "Logo y colores de tu marca",
    "Formulario de contacto con consentimiento informado y respaldo de mensajes",
    "Enlace directo a WhatsApp", "SEO base (metadatos y datos estructurados)",
    "12 meses de hosting y mantención incluidos", "Soporte por email".
  - **Pro:** "Todo lo del Plan Esencial", "Dominio propio .cl incluido el primer año",
    "Conexión a Google Analytics (la configuramos nosotros)", "Hasta 20 servicios y 100 imágenes".
  - **Enterprise:** "Todo lo del Plan Pro", "Hasta 100 servicios y 500 imágenes".
  - Los flags `has_*` y `available_themes` no cambian (no se borran campos en esta card).

## Qué hacer

1. `apps/orders/models.py`: `RenameField` `renewal_price` → `renewal_price_installments`
   (`help_text="Renovación anual en 2 o 3 cuotas manuales (CLP/año)"`) y campo nuevo
   `renewal_price_upfront` (mismo tipo, `default=0`, `help_text="Renovación anual en un solo pago,
   con descuento (CLP/año)"`). Quitar el comentario "futuro modelo de suscripción". Migración
   `orders 0005`. `apps/orders/admin.py`: fieldset de precios con los tres campos.
2. `apps/tenants/models.py`, migración `tenants 0036` en este orden:
   1. `AlterField` de `monthly_fee`, `max_images`, `max_services` a `null=True, blank=True,
      default=None`.
   2. `RunPython`: `monthly_fee == 0` → `None`; regla de cupos de "Precisiones"; imprimir el informe
      de uso. Reversa: `None` → `0` en la cuota y `None` → valor del plan (o el default) en cupos.
   3. `RenameField` `monthly_fee` → `custom_renewal_fee`.
   Actualizar el comentario de la línea 62.
3. Cupo efectivo en un solo lugar: métodos `Client.effective_max_images()` y
   `Client.effective_max_services()` (override → plan → constante). `modules.py::limit_for` usa el
   efectivo cuando `limit_field` es `max_images`/`max_services`; la galería sigue tomando el mínimo
   con `gallery_images_limit`. Actualizar el docstring.
4. `apps/orders/views_onboarding.py`: quitar `max_services=`/`max_images=` del `Client.objects.create`.
5. `apps/tenants/admin.py`: `custom_renewal_fee` en lugar de `monthly_fee`; `help_text` de los cupos
   y de la cuota: "Vacío = usa el valor del plan".
6. `setup_plans.py`: precios y renovaciones de la tabla, beneficios de "Precisiones". Quitar
   `# Ajustar según tu pricing` y dejar un comentario único: "Tarifario base interno (2026-12-13):
   no se publica hasta validar con los primeros clientes." El resumen final imprime también las dos
   renovaciones.
7. Buscar otros usos (`grep -rn "monthly_fee\|renewal_price\|max_images\|max_services"` en `apps/`,
   `templates/`, `scripts/`) y ajustarlos, tests existentes incluidos.

## No tocar

`templates/themes/ranchocachimba/`, `.env`, la home de andesscale (no se publican precios), el
checkout de Mercado Pago (`PAY-01`), `next_payment_due`/`payment_required.html`, los flags `has_*`.

## Tests de rojo

- `apps.tenants.tests_plan_quota` — cupo efectivo: override gana; sin override usa el plan; sin
  plan ni override usa la constante; `limit_for(client, 'media')` de un Enterprise sin override da
  500; galería sigue tomando el mínimo con `gallery_images_limit`.
- `apps.tenants.tests_billing_migration` — con `MigrationExecutor`: `monthly_fee=0` termina en
  `custom_renewal_fee=None` y `monthly_fee=50000` en `50000`; cupo 100 con plan de 500 → `None`;
  cupo 800 con plan de 500 → 800; sin plan → se conserva; la reversa restaura valores.
- `apps.orders.tests.test_setup_plans` — tras `setup_plans --force`: las tres escalas de la tabla;
  ningún beneficio contiene "andesscale.cl", "telefónico", "prioritari", "corporativo",
  "avanzado", "Backup", "garantía", "Sin marca", "Múltiples", "100%", "Capacitación", "premium";
  Esencial contiene "tunegocio.andesscale.com" y "12 meses".
- `apps.orders.tests.test_onboarding` (caso nuevo) — el `Client` creado por onboarding queda con
  `max_images`/`max_services` en `None` y su cupo efectivo es el del plan.

## DoD

- Tests de rojo en verde, rojo confirmado con `--red-check`.
- `python scripts/gatekeeper.py --strict` en verde; `makemigrations --check --dry-run` limpio.
- Suite en Python 3.11 antes de empujar (ver hallazgo de 2026-11-21 en el kanban).

## Revisar a mano (para el PR y el despliegue)

- Ensayar `orders 0005` + `tenants 0036` en una rama de Neon (método de `CLAUDE.md`), leer el
  informe de uso y comprobar que `andesscale` queda con `max_images = NULL`.
- Tras desplegar: `python manage.py setup_plans --force` en el shell de Render (pisa ediciones
  hechas a mano en el admin de Planes).
- Ver `/checkout/pro/` en local: la lista nueva se lee bien.

## Cierre documental

Fila en `historico/KANBAN_HISTORICO.md`; borrar `BIZ-02` del kanban; `MODELO_NEGOCIO.md` §3 y §7
(puntos 1–5 cerrados); quitar del kanban el hallazgo "el cupo de Medios sale de `Client.max_images`".
