# Ronda 19 — estado

Rama `agent/ronda19` · generado por `orchestrate.py` (no editar a mano).

| Card | Maestra | Título | Estado | Tests | Costo USD |
|---|---|---|---|---|---|
| `BOLT-85` | `MOD-01` | MOD-01 parte 3a: el pool referencia lo que el sitio ya usa | ✅ DONE | 1046 | 0.94 |
| `BOLT-86` | `SEC-13` | SEC-13 parte 1: rate limit en el login de /superadmin/ | ✅ DONE | 1055 | 0.51 |
| `BOLT-87` | `SEC-13` | SEC-13 parte 2: segundo factor (TOTP) en /superadmin/ | ⏳ TODO |  |  |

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

## Hallazgos incidentales

- `BOLT-85`: La reversa de 0028 limpia las referencias a assets legacy_import y borra esos assets sin distinguir referencias creadas después. Es aceptable porque revertir a 0026 elimina las columnas.
- `BOLT-85`: `public_id_in_use` filtra con regex (`__regex`) sobre varias tablas en cada borrado. Es correcto, pero puede ser lento con tablas grandes. Conviene medirlo en 3b.
- `BOLT-86`: Nit: en config/settings/base.py el bloque RATE_LIMIT_ADMIN_* quedó entre el comentario 'Cuando un usuario no logueado...' y LOGIN_URL, así que el comentario ya no describe la línea que tiene debajo.
- `BOLT-86`: Nit de formato: en apps/core/apps.py falta el espacio en `default_site ='...'` (ruff no lo marcó).
- `BOLT-86`: El límite es por IP+usuario, así que quien rote usuarios desde una misma IP no queda bloqueado. Es lo que dicta el spec, y la defensa parcial (cache en memoria, OPS-05) ya está documentada.
