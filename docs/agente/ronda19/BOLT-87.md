# BOLT-87 — `SEC-13` parte 2 de 2: segundo factor (TOTP) en `/superadmin/`

> Depende de `BOLT-86` (`SecureAdminSite` ya existe). **Riesgo principal: quedarte fuera de
> `/superadmin/`.** Por eso el segundo factor llega **apagado por defecto** y se enciende con una
> variable de entorno, solo después de inscribir tu dispositivo (ver "Para el dueño").

## Contexto verificado (2026-12-08)

- `django-otp` no está instalado ni en `requirements.txt` ni en el entorno local
  (`ModuleNotFoundError`). Django es 5.2.19. `pip-audit` corre en la CI sobre `requirements.txt`.
- `LOGIN_URL = '/superadmin/login/'` (`base.py:361`): las vistas propias
  `onboarding_view` y `tenant_list` (`apps/tenants/views.py:20-23`, `:96`) usan
  `user_passes_test(lambda u: u.is_superuser)`. **Un superusuario con solo contraseña las abre
  aunque el admin exija TOTP**: hay que cerrarlas también, o el segundo factor es decorativo.
- Los tests de admin hacen `force_login` y entran a `/superadmin/`
  (`apps/accounts/tests_admin_scope.py`, `apps/tenants/tests_isolation.py`): con el factor
  encendido por defecto se romperían todos.
- Sesión: `SESSION_COOKIE_AGE = 7200`, `SESSION_EXPIRE_AT_BROWSER_CLOSE = True`
  (`base.py:279-280`).
- `config/settings/production.py` falla al importar si faltan variables críticas
  (`#AUD-07`/`#AUD-12`); **no** agregues esta a esa lista: el interruptor debe poder estar apagado.

## Decisiones (planificación, 2026-12-08)

- **Librería:** `django-otp` con `otp_totp` (apps de autenticador) y `otp_static` (códigos de
  respaldo). Sin QR generado en el servidor ni dependencias extra (`qrcode`): el comando imprime la
  URI `otpauth://` y la clave en base32 para pegarla en la app autenticadora.
- **Interruptor:** `ADMIN_OTP_REQUIRED` (env, `False` por defecto en `base.py`). Con `True`, ni el
  admin ni las vistas propias de `superadmin/` aceptan a un usuario sin `is_verified()`.
- **Quién lo necesita:** todo usuario con `is_staff` que entre al admin (no solo superusuarios).
  Un staff sin dispositivo inscrito **no puede entrar** con el interruptor encendido: la
  inscripción es por comando, no por pantalla (no hay flujo de alta para evitar un camino sin
  segundo factor).
- **Inscripción por comando:** `python manage.py otp_enroll <username>` crea un `TOTPDevice`
  confirmado, imprime la URI y la clave, y **diez códigos de respaldo** (`StaticDevice`), una sola
  vez. Si el usuario ya tiene dispositivo, el comando se niega salvo `--replace`. El comando
  **no** imprime nada si falla.
- **Rate limit del paso del token:** el formulario de TOTP también pasa por el límite de `BOLT-86`
  (los intentos fallidos de token cuentan en el mismo contador).
- **Mensaje de error:** el mismo del login ("Usuario o contraseña incorrectos") ante un token
  inválido; no revela que la contraseña era correcta.

## Qué hacer

1. `requirements.txt`: agrega `django-otp` con la última versión estable compatible con Django 5.2,
   fijada con `==`, y ordenada alfabéticamente como el resto. Ninguna otra dependencia nueva (si
   `pip` trae una transitiva, repórtala como hallazgo).
2. `config/settings/base.py`: agrega `django_otp`, `django_otp.plugins.otp_totp` y
   `django_otp.plugins.otp_static` a `INSTALLED_APPS`; `django_otp.middleware.OTPMiddleware`
   **después** de `AuthenticationMiddleware`; `ADMIN_OTP_REQUIRED = config('ADMIN_OTP_REQUIRED',
   default=False, cast=bool)`; `OTP_TOTP_ISSUER = 'AndesScale'`.
3. `apps/core/admin_site.py` (de `BOLT-86`): `SecureAdminSite.has_permission` exige
   `request.user.is_verified()` cuando `ADMIN_OTP_REQUIRED`; el login pide `otp_token` además de
   usuario y contraseña (usa `django_otp.forms.OTPAuthenticationForm` como `authentication_form`) y
   mantiene el rate limit y el mensaje genérico.
4. `apps/accounts/decorators.py` (o un decorador nuevo en `apps/core/`): `superuser_otp_required`,
   que aplica `is_superuser` y, con el interruptor encendido, `is_verified()`; redirige al login
   del admin. Úsalo en `onboarding_view` y `tenant_list` en lugar de `user_passes_test`.
5. `apps/core/management/commands/otp_enroll.py` como se describe arriba.
6. `Documentacion/SEGURIDAD.md`: marca `SEC-13` como hecha con el interruptor y documenta el
   procedimiento de inscripción y de recuperación (código de respaldo, y como último recurso un
   superusuario creado por `createsuperuser` en el shell de Render con el interruptor apagado).
7. `Documentacion/Inventario_Secretos.md`: agrega `ADMIN_OTP_REQUIRED` (no es secreto, es interruptor)
   y anota que las claves TOTP viven en la base (tabla `otp_totp_totpdevice`).

## No tocar

- `config/settings/production.py`, `render.yaml` y `build.sh` (el dueño enciende el interruptor en
  Render a mano).
- El login de tenants ni `RateLimiter`.
- Los `admin.py` de las apps.
- Migraciones de `apps/*`: las tablas de `django-otp` las crea su propio paquete.

## Tests de rojo

- `apps.core.tests.test_admin_otp` (nuevo). Debe fallar contra el código actual; genera los tokens
  con `TOTPDevice` y `django_otp.oath.TOTP`/`totp` fijando el tiempo (sin dormir):
  - **Interruptor apagado (default):** un superusuario con `force_login` entra a `/superadmin/` como
    hoy (no rompe los tests existentes).
  - **Interruptor encendido:** `force_login` sin dispositivo verificado es redirigido al login del
    admin; con el token correcto entra; con un token erróneo recibe el mensaje genérico y el intento
    cuenta para el rate limit.
  - Las vistas propias (`/superadmin/nuevo/`, `/tenants/`) también redirigen a un superusuario sin
    verificar y abren a uno verificado.
  - Un código de respaldo sirve una sola vez.
  - `otp_enroll`: crea el dispositivo, imprime la URI con el emisor y diez códigos; se niega si ya
    hay dispositivo; con `--replace` lo reemplaza; falla con un usuario inexistente sin imprimir
    secretos.
- `apps.accounts.tests_admin_scope` y `apps.tenants.tests_isolation`: siguen verdes con el interruptor
  en su valor por defecto.

## DoD

- [ ] El test de rojo falla sin el cambio y pasa con él.
- [ ] `pip-audit -r requirements.txt` sin vulnerabilidades nuevas (reporta la versión elegida).
- [ ] Suite completa, `ruff`, `makemigrations --check` y `bandit` en verde, cobertura sin bajar.
- [ ] Con `ADMIN_OTP_REQUIRED` apagado, ningún comportamiento cambia.
- [ ] El comando `otp_enroll` está documentado en `SEGURIDAD.md` con el orden correcto: **inscribir,
      probar el token, y solo entonces encender el interruptor**.

## Cierre documental

- `KANBAN_PROYECTO.md`: borra la fila `SEC-13` (queda completa) y suma la tarea del dueño en
  "Pendiente tras el despliegue": inscribirte con `otp_enroll`, guardar los códigos de respaldo,
  probar en producción y encender `ADMIN_OTP_REQUIRED=true` en Render.
- `historico/KANBAN_HISTORICO.md`: fila `SEC-13`.

## Para el dueño (no es parte de la card)

1. Desplegar con el interruptor apagado.
2. En el shell de Render: `python manage.py otp_enroll <tu_usuario>`; añadir la clave a tu app
   autenticadora y guardar los 10 códigos de respaldo fuera del repo.
3. Encender `ADMIN_OTP_REQUIRED=true` en Render y probar el login con token **manteniendo abierta otra
   sesión de admin ya iniciada** (desde antes de encender el interruptor), por si algo falla.
4. Si quedas fuera: apaga `ADMIN_OTP_REQUIRED` en Render y vuelve a desplegar.
