# Ronda 19 — estado

Rama `agent/ronda19` · generado por `orchestrate.py` (no editar a mano).

| Card | Maestra | Título | Estado | Tests | Costo USD |
|---|---|---|---|---|---|
| `BOLT-85` | `MOD-01` | MOD-01 parte 3a: el pool referencia lo que el sitio ya usa | ✅ DONE | 1046 | 0.94 |
| `BOLT-86` | `SEC-13` | SEC-13 parte 1: rate limit en el login de /superadmin/ | ⏳ TODO |  |  |
| `BOLT-87` | `SEC-13` | SEC-13 parte 2: segundo factor (TOTP) en /superadmin/ | ⏳ TODO |  |  |

## Revisar a mano en el PR

- `BOLT-85`: Ensayar 0028 en una rama de Neon con datos reales antes de desplegar. Verificar cuántos assets se crean y que ninguno tenga public_id vacío. El dev no probó `migrate website 0026` contra una base real.
- `BOLT-85`: 0028 pasa el valor crudo del CloudinaryField al crear el asset. El dev nota que un valor sin prefijo puede guardarse como `image/upload/<pid>`. `str()` coincide, pero la forma de la cadena en la base puede cambiar. No se verificó contra la base de desarrollo. Confirmar con datos reales.
- `BOLT-85`: Cambio de comportamiento en la vista: media_delete ahora rechaza borrar un medio en uso. El texto visible al cliente es "Está en uso en tu sitio. Quítalo primero de la sección o el servicio donde se usa."
- `BOLT-85`: El dev puso `_cloudinary_cleaned` en la instancia para evitar la doble llamada a Cloudinary, porque los tests existentes exigen conservar el asset si Cloudinary falla. La señal y la vista siguen siendo dos caminos de borrado. Valorar si es aceptable para la 3b.
- `BOLT-85`: Decisión del dueño aplicada: el cupo solo cuenta las subidas nuevas (legacy_import no cuenta).

## Hallazgos incidentales

- `BOLT-85`: La reversa de 0028 limpia las referencias a assets legacy_import y borra esos assets sin distinguir referencias creadas después. Es aceptable porque revertir a 0026 elimina las columnas.
- `BOLT-85`: `public_id_in_use` filtra con regex (`__regex`) sobre varias tablas en cada borrado. Es correcto, pero puede ser lento con tablas grandes. Conviene medirlo en 3b.
