# Ronda 19 — estado

Rama `agent/ronda19` · generado por `orchestrate.py` (no editar a mano).

| Card | Maestra | Título | Estado | Tests | Costo USD |
|---|---|---|---|---|---|
| `BOLT-85` | `MOD-01` | MOD-01 parte 3a: el pool referencia lo que el sitio ya usa | ✅ DONE | 1046 | 0.94 |
| `BOLT-86` | `SEC-13` | SEC-13 parte 1: rate limit en el login de /superadmin/ | ✅ DONE | 1055 | 0.51 |
| `BOLT-87` | `SEC-13` | SEC-13 parte 2: segundo factor (TOTP) en /superadmin/ | ✅ DONE | 1073 | 1.89 |

## Revisar a mano en el PR

- `BOLT-85`: Ensayar 0028 en una rama de Neon con datos reales antes de desplegar. Verificar cuántos assets se crean y que ninguno tenga public_id vacío. El dev no probó `migrate website 0026` contra una base real.
- `BOLT-85`: 0028 pasa el valor crudo del CloudinaryField al crear el asset. El dev nota que un valor sin prefijo puede guardarse como `image/upload/<pid>`. `str()` coincide, pero la forma de la cadena en la base puede cambiar. No se verificó contra la base de desarrollo. Confirmar con datos reales.
- `BOLT-85`: Cambio de comportamiento en la vista: media_delete ahora rechaza borrar un medio en uso. El texto visible al cliente es "Está en uso en tu sitio. Quítalo primero de la sección o el servicio donde se usa."
- `BOLT-85`: El dev puso `_cloudinary_cleaned` en la instancia para evitar la doble llamada a Cloudinary, porque los tests existentes exigen conservar el asset si Cloudinary falla. La señal y la vista siguen siendo dos caminos de borrado. Valorar si es aceptable para la 3b.
- `BOLT-85`: Decisión del dueño aplicada: el cupo solo cuenta las subidas nuevas (legacy_import no cuenta).
- `BOLT-86`: Probar a mano en dev /superadmin/login/ y /superadmin/ (el DoD lo pide y el dev solo lo cubrió con tests). Anotarlo en el PR.
- `BOLT-86`: Cambio en INSTALLED_APPS: 'django.contrib.admin' pasó a 'apps.core.apps.SecureAdminConfig'. Confirmar que check y el arranque en Render no muestran avisos.
- `BOLT-86`: Con el límite alcanzado, el login corre con una contraseña aleatoria forzada. Eso genera un intento de autenticación fallido real (por ejemplo señales user_login_failed). Es una decisión del dev que el spec no cubría.
- `BOLT-86`: Texto visible: el 429 muestra el error estándar de credenciales y no dice 'demasiados intentos', como pide el spec.
- `BOLT-87`: Nuevo flujo de autenticación del admin: AdminOTPAuthenticationForm elige el dispositivo por la forma del token (6 dígitos = TOTP, otro = respaldo). Decisión del dev que el spec no cubría.
- `BOLT-87`: Plantilla propia templates/admin/login_otp.html con texto visible 'Código de verificación'.
- `BOLT-87`: Cambios en settings base: INSTALLED_APPS, OTPMiddleware y ADMIN_OTP_REQUIRED. production.py, render.yaml y build.sh no se tocaron.
- `BOLT-87`: Antes de encender ADMIN_OTP_REQUIRED en Render: inscribirte con otp_enroll, guardar los 10 códigos de respaldo y mantener otra sesión de admin abierta.
- `BOLT-87`: El rojo se confirmó con el gate, pero el módulo de tests usa un proxy perezoso de modelos de django_otp. Conviene mirar que no oculte nada.

## Hallazgos incidentales

- `BOLT-85`: La reversa de 0028 limpia las referencias a assets legacy_import y borra esos assets sin distinguir referencias creadas después. Es aceptable porque revertir a 0026 elimina las columnas.
- `BOLT-85`: `public_id_in_use` filtra con regex (`__regex`) sobre varias tablas en cada borrado. Es correcto, pero puede ser lento con tablas grandes. Conviene medirlo en 3b.
- `BOLT-86`: Nit: en config/settings/base.py el bloque RATE_LIMIT_ADMIN_* quedó entre el comentario 'Cuando un usuario no logueado...' y LOGIN_URL, así que el comentario ya no describe la línea que tiene debajo.
- `BOLT-86`: Nit de formato: en apps/core/apps.py falta el espacio en `default_site ='...'` (ruff no lo marcó).
- `BOLT-86`: El límite es por IP+usuario, así que quien rote usuarios desde una misma IP no queda bloqueado. Es lo que dicta el spec, y la defensa parcial (cache en memoria, OPS-05) ya está documentada.
- `BOLT-87`: Runbook_Incidentes.md (líneas 44 y 53) sigue diciendo que /superadmin/ no tiene segundo factor ni rate limit; está desactualizado.
- `BOLT-87`: pip-audit no se corrió sobre django-otp 1.8.0; hay que revisarlo en la CI.
- `BOLT-87`: Con django-otp instalado, el Python de producción necesita migrar las tablas otp_* (las crea el propio paquete) en el despliegue.
