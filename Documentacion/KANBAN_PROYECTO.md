# KANBAN — AndesScale SaaS

> **Única fuente de verdad del trabajo pendiente.** Lo hecho: [`historico/KANBAN_HISTORICO.md`](historico/KANBAN_HISTORICO.md). Mapa de documentos: [`INDEX.md`](INDEX.md).
> Respaldo de este plan: [`AUDITORIA_PLATAFORMA_2026-11.md`](AUDITORIA_PLATAFORMA_2026-11.md) (plataforma), [`SEGURIDAD.md`](SEGURIDAD.md) (chequeo de seguridad y ley), [`ARQUITECTURA.md`](ARQUITECTURA.md) (cómo funciona).
> **Regla de tamaño:** ~300 líneas máximo. Al cerrar una card: una línea en el histórico y se borra de acá. El detalle largo va a su propio archivo.

---

## 🌙 Retomar aquí (actualizado 2027-01-02)

**📍 `DASH-03a` y `DASH-11` hechas (2027-01-02)**, sin mergear ni desplegar; sin migraciones. Ramas encadenadas: `feature/DASH-03a-servicios-htmx` (incluye el kanban del 2026-12-29) → `feature/DASH-11-foto-en-uso`; el PR de la segunda trae las dos. **Llevan el arreglo del año en dos tests** (`© 2026` fijo): sin él, la CI falla en cualquier rama desde el 1 de enero. **Sigue `DASH-03b`** (fotos y mensajes) con `partials/htmx.html`. Al desplegar, el dueño puede quitar desde Publicar las dos fotos de andesscale que reportó (medios 9 y 11).

**📍 Estado (2026-12-29):** **producción al día con `develop`**: `main` = `452c3ea` (PR #43), desplegado y revisado desde fuera. Incluye `DASH-12` completo (a, b, c, d) y `PERF-05`. 1249 tests en verde, sin migraciones pendientes. En vivo, el hilo principal de la home de AndesScale quedó en 0–1 % (antes 17 %). La base vive en Neon `Andesscale-Oregon` (`us-west-2`); la de Virginia queda en solo lectura como respaldo hasta el 2027-01-10. **Falta la prueba del dueño en el celular:** los accesos rápidos de Inicio, el aviso de cambios sin guardar, un mensaje con WhatsApp y la fluidez de la home.
**▶️ Siguiente (orden aprobado el 2026-12-29):** `DASH-03a` ✅ → `DASH-11` ✅ → `DASH-03b` (fotos y mensajes). **Del lado del dueño:** mover el DMARC de `andesscale.com` de `@` a `_dmarc`, subir el de Servelec a `quarantine` a mediados de enero de 2027 si los informes salen bien, y poner `develop` como rama por defecto en GitHub.

**Estado anterior (2026-12-13):** `main` = `26fb6c0` (PR #21), Manual Deploy hecho por el dueño y verificado en vivo. Incluye rondas 18 y 19 (`BOLT-83`…`87`: Medios, subida múltiple, video por URL, pool de medios `MOD-01` 3a, rate limit y TOTP de `/superadmin/` con TOTP **apagado**), Django 5.2.20 (`6ed00f6`, 7 CVE) y el paquete rápido de la home (hero sin cifras inventadas `d09ec20`; "Sobre nosotros" sin "< 24 h", columnas alineadas `9995860`). 1076 tests en verde. Antes del deploy, producción corría `39cabaf` (PR #12, 2026-12-08). La rama por defecto de GitHub sigue siendo `main`.
**Sesión 2026-12-13 (resumen):** ① ensayo de `website 0028` en la rama de Neon `ensayo-media-pool` aprobado (10 assets, 0 vacíos, 0 sin referencia, 0 duplicados; reversa e idempotencia OK). Hallazgo: el asset guarda la forma canónica `image/upload/…` y 5 filas viejas la corta; misma imagen, `public_id_in_use` acepta ambas; normalizar en la 3b (decisión ④). ② `config/settings/development.py` ignora `DATABASE_URL` (documentado en `CLAUDE.md` con el método de ensayo contra Neon). ③ Revisión con Playwright (solo lectura) del sitio y del dashboard en producción: público sano (cabeceras, SEO, `/health/` 200 sin 301); pulido del dashboard en `DASH-10`. ④ Análisis UI/UX de la home: genérica de plantilla; paquete rápido ejecutado, rediseño fuera del trimestre (`DECISIONES.md`). ⑤ [`MODELO_NEGOCIO.md`](MODELO_NEGOCIO.md) creado: foto del modelo actual con 8 inconsistencias abiertas.
**Registro (2026-12-08):** `CONS-16`/`CONS-17` en producción. Hallazgo `ace7bc6`: la CI no tiene `CLOUDINARY_CLOUD_NAME`; un test que dependa de URLs de Cloudinary debe fijar el `cloud_name`.
**`SRV-01` (2026-12-26):** ✅ en producción. el hero de Servelec salía vacío porque su `Section` tiene `slot_key='empty'` (default del modelo; `BOLT-19` corrigió las altas nuevas, no las filas existentes) y la foto está en `image`, que el tema no dibujaba. Ahora el tema fija el slot `hero`, usa `image` si no hay `background_image` y tiene textos por defecto. Sin migración.
**Antes (2026-11-28):** **Para no repetir `CONS-14`:** probar en local con la CSP de producción (`DEV_CSP=1 python manage.py runserver`); desde `TOOL-09` el E2E ya corre con ella. Deuda `SEC-20` en `SEGURIDAD.md`.
**🔧 Pendientes del dueño (a mano):**
- **Contenido (dashboard de andesscale):** pegar el texto nuevo de "Sobre nosotros" (está en `DECISIONES.md`; en producción sigue el viejo); dejar un solo "Destacado" (hoy 2); borrar spam y datos de prueba de Mensajes; cambiar el correo del usuario `admin` (`admin@example.com` no existe). La foto "cielo nocturno" de Medios es el fondo de la `Section` 4: quitarla desde Secciones antes de borrarla.
- **Pruebas tras el deploy de la ronda 19:** `BOLT-84` desde el celular (10 fotos con una HEIC + video YouTube y Vimeo contra Cloudinary real: es el DoD de `MOD-01`); borrar en Cloudinary una imagen real **sin uso**; aviso `beforeunload`; login real en `/superadmin/` (`SecureAdminConfig`). Ya verificado el 2026-12-13: `/superadmin/login/` 200, `/health/` 200 en `www`, Medios y dashboard sin errores de consola, bloqueo de borrado de una imagen en uso.
- **Encender el TOTP (`SEC-13`), en este orden:** `python manage.py otp_enroll <usuario>` en el shell de Render → guardar los 10 códigos de respaldo fuera del repo → dejar otra sesión de admin abierta → `ADMIN_OTP_REQUIRED=true` en Render. Si quedas fuera: apagarlo y redesplegar (`SEGURIDAD.md` §1.1).
- **Render:** confirmar que el Health Check Path del servicio es `/health/`; crons `contact-digest` y `send-pending-emails` (`OPS-06`; sin el primero no corre la purga de `LEY-03`); borrar `saasmvp-staging`; `DB-02` restore cronometrado; smoke test de `CONS-01` con usuarios por rol; probar contacto con consentimiento y correo real, y la portada de Servelec. Checkout sandbox sigue en local (`PAY-01`).
- **Neon:** borrar las ramas de ensayo `ensayo-media-pool`, `staging-ensayo` y `ensayo-deploy` (`pre-deploy-2026-11` se conserva). Proyecto de Virginia (`Andesscale`): conservarlo en solo lectura hasta el 2027-01-10 como mínimo; después decidir si se borra.
- **GitHub:** rama por defecto → `develop`; protección de ramas en `main`/`develop` (exigir PR); borrar `agent/ronda15`…`agent/ronda19`, `chore/reorganizar-documentacion`, `feature/Mejora_Login`, `feature/dns-check` (dejar `feature/RanchocachimbaEtapa1`). Resto de `SEC-16`.
- **Negocio:** modelo decidido el 2026-12-13 (`DECISIONES.md`). Llevar `BORRADOR_CLAUSULAS.md` + `LEY-07` al abogado (bloquea "12 meses de mantención" en el hero); decidir si se oculta `/checkout/<plan>/` mientras no se publiquen precios y el banner de cookies para Google Analytics (`MODELO_NEGOCIO.md` §8).
- **Drive/Gemini:** `Documentacion/` se sincroniza con Drive para escritorio. `KANBAN_PROYECTO.txt` está ignorado en git: probar si Gemini lee el `.md`; si no, regenerar el `.txt` al cierre.
**🧭 Decisiones vigentes (detalle en [`DECISIONES.md`](DECISIONES.md)):** botón de borrar de Medios se queda; `MOD-01` 3b = forma del selector + borrado en un solo camino + "Usada en…" en Medios; las 6 subidas viejas se unifican en 3c; siguiente tanda `MOD-01` 3b + `DASH-01` (con `DASH-10`).
**Hallazgos menores sin arreglar:** el aviso "Alcanzaste el límite…" de `media.html` no aparece tras una tanda que llena el cupo; `BOLT-86` fuerza una contraseña aleatoria con el límite alcanzado (genera un intento fallido real); el login OTP elige TOTP o respaldo por la forma del token (6 dígitos = TOTP); los tests de `BOLT-87` usan un proxy perezoso de modelos de `django_otp`, mirar que no oculte nada.
**Al empezar la próxima sesión:** ronda 20: `BOLT-88` (`BIZ-02`) implementada, falta ensayar `orders 0005` + `tenants 0036` en una rama de Neon y correr `setup_plans --force` tras desplegar. Falta escribir los specs de `MOD-01` 3b (selector de medios, firma por lote, borrado unificado y normalización del prefijo, "Usada en…"; el cupo ya no va acá, va en `BIZ-02`) y de `DASH-01` + `DASH-10`; revisar con el dueño los pendientes de arriba.

**Despliegue base (2026-11-27):** Build Command `./build.sh`; orden aprendido: **`setup_plans` después de `migrate`** (por `orders 0004`) y vincular cada `Client` a su `Plan` a mano. Planes sembrados: `ranchocachimba`→pro, `servelec`→pro, `andesscale`→enterprise. 2FA activo en Neon y Render. Cerrada `OPS-07`; siguen abiertas `CONS-01` (smoke test en vivo) y `DB-02` (restore cronometrado).

**Foco del trimestre (nov 2026 – feb 2027), sin captar clientes:** ① consolidar la plataforma (módulos reutilizables + dashboard profesional estilo Instagram/Gmail), ② ciberseguridad, ③ Ley 21.719 (**ya no es prioridad**: vigencia postergada al 15-oct-2027, ver nota en "Retomar aquí").

**Decisiones vigentes:** composición de página `MOD-00` opción A ahora, B después (`MOD-02`). Consolidación y seguridad primero; la ley 21.719 pasó a segundo plano al postergarse su vigencia al 15-oct-2027 (2026-11-18). Matriz de roles de `DASH-04` confirmada, el editor sigue por defecto.

**Estado (2026-11-15, superado por el despliegue del 2026-11-27):** rondas 3 a 7 del agente mergeadas en `main` (PR #3) y `develop` igualada a `main`. Auto-Deploy sigue en Off. Cerradas: `LEY-01`, `DASH-04`, `SEC-06`, `SEC-10`, `SEC-14`, `CONS-04`/`05`/`06`/`07`, entre otras (detalle en `historico/KANBAN_HISTORICO.md` y `docs/agente/ronda*/`).
**Ensayo `OPS-07` hecho (2026-11-15):** rama de Neon `staging-ensayo` + servicio temporal `saasmvp-staging` desplegado desde `main` (5a2c734) con `./build.sh`. Build de 1 min, migraciones sin error, login, subida de imagen (`pillow` 13), `/privacidad/`, borrado de servicio y admin OK. Hallazgo: el Build Command de Render **no usaba `build.sh`** y sin él no se compila `output.css` (sitio sin estilos). Pendiente del ensayo: contacto con consentimiento y correo, checkout sandbox, portada de Servelec (`DEUDA-08`).
**Hecho en Render:** `FIELD_ENCRYPTION_KEY` creada y cargada, 2FA activo, Environment Group `saasmvp-shared`. **Aún sin crear:** crons `contact-digest` y `send-pending-emails` (`OPS-06`); sin el primero la purga de 365 días (`LEY-03`) no corre en producción.

**Pendiente tuyo:** ver "Pendiente tras el despliegue" arriba; además, revisión legal de los textos de privacidad antes del 15-oct-2027 (ya sin urgencia).

**Ritmo:** 2 días/semana × 4–5 h. Card que no entra en 2 h se parte. Rondas del agente: `orchestrate.py` + `claude -p` (Sonnet 5.5) sobre ramas `agent/*`; tú revisas el PR a `develop`.

**⚖️ Cambio de calendario legal (2026-11-18):** prórroga a **15-oct-2027** despachada por el Congreso (informada por el dueño el 2026-11-18; confirmar la publicación en el Diario Oficial). La Ley 21.719 pasa de 1-dic-2026 a 15-oct-2027: las cards `LEY` bajan a P3 y salen del camino de diciembre-febrero. **Lo ya hecho se queda** (consentimiento, política, retención y purga, aviso previo, `DataSubjectRequest` y `data_subject`; todo es mejora de producto y no se revierte). **Pendiente de la ley, para el segundo semestre de 2027:** `LEY-09` (verificación de identidad y huecos de `LEY-02`), `LEY-05` (registro de tratamientos), `LEY-06` (brechas), `LEY-04` (proveedores), `LEY-07` (contrato de encargo, con abogado), la revisión legal de la política (`LEY-00`) y el cron de purga (`OPS-06`, que sigue valiendo como operación). Plan sugerido: retomarlas entre julio y septiembre de 2027 para llegar con margen; si el texto de la ley o la instrucción de la Agencia (art. 14 septies) cambian, reevaluar entonces. La política publica la fecha `PRIVACY_POLICY_DATE = 1 de diciembre de 2026`: es la fecha de la versión del texto, no de vigencia legal; ajustarla al publicar de verdad.

**Rondas 8 a 14 (2026-11-16/21), cerradas en `agent/ronda8` … `agent/ronda14` (encadenadas), 938 tests:** 8: `CONS-11`/`12`, `SEC-18`, `COMP-03`, `DEUDA-09`, `FLOW-04`, `TOOL-04`, `DOC-01`. 9: `LEY-03`, `LEY-02` (`/privacidad/solicitud/`, comando `data_subject`), `LEY-08`, `OPS-04`. 10: `CONS-08`, `CONS-09`, `BIZ-01`, `DASH-05`. 11: `COMP-02` (árbol de temas, migración de datos `0031`) y `COMP-01` (componentes compartidos). 12: `DASH-06` (+ `DASH-08` obsoleta), `TOOL-08`, `DEUDA-12`, `SEC-15` (`Runbook_Incidentes.md`). 13: `DASH-09`, `DEUDA-13`, `OPS-05` (`/health/`), `CONS-13`. 14: `DEUDA-14`. Detalle y puntos a revisar a mano en `docs/agente/ronda8..14/ESTADO.md`. **Se acabó lo que puede ir desatendido sin una decisión tuya.**

**Rondas 8 a 14 mergeadas en `main` el 2026-11-21 (PR #4 y #5 desde `agent/ronda14`, CI verde) y `develop` igualada a `main` con merge local; producción (Render) sigue sin desplegar.** Antes de desplegar, a mano: ① mirar en el navegador (`http://<slug>.localhost:8000/`, no `localhost` a secas) las homes de andesscale, servelec y default, el navbar a 375 px, footer, contacto y hero de Servelec, y que ninguna home use `hero_overlay.html` (borrado en `DEUDA-12`); ② revisar `MercadoPagoError` sin envolver, el reset de contraseña acotado al tenant, `data_subject erase` (irreversible, usar `--dry-run`) y los límites de plan ya activos (revisar clientes sobre su tope); ③ ensayar la migración `0031` en una rama de Neon. **Al desplegar:** Health Check Path `/health/` en Render (verificar que no reciba 301 por `SECURE_SSL_REDIRECT`) y revisar `Plan.available_themes` en Neon (planes con solo `default` ahora ofrecen `themes/default`).

**Hallazgo incidental (2026-11-21, commits `6b5d123` y `2af917d`):** la CI (Python 3.11 en Linux) fallaba en 4 tests de `test_template_tags` que pasaban en local (3.13): `Path / SafeString` lanza `TypeError` en 3.11, y `str()` no desenvuelve un `SafeString` (`SafeData.__str__` devuelve `self`); se usa `str.__str__`. Además, `recent_contacts` ordenaba solo por `created_at` y empataba en relojes gruesos (Windows): se agregó `-id`. **Para no repetirlo, correr la suite en 3.11 antes de empujar:** `uv run --no-project --python 3.11 --with-requirements requirements-dev.txt python manage.py test apps` (~4 min). Alta de `SEC-19` abajo.

**Ronda 15 (2026-11-22, 3/3, 940 tests, ~1,75 USD, CI verde), en `agent/ronda15`, sin PR todavía:** decisiones del dueño del 2026-11-22 ejecutadas: `DEUDA-15` (`create_tenant` borrado), `DEUDA-16` (`TenantSectionsSitemap` quitado, `/sitemap-sections.xml` da 404), `DEUDA-11` (`max_pages` borrado de `Client` y `Plan`; migraciones `orders 0004` y `tenants 0032`, los valores guardados se pierden). `DEUDA-10` descartada: `check_tenant_setup` sigue siendo el gate de QA previo a publicar. **A mano en el PR:** `tests_seoconfig_model.py` es un archivo de tests que el spec no pedía (fija que `telephone`/`address` no salen en el JSON-LD: cambiará con `DEUDA-18`); cobertura total 90,27 → 90,10 % y `orders` 92,41 % contra baseline 92,46 % (dentro de la tolerancia de 0,2). **Al desplegar:** ensayar `0031`, `orders 0004` y `tenants 0032` juntas en una rama de Neon. **Criterio vigente para el resto (2026-11-22):** `SEC-13` es la más urgente (P1): `django-otp` + `apps/core/rate_limit.py` en el login de `/superadmin/`, después del dashboard y antes de abrir clientes nuevos. `DASH-07` (P2) va con `DASH-01`/`DASH-02`: luminancia relativa del primario y texto `#FFFFFF`/`#111827` si no llega a 4.5:1. `COMP-04` (P3) solo con Servelec o Rancho Cachimba a la vista. `MOD-01` es la próxima pieza a bajar a spec.

**Tanda de decisiones 2 (dueño, 2026-11-22):** ① **ronda 16** con `DEUDA-18`, `SEC-19`, `DEUDA-17` y `BIZ-04`; baseline de `orders` recalibrado a 92,41 % (hecho a mano en `scripts/gate_baseline.json`). ② **Planes:** no se venden "páginas": un plan es **módulos activables + cuotas de medios y servicios** (`MASTER_PLAN` §4.3 ya ajustado). ③ **`Client.plan` pasa a FK de `Plan` ahora**, con migración y antes del despliegue (`BIZ-04`). ④ **`MOD-01`:** video solo como embed de YouTube/Vimeo (nada de video en Cloudinary); límite por **cantidad** de archivos, con tope técnico por peso; en 3 partes: (1) modelo + subida firmada, (2) UI multiarchivo, (3) migración de imágenes existentes y templates. ⑤ **Despliegue a producción justo después de mergear la ronda 16 y antes de `MOD-01`**; el dueño activa 2FA (`SEC-16`) antes. ⑥ `PREV-00`: **alta manual** con `add_preview_domain`, wildcard descartado por ahora.

**▶️ Próximo:** ver "Retomar aquí" (arriba): configuraciones, decisiones y la siguiente tanda; `MOD-01` 3b/3c y `DASH-01`.

---

## 📖 Diccionario

### Prefijos de cards (activos)
| Prefijo | Significa | Ejemplo |
|---|---|---|
| `CONS` | **Consolidación**: ordenar y endurecer lo que ya existe, sin funcionalidad nueva | separar `views.py`, borrar rutas duplicadas |
| `COMP` | **Componentes**: piezas de template compartidas entre temas (`templates/components/`) | un solo `cta.html` para todos los temas |
| `MOD` | **Módulos**: funcionalidad que se activa por cliente o plan, con modelo + dashboard + componente público | Media, galería, testimonios |
| `DASH` | **Dashboard** del cliente: navegación, flujos, interacción, roles | flujo "Publicar" |
| `PERF` | **Rendimiento**: velocidad medida, en el servidor o en el navegador | login más rápido |
| `UX` | **Experiencia del sitio público**: navegación y diseño fuera del dashboard | menú móvil |
| `SEC` | **Ciberseguridad**: hallazgos y controles técnicos | admin por tenant, cifrado |
| `LEY` | **Ley 21.719** de datos personales: consentimiento, derechos, retención, contratos | página de política |
| `DB` | Base de datos: backups, índices, ramas de Neon | restore probado |
| `OPS` | Operación e infraestructura: Render, DNS, crons, monitoreo | cron de correos |
| `PAY` | Pagos (MercadoPago) | pasar a producción |
| `FLOW` | Flujo comercial y onboarding de clientes | autoservicio |
| `BIZ` | Negocio y contratos (puede no tocar código) | cláusulas |
| `MAIL` | Correo: entregabilidad y plantillas | SPF/DKIM |
| `PREV` | URL temporal `<slug>.andesscale.com` | wildcard |
| `DEUDA` | Deuda técnica sin urgencia | código muerto |
| `DOC` | Documentación | README |
| `TOOL` | Herramientas de desarrollo | escáneres |
| `RC` | Cliente Rancho Cachimba (en pausa) | landing |

**Prefijos históricos** (solo en el histórico, no crear cards nuevas): `AUD` auditoría 2026-08 · `MED` mediano plazo · `DS` design system · `BUG` · `BOLT` / `PILOT` piloto agéntico · `RC-BOLT` hero de Cachimba.

### Términos
| Término | Definición |
|---|---|
| **Tenant** | Un cliente con su sitio. En código: `Client`; en un request: `request.client` |
| **Tema** | Carpeta de templates que define el aspecto de un sitio (`themes/default`, `themes/servelec`) |
| **Componente** | Trozo de template reutilizable que se incluye con `{% include %}` |
| **Slot** | Hueco de un componente que un tema rellena pasando la ruta de otro template |
| **Módulo de funcionalidad** | Capacidad activable (galería, contacto, medios): datos + pantallas del dashboard + componente público |
| **Bloque de página** | Unidad visual de la home (hero, about, stats…). Hoy fija por tema |
| **Registro de módulos** | Lista central en código que declara cada módulo: nombre, flag, límites, URLs, entrada de menú, componente |
| **Preset** | Transformación de Cloudinary con nombre (`hero`, `thumbnail`…) |
| **Gate** | Verificaciones obligatorias antes de cerrar una card o desplegar |
| **DoD** | *Definition of Done*: condición verificable para dar una card por cerrada |
| **Hallazgo incidental** | Bug real encontrado fuera del alcance de la card; se arregla ahí y se anota |
| **P0–P3** | Prioridad: crítica · alta · media · baja |
| **S / M / L / XL** | Esfuerzo: <2 h · ~medio día · 1–2 días · >2 días (partir antes de empezar) |
| **D1, D2…** | Día de trabajo del plan (4–5 h), no día calendario. **Bloque A / B**: sus dos mitades |

---

## 🗓️ Plan de ejecución

### Fase 0 — Cerrar lo pendiente (D1)
| Día | Bloque A | Bloque B |
|---|---|---|
| D1 | `CONS-01` 🟡 Push de `develop` + smoke test de producción | `SEC-10` ✅ Dependencias al día + `pip-audit` |

### Fase 1 — Seguridad y ley mínima (D2–D5; la parte de ley ya no tiene fecha límite en 2026, ver "Retomar aquí")
| Día | Bloque A | Bloque B |
|---|---|---|
| D2 | `SEC-06` ✅ Credenciales SMTP/API cifradas | `SEC-06` ✅ (continúa: migración de datos y clave en Render) |
| D3 | `SEC-08` ✅ Un solo login (+ open redirect de `next`) | `CONS-04` ✅ Borrar rutas legacy |
| D4 | `LEY-01` ✅ Consentimiento en contacto y onboarding | `LEY-01` ✅ Página de política de privacidad (contenidos del art. 14 ter) |
| D5 | `SEC-14` ✅ + `SEC-17` ✅ Salidas sin escapar y comentarios DEBUG | `LEY-05` + `LEY-06` ⏸️ diferidas a 2027 (vigencia 15-oct-2027) |

### Fase 2 — Consolidación (D6–D11, diciembre)
| Día | Bloque A | Bloque B |
|---|---|---|
| D6 | `DB-02` 🟡 Backup de Neon con restore probado (+ `DB-03`) | `SEC-12` ✅ Integración continua con el gate |
| D7 | `CONS-02` ✅ Documentación al día (Neon, `CLAUDE.md`, README) | `DEUDA-08` ✅ Portada sin titular por defecto |
| D8 | `CONS-06` ✅ `TenantOwnedMixin` | `DASH-04` ✅ Roles con efecto |
| D9 | `SEC-05b` ✅ + `DEUDA-06` ✅ Restos del admin y código muerto | `CONS-07` ✅ Separar `views.py` |
| D10 | `CONS-08` ✅ Registro de módulos (opción A) | `CONS-08` ✅ (continúa) |
| D11 | `CONS-09` ✅ Menú del dashboard desde el registro | `CONS-05` ✅ Flags sin módulo |

### Fase 3 — Módulos y dashboard (~20 días, enero–febrero 2027)
Orden: `COMP-02` ✅ (1 d) → `COMP-01` ✅ (2 d) → `MOD-01` Media (5 d) → `DASH-01` (1 d) → `DASH-02` (4 d) → `DASH-03` (2 d) → `DASH-05` ✅ (1 d) → `SEC-13` ✅ + `SEC-15` ✅ (2 d). Las cards `LEY` quedan fuera de esta secuencia (P3, segundo semestre de 2027).
Después: `MOD-02` (opción B) y Rancho Cachimba — **no antes de marzo de 2027** (la meta anterior de mediados de febrero no cabe).

Las estimaciones no están medidas; recalibrar al cerrar cada fase.

---

## 🚧 Bloqueado — espera una decisión o insumo tuyo

| ID | Qué falta |
|---|---|
| `LEY-00` | Ubicar `Informe_Cumplimiento_Ley21719.md` (lo cita `MASTER_PLAN` §1.4, no está en el repo). Ya no bloquea: el texto de la ley está en `Documentacion/`. Sí conviene que un abogado revise la política (`LEY-01`) y el contrato (`LEY-07`) |
| `SEC-16` | Activar 2FA en Cloudinary, Cloudflare, Zoho y GitHub (Render ✅ 2026-11-25, Neon ✅ 2026-11-27); revisar qué cuentas `staff`/superuser existen en producción |
| `OPS-01` | Servelec: ✅ **sitio y correo funcionando (2026-12-28).** Zona en Cloudflare con MX de Zoho 10/20/50, SPF `v=spf1 include:zohomail.com ~all`, DKIM `zmail._domainkey` y DMARC en `p=none`; respuesta enviada desde Zoho a Gmail con SPF, DKIM y DMARC en PASS. Queda: ① desde mediados de enero de 2027, si los reportes salen bien, subir DMARC a `quarantine`; ② la URL temporal `servelec.andesscale.com` no existe en el DNS: crearla o quitarla de los documentos |
| `OPS-06` | Crear cron `send-pending-emails` en Render (pagado) para volver a `EMAIL_ASYNC=true`; tampoco existe `contact-digest` |
| `OPS-08` | ✅ **Hecho 2026-11-25:** acceso a Render recuperado (2FA quitado por soporte) y workspace `SERVELEC-INGENIERIA` bajado de Pro ($25/mes) a Hobby ($0); queda el servidor Starter ($7/mes). Límites Hobby a vigilar: 1 miembro, 2 dominios propios incluidos ($0.25/mes c/u extra), 5 GB/mes de ancho de banda; un wildcard de preview (`#PREV`) o sumar colaboradores puede obligar a volver a Pro. 2FA reactivado el mismo día (`SEC-16`) |
| `PAY-01` | MercadoPago a producción: `MP_*`, trámite SII, pasada manual en sandbox. Hoy apagado a propósito |
| `MAIL-01` | SPF/DKIM de Zoho; probar plantillas en Gmail/Outlook móvil |
| `SEC-09` | CSP en `/checkout/`; requiere sandbox de MercadoPago (después de `PAY-01`) |

---

## 📋 Cards

### `CONS` — Consolidación
| ID | Card | P | Esf. | Definición de hecho |
|---|---|---|---|---|
| `CONS-01` | Smoke test de producción | P0 | S | **Deploy de `main` en verde y planes vinculados ✅ (2026-11-27).** **Antes:** crear en producción usuarios de prueba por rol (`owner`, `admin`, `editor`, `viewer`) en al menos dos tenants, más uno sin tenant, vía `/superadmin/` (el `UserProfile` lo crea la señal; ajustar `role` y `client` en el perfil); claves en el gestor, borrarlos o desactivarlos al terminar. Falta en vivo: login por tenant, login cruzado rechazado, permisos por rol (el `viewer` no edita, el `editor` no toca Marca/Ajustes), login cruzado rechazado, contacto con correo real, links con `BASE_URL`, galerías, Tailwind, `check_tenant_setup` por tenant |

### `COMP` — Componentes
| ID | Card | P | Esf. | Definición de hecho |
|---|---|---|---|---|
| `COMP-04` | Migrar `style=""` y colores hex de los componentes compartidos a tokens y Tailwind | P3 | M | Las variantes `glow` (`cta`), `blocks` (`about`) y los slots de `contact`, `navbar` y servelec conservan estilos inline y colores de Servelec (`#0f3320`, `#1DB954`, `#0b2818`) para mantener el HTML idéntico. Cambia el aspecto, así que se hace con la marca del tenant a la vista. Hallado por `BOLT-57`, `58`, `60`, `62`. El guardián de `COMP-06` (`test_component_tokens.py`) ya impide que crezca: al migrar, bajar los conteos en `apps/core/tests/COMPONENT_STYLE_BASELINE.json` (hoy 70 hex y 91 `style=""` en 19 archivos; los `style` con URL dinámica de fondo pueden quedarse). **De paso (2026-12-13):** `components/about.html` tiene textos fijos en español que deberían ser datos de la sección: el eyebrow "Sobre nosotros" y las cifras comerciales del `<dl>` de la rama `stripe` (ver `DECISIONES.md`, paquete rápido de la home) |
| `COMP-05` | Observación de diseño: página de privacidad mal encuadrada | P3 | S | Visto en producción el 2026-11-28, no urgente: en `/privacidad/` (`templates/legal/privacy.html`), en pantalla completa el navbar fijo tapa el título y en móvil el título queda cortado a la mitad. Falta el margen superior por la altura del navbar (h-16 / lg:h-20), como en el login. Hacerlo cuando se renueven los diseños; revisar de paso `/privacidad/solicitud/` |

### `MOD` — Módulos
| ID | Card | P | Esf. | Definición de hecho |
|---|---|---|---|---|
| `MOD-01` | Módulo **Media** (3 partes, decidido 2026-11-22: solo embeds de video, límite por cantidad). **Parte 1 completa** (`BOLT-81`: modelo `MediaAsset`, parser de embeds, módulo `media`; `BOLT-82`: endpoints JSON de firma, confirmación y embed; **probada a mano 2026-11-27** en dev contra Cloudinary real: HEIC de 1,3 MB aceptada, `public_id` guardado con carpeta `tenants/servelec/media/<uuid>`, confirmación y embed idempotentes 201→200). **Para la parte 2:** la HEIC queda guardada como `heic`, así que la grilla debe mostrarla siempre con los presets de `cloudinary_utils` (`f_auto`), nunca con la URL original; **Parte 2a hecha (`BOLT-83`, 2026-12-08):** pantalla Medios (grilla, contador, estado vacío, permisos), borrado definitivo y CSP ampliada (`connect-src` api.cloudinary.com, `img-src` img.youtube.com). **Pendiente de revisión a mano:** CSP de producción ampliada; borrado definitivo en Cloudinary, probar en desarrollo con una imagen real. **Parte 2b hecha (`BOLT-84`, 2026-12-08):** subida múltiple con progreso (3 en paralelo, cupo parcial "Sin cupo en tu plan", "Reintentar") y video por URL en `#media-uploader`, lógica en `Alpine.data('mediaUploader')` (`static/js/dashboard/media_upload.js`). **Pendiente de revisión a mano (es el DoD de `MOD-01`):** probar en desarrollo, desde el celular, una tanda de 10 fotos (incluida una HEIC) contra Cloudinary real y un video de YouTube y uno de Vimeo; el rate limit de 30 firmas cada 10 min cortaba una tanda de más de 30 fotos (resuelto con firma por lote, `BOLT-92`). **Parte 3a hecha (`BOLT-85`, 2026-12-08):** `Section`/`Service`/`GalleryItem` referencian al pool (`*_media`, migraciones `website 0027`/`0028`), borrado de Cloudinary solo si nadie más usa el `public_id` (`public_id_in_use`), `media_delete` rechaza medios en uso. **Decisión del dueño:** `MediaAsset.legacy_import` — las imágenes importadas no cuentan en el cupo (solo las subidas desde ahora); la 3b mantiene la exclusión. **Desplegada 2026-12-13** tras ensayar `0028` en Neon (10 assets, 0 vacíos; detalle en "Retomar aquí"). **Parte 3b-1 hecha (`BOLT-89`, 2026-12-13):** borrado en un solo camino (`release_cloudinary_file`, `delete_media_asset`, `canonical_public_id`) y "Usada en…" en Medios; corrige el bug de "Quitar imagen"/reemplazar fondo que destruía archivos en uso (hasta desplegar, **no usar "Quitar imagen" ni reemplazar la imagen de Sección/Servicio/Portada en producción**). **Parte 3b-2 hecha (`BOLT-90`, 2026-12-13):** el sitio público lee por el pool (`*_media` activo y de tipo imagen → campo viejo → nada; `has_image`/`get_image_url`/`get_about_image_url` en `Section`/`Service`, templates con presets de `cloudinary_utils`, sin `.image.url`). **Parte 3b-3 hecha (`BOLT-91`, 2026-12-13):** selector de medios (modal con la grilla del pool) en Sección (imagen y, en el hero, fondo), Servicio (crear y editar) y Portada (fondo): endpoint `GET /dashboard/media/pool/` (24 por página, solo imágenes activas del tenant, `edit_content` + módulo `media`), componente `templates/components/dashboard/media_picker.html` + `Alpine.data('mediaPicker')` (`static/js/dashboard/media_picker.js`); el id elegido viaja en `image_media_id`/`background_media_id` y la vista lo valida por tenant (otro tenant, embed o inactiva = 404); una sola fuente por campo (elegir libera el campo viejo sin destruir lo que el pool usa; subir por el input viejo pone `*_media` en `None`; "Quitar" limpia los dos). Se retiró la entrada "Galería" del menú (las rutas siguen). De paso, axe limpio en Sección/Servicio/Portada (contraste de textos de ayuda y etiquetas de toggles y del input de fondo). **Parte 3b-4 hecha (`BOLT-92`, 2026-12-13):** firma por lote, `POST /dashboard/media/firma-lote/` (`count` 1–20, recorta al cupo restante, 403 sin cupo, cada request suma 1 al límite de 30/10 min que no cambia); `_signed_params(client)` compartido con la firma individual, que se queda para reintentos; `media_upload.js` pide firmas en lotes y las consume en orden, así una tanda de más de 30 fotos ya no se corta. Falta probar a mano una tanda de más de 30 fotos contra Cloudinary real en desarrollo. Falta el resto de la 3b (unificar las 6 subidas en el pool) y la 3c (retirar los `CloudinaryField` viejos) | P1 | XL (~1,5 d restantes) | `MediaAsset` (imagen / embed YouTube-Vimeo; el video en Cloudinary se descartó), subida directa navegador→Cloudinary firmada, multi-archivo, límites por plan (`BIZ-01`). Unifica las 6 subidas del dashboard, que hoy llaman `cloudinary.uploader.upload` a mano con carpeta `{slug}/…` en vez de `upload_to_cloudinary` y `tenants/{slug}/…` (hallado por `BOLT-13`). Migra `Section.image`/`background_image`/`Service.image` al pool (~16 templates). DoD: subir 10 fotos y un video desde el celular; los 3 tenants renderizan igual |
| `MOD-02` | Orden y visibilidad de bloques (opción B) | P2 | L | El cliente reordena y oculta los bloques que su tema trae; cada `home.html` itera una lista en vez de includes fijos |

### `DASH` — Dashboard
| ID | Card | P | Esf. | Definición de hecho |
|---|---|---|---|---|
| `DASH-02` | Flujo "Publicar" mobile-first | P1 | XL (~4 d) | Grilla de medios tipo Instagram sobre `MOD-01`. Una persona no técnica publica sin ayuda; probado con Servelec; `BOLT-96` (`DASH-02a`) ✅ barra inferior móvil: Inicio/Publicar/Mensajes/Más desde `dash_menu`, sin hamburguesa ni htmx; `BOLT-97` (`DASH-02b`) ✅ Publicar e Inicio a 375 px. Falta probar con Servelec |
| `DASH-03` | Interacción con htmx, solo en el dashboard | P2 | L | Orden aprobado por el dueño el 2026-12-29: `DASH-03a` → `DASH-11` → `DASH-03b`. No va en los sitios públicos (peso), ni en la subida de fotos, ni en los formularios largos (los cubre la barra de `DASH-12b`) |
| `DASH-03a` | ✅ htmx en Servicios | P2 | M | Hecho el 2027-01-02 (sin desplegar). En Secciones, cada servicio tiene Ocultar/Mostrar, Destacar y flechas para subir o bajar; cada acción devuelve `partials/service_list.html` y htmx reemplaza la lista. `partials/htmx.html` + `js/dashboard/htmx_notice.js` cargan htmx 2.0.11 desde `static/js/vendor/` y avisan si falla (sin conexión, sesión vencida, 403, 404, 500); una pantalla nueva solo los incluye. La CSP no cambió. `HtmxOnlyInDashboardTestCase` impide usarlo en los sitios públicos. Incidentales: ocultar y destacar aceptaban GET (sin protección CSRF), ahora solo POST; dos tests con el año 2026 fijo |
| `DASH-03b` | htmx en fotos y mensajes | P2 | M | Después de `DASH-11`. Ocultar fotos (`gallery_item_toggle`) y marcar mensajes como leídos o respondidos sin recargar |
| `DASH-07` | a11y del dashboard: pantallas sin cubrir y color de marca claro | P2 | M | `dashboard.spec.js` mide solo Inicio y Secciones; falta Marca, Portada, Galería, Mensajes y las pantallas de edición. Además `.btn-primary` y los botones "Editar" ponen texto blanco sobre el color de marca del tenant: con un primario claro no llegan a 4.5:1 (hoy pasa con `#0b5fa5`). Hallado por `BOLT-55` |
| `DASH-11` | ✅ "Está en uso" al borrar una foto que el cliente cree libre | P3 | S | Hecho el 2027-01-02 (sin desplegar). Reportado por el dueño el 2026-12-27. El aviso de Publicar permite "Quitar" la foto de secciones, fondos y servicios (`media_usage_clear`, con htmx) y, cuando ya no se usa, ofrece borrarla. En Galería y Portada solo "Cambiar": quitarla borraría también su título y su texto. Un fondo que el tema no dibuja dice "No se ve en tu sitio", y la edición del Hero ya no lo ofrece en esos temas. "Elegir de Medios" → "Elegir de tus fotos". Incidentales: Portada no mostraba la imagen del hero elegida desde Publicar; Escape no cerraba el selector de fotos mientras cargaba |
| `DASH-12` | ✅ Fluidez y usabilidad del dashboard en el celular | P1 | L | Pedido del dueño el 2026-12-27. Recorrido a 390 px el 2026-12-28: el servidor responde rápido, cuesta el uso. Se cierra con las cuatro partes de abajo, todas en producción desde el 2026-12-29. Galería quedó sin recorrer |
| `DASH-12a` | ✅ Servicios y secciones | P1 | M | Hecho el 2026-12-28 (en producción desde ese día). Toda la fila abre la edición, fotos de Medios visibles (`get_thumbnail_url()`), secciones en lista compacta y "Eliminar servicio" al final de la edición con su pantalla de confirmación. Incidentales: "secciónes" → "secciones"; una sección sin título muestra su tipo |
| `DASH-12b` | ✅ Guardar siempre a mano | P1 | M | Hecho el 2026-12-28 (en producción desde ese día). Barra fija (`partials/save_bar.html` + `js/dashboard/save_form.js`) en servicio, sección, Marca, Portada y foto de galería: "Sin guardar", "Guardando…" y aviso al salir con cambios. Campos de 16 px en el celular y colores de Marca sin desbordar. Un formulario nuevo la usa con `data-save-form` |
| `DASH-12c` | ✅ Mensajes como bandeja | P1 | M | Hecho el 2026-12-28 (en producción desde ese día). Lista compacta; `dashboard_contact` muestra un mensaje, lo marca como leído al abrirlo y ofrece Responder, Llamar y WhatsApp (`apps/website/phones.py`: sin código de país asume Chile; WhatsApp solo con celular). Un mensaje de spam, bloqueado o de otro tenant da 404. "Últimos contactos" de Inicio abre el mensaje |
| `DASH-12d` | ✅ Inicio y nombres | P2 | S | Hecho el 2026-12-28 (en producción desde el 2026-12-29). Accesos rápidos visibles en el celular (publicar una foto, agregar un servicio, ver mensajes con los no leídos), filtrados por permiso; cada pantalla se llama igual que en el menú y un test lo exige para toda entrada nueva. Incidental: el visor veía "Editar secciones", que le respondía 403. Queda: los selectores de fotos dicen "Elegir de Medios" y esa pantalla se llama Publicar |

### `PERF` — Rendimiento
| ID | Card | P | Esf. | Definición de hecho |
|---|---|---|---|---|
| `PERF-05` | ✅ Malla de andesscale quieta, con pulso suave | P2 | S | Hecho el 2026-12-28 (en producción desde el 2026-12-29). Elegida por el dueño entre tres opciones. La malla es un fondo SVG en CSS (`.mesh`) y solo se anima el pulso, con `transform` y `opacity`; se borró `canvas_global.js`. Lo que más ocupaba el hilo principal no era la malla sino el degradado animado de `.text-gradient`, que se repintaba aun fuera de pantalla: quedó fijo. También se quitó el desenfoque de la franja de tecnologías. Los círculos difuminados casi no influyen. `malla.spec.js` falla si una animación sin fin de la home usa otra propiedad. El 84–87 % medido antes probablemente incluía el gasto de la propia simulación |

### `SEC` — Ciberseguridad (detalle y evidencia en `SEGURIDAD.md`)
| ID | Card | P | Esf. | Definición de hecho |
|---|---|---|---|---|

### `LEY` — Ley 21.719 (artículos y estado en `SEGURIDAD.md` §3; texto en `Ley-21719_13-DIC-2024.pdf`) — **P3: vigencia postergada al 15-oct-2027**
| ID | Card | P | Esf. | Definición de hecho |
|---|---|---|---|---|
| `LEY-03` | Retención y purga (art. 14 d y principio de proporcionalidad) | P3 | M | Plazos y purga implementados (contactos 365 d, `Order`/`PaymentLog` 6 años, `EmailOutbox` 90 d; publicados en la política). Falta solo: cron en Render (`OPS-06`) para que corra en producción |
| `LEY-04` | Proveedores y transferencia internacional (art. 15 bis, 27–28) | P3 | S | DPA o cláusulas contractuales de Neon, Render, Cloudinary y Zoho archivados; listados en la política |
| `LEY-05` | Registro de tratamientos y bases de licitud (art. 13, 14, 14 quáter) | P3 | S | Documento por tratamiento: datos, finalidad, base de licitud, quién accede, conservación, proveedores. Decidido: IP sí, user-agent no |
| `LEY-06` | Procedimiento de brechas (art. 14 sexies) | P3 | S | Documento + plantilla de registro: detección, evaluación de riesgo, reporte a la Agencia, aviso al cliente responsable cuando AndesScale es encargado, aviso a titulares cuando corresponde |
| `LEY-07` | Contrato de encargo con clientes (art. 15 bis) | P3 | M | Cláusula con objeto, duración, finalidad, tipo de datos, categorías de titulares y obligaciones; autorización escrita de sub-encargados (Neon, Render, Cloudinary, Zoho); devolución o supresión al terminar (une con `BIZ-03`). Sin código; revisar con abogado |
| `LEY-09` | Cierre de `LEY-02`: verificación de identidad y huecos | P3 | M | Definir cómo se verifica al solicitante antes de entregar datos (hoy la respuesta va al correo que indica el formulario); un mensaje de un titular bloqueado no se abre por URL directa (`contacts.py`); backfill de `EmailOutbox.client` nulo para que `erase` los alcance; el aviso del dashboard usa `reverse` y solo se muestra a quien puede abrir `/superadmin/`; `resolved_at` se limpia al reabrir. Hallado por `BOLT-49` y `BOLT-50` |

### Negocio, datos y operación
| ID | Card | P | Esf. | Nota |
|---|---|---|---|---|
| `DB-02` | Backup de Neon con restore probado | P1 | M | **Respaldo `pre-deploy-2026-11` y ensayo de migraciones en `ensayo-deploy` ✅ (2026-11-27).** Falta: restaurar a una rama nueva y documentar los tiempos (en `Runbook_Incidentes.md`, caso base dañada) |
| `DB-03` | `EXPLAIN ANALYZE` de consultas calientes en Neon | P3 | S | Junto a `DB-02` |
| `BIZ-03` | Cláusulas de mantención y fin de servicio | P2 | M | Sin código. **Borrador hecho: [`BORRADOR_CLAUSULAS.md`](BORRADOR_CLAUSULAS.md)** (2 h/mes no acumulables, exclusiones, export estático sin formulario, piso 15 UF). Falta revisión del abogado junto con `LEY-07`; hasta entonces no sube "12 meses de mantención" al hero |
| `FLOW-03` | Onboarding 100 % autoservicio | P2 | L | Depende de `PAY-01`; spec en `PAY-02` |
| `PAY-02` | Registro de fricciones del cobro manual | P3 | S | — |
| `OPS-05` | Cache compartida y Sentry | P3 | M | Antes de más de un proceso. `/health/` ya existe (`BOLT-72`); falta configurar el Health Check Path en Render |

### `RC` — Rancho Cachimba ⏸️ (rama `feature/RanchocachimbaEtapa1`; no tocar sin pedido explícito)
| ID | Card | Depende de |
|---|---|---|
| `RC-01` | Inventario del material del cliente | Tú, en paralelo |
| `RC-18` | Acuerdo comercial y dominio `ranchocachimba.cl` | Tú |
| `RC-06b` | Pasada de diseño real del hero | `RC-01` |
| `RC-09` / `RC-10` | Landing por componente; sección del pastor | `COMP-01`, `MOD-01` |
| `RC-11` | Contenido real y media; favicon y `logo_footer` | `RC-01` |
| `RC-12` | Formulario de contacto + SMTP del tenant | `MAIL-01` |
| `RC-13` | SEO local + JSON-LD | `SEC-14` |
| `RC-21` | Pill "El oficio" oculto bajo el header fijo | — |
| `RC-22` | Integrar la rama a `develop` | Fase 3 terminada |
| `RC-08` | Publicar Etapa 1 | todo lo anterior |
| `RC-14`–`17` | QA + Lighthouse · Search Console · entrega · retrospectiva | `RC-08` |

### Congelado
`DB-01` rama de base por feature · `DB-04` pgvector · `TOOL-02` StackHawk/Strix · `TOOL-03` MCPs · marketing/GA4/Ads · sprints de venta (`MASTER_PLAN` §3.5).

---

## 🧪 Arnés de TDD (contrato, no sugerencia)

1. Toda card Backend/Database entrega un test que **falla sin el cambio** (rojo confirmado; si es de infra, reproducir con `git stash`).
2. Cobertura mínima, que nunca baja: `apps/orders/` ≥ 80 %, `apps/tenants/middleware.py` + `managers.py` ≥ 90 %, resto ≥ 70 %.
3. Antes de cerrar: `ruff check` en lo tocado, suite completa verde, `makemigrations --check --dry-run` limpio.
4. Un commit por card, con el ID en el mensaje. Nada se commitea en rojo.
5. Hallazgo incidental que bloquea el DoD: se arregla ahí y se anota en el commit y en el histórico.
6. Bucle: SPEC (rojo) → CODE (verde) → VERIFY → REPAIR (máx. 3 vueltas; a la 4ª, parar y reportar) → CLOSE.

| Verificación | Comando |
|---|---|
| Suite | `python manage.py test apps -v 1` |
| Aislamiento | `python manage.py test apps.tenants.tests_isolation` |
| Lint | `python -m ruff check apps/ config/` |
| Migraciones | `python manage.py makemigrations --check --dry-run` |
| Seguridad estática | `python -m bandit -r apps config -x "*/tests/*,*/migrations/*" -ll -q` |
| Producción | `python manage.py check --deploy --settings=config.settings.production` |
| E2E + a11y | `npx playwright test` |
| Tenant listo | `python manage.py check_tenant_setup <slug> [--check-dns]` |

## 🔗 Satélites
- **Ejecución agéntica (ronda 4 en adelante, 2026-11-14):** `docs/agente/README.md` (operación), `docs/agente/ronda<N>/` (specs, `cola.json`, `ESTADO.md`). `orchestrate.py --ronda …` corre cada card con Sonnet 5.5 y verifica con `scripts/gatekeeper.py --strict`. Las cards nuevas se crean acá; los specs los escribe la sesión de planificación.
- **Piloto agéntico, rondas 1–3 (histórico):** `docs/kanban_agente.md`, `docs/infoagente.md`, `docs/tratamiento_git.md`.
  **Ronda 3 (ejecutada 2026-11-12, 6/6 DONE, pendiente de PR):** `BOLT-11` `CONS-10` · `BOLT-12` `SEC-07` · `BOLT-13` `SEC-11` · `BOLT-14` `LEY-03` parcial · `BOLT-15` `SEC-05` · `BOLT-16` `CONS-03`, en la rama `agent/fase1-seguridad`. `orchestrate.py` no tiene agente conectado: se ejecuta con una sesión de Claude Code siguiendo `.claude/workflows/`.
- **Estrategia y negocio:** `MASTER_PLAN_Y_ARQUITECTURA.md`.
