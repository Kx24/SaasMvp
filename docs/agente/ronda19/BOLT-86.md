# BOLT-86 — `SEC-13` parte 1 de 2: rate limit en el login de `/superadmin/`

> Primera de dos cards de `SEC-13`. Sin dependencias nuevas y sin migraciones. `BOLT-87` agrega el
> segundo factor sobre lo que esta card deja en su lugar.

## Contexto verificado (2026-12-08)

- `config/urls.py:21` monta `admin.site.urls` en `superadmin/`; el login del admin es
  `/superadmin/login/` (`LOGIN_URL` en `config/settings/base.py:361`).
- `RateLimiter` (`apps/core/rate_limit.py`) está aplicado al login de tenants (`auth_views.py`,
  scope `login`, clave IP + usuario hasheado + tenant), a `media` y a `dsr`; **no** al admin
  (`SEGURIDAD.md` §2, `SEC-13`).
- En `/superadmin/` el host es el del sistema y `request.client` es `None`:
  `RateLimiter._build_key` ya lo tolera (usa `'unknown'` como tenant).
- Patrón a seguir: `apps/website/auth_views.py::_login_rate_limiter` y los tests de
  `apps/website/tests/test_login_rate_limit.py`. Regla de ese diseño: el bloqueo **no filtra
  información** (mismo texto de error que credenciales inválidas, solo cambia el status a 429).
- El rate limiter vive en la cache del proceso y se reinicia en cada deploy (`OPS-05`); es una
  defensa parcial y así queda documentado, no se arregla aquí.
- Rutas propias bajo `superadmin/` (`superadmin/nuevo/`, `tenants/`) no tienen formulario de login:
  usan `user_passes_test(is_superuser)` y redirigen a `LOGIN_URL`, que es el login del admin.

## Decisiones (planificación, 2026-12-08)

- **Límites propios para el admin:** 5 intentos fallidos por IP + usuario en 15 minutos
  (`RATE_LIMIT_ADMIN_LOGIN_LIMIT = 5`, `RATE_LIMIT_ADMIN_LOGIN_PERIOD = 900`), más estrictos que el
  login de tenants porque protege la cuenta con más privilegios. Scope `admin_login`.
- **Solo cuentan los intentos fallidos** (como en el login de tenants); un login correcto bajo el
  umbral no se penaliza y reinicia el contador de ese usuario.
- **Respuesta al bloquear:** HTTP 429 con el **mismo** formulario y el mismo mensaje de error que
  una credencial inválida. Sin "demasiados intentos".
- **Registro:** cada bloqueo y cada intento fallido se registran con `logger.warning` (usuario
  hasheado, IP), sin la contraseña ni el usuario en claro.
- **Sitio de admin propio:** se sustituye el sitio por defecto con `AdminConfig.default_site`
  (clase en `apps/core/admin_site.py`, `AdminConfig` en `apps/core/apps.py`,
  `INSTALLED_APPS` apunta a ella en lugar de `django.contrib.admin`). Así `@admin.register` y
  `admin.site` siguen funcionando sin tocar ningún `admin.py`. `BOLT-87` extiende esta misma clase.

## Qué hacer

1. `apps/core/admin_site.py`: `class SecureAdminSite(admin.AdminSite)` con `login()`
   sobrescrito: antes de delegar en el login estándar, si el límite está excedido devuelve 429 con
   el formulario y el error genérico; tras un POST fallido (la respuesta del login no es redirect)
   incrementa el contador; tras un login correcto, `reset()`.
2. `apps/core/apps.py`: `SecureAdminConfig(AdminConfig)` con
   `default_site = 'apps.core.admin_site.SecureAdminSite'`. Cambia `INSTALLED_APPS` en
   `config/settings/base.py`. Mantén `site_header`, `site_title` e `index_title` de
   `config/urls.py:56-58` funcionando.
3. Settings: `RATE_LIMIT_ADMIN_LOGIN_LIMIT` y `RATE_LIMIT_ADMIN_LOGIN_PERIOD` con esos valores por
   defecto en `base.py`.
4. `Documentacion/SEGURIDAD.md`: en la fila de `SEC-13`, anota el estado "rate limit ✅, TOTP
   pendiente (`BOLT-87`)".

## No tocar

- El login de tenants (`auth_views.py`), `RateLimiter` en sí, ni los `admin.py` de las apps.
- `config/settings/production.py` (los valores salen de `base.py`).
- Sin dependencias ni migraciones.

## Tests de rojo

- `apps.core.tests.test_admin_login_rate_limit` (nuevo; sigue la estructura de
  `test_login_rate_limit.py`). Debe fallar contra el código actual:
  - 5 intentos fallidos al mismo usuario desde la misma IP; el sexto devuelve **429**.
  - Con el límite alcanzado, la contraseña **correcta** también devuelve 429.
  - El 429 contiene el mismo texto de error que una credencial inválida y no contiene "intentos".
  - El contador no cruza IPs ni usuarios.
  - Un login correcto bajo el umbral redirige (302) y reinicia el contador.
  - `RATE_LIMIT_ADMIN_LOGIN_LIMIT` sobrescrito con `override_settings` cambia el umbral.
  - `admin.site` es una instancia de `SecureAdminSite` y `/superadmin/` sigue sirviendo el índice
    a un superusuario logueado (sin regresión del sitio).
- Los tests existentes de admin (`apps.accounts.tests_admin_scope`, `apps.tenants.tests_isolation`)
  siguen verdes.

## DoD

- [ ] El test de rojo falla sin el cambio y pasa con él.
- [ ] Suite completa, `ruff` y `makemigrations --check` en verde; cobertura sin bajar.
- [ ] `python manage.py check` sin avisos nuevos.
- [ ] `/superadmin/login/` y `/superadmin/` funcionan a mano en dev (anotar en el PR).

## Cierre documental

- `KANBAN_PROYECTO.md`: acota `SEC-13` ("rate limit hecho; falta TOTP, `BOLT-87`").
- `historico/KANBAN_HISTORICO.md`: fila `SEC-13 (parte 1)`.
- `SEGURIDAD.md` como en el paso 4.
