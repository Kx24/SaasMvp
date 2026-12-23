# BOLT-95 — `OPS-07`: medir cada petición y atender varias a la vez

## Contexto verificado (2026-12-23)
- `Procfile` y `render.yaml` arrancan `gunicorn config.wsgi:application` sin configuración: un worker
  `sync`, una petición a la vez. No existe `gunicorn.conf.py`.
- El dueño sufrió dos veces (con días de diferencia) login y navegación muy lentos que luego se
  normalizan. Medido: ~1,5 s en frío contra 8 s una vez; causa **no** confirmada.
- No hay registro de duración por petición. Base: Neon (se suspende sin uso), `conn_max_age=600`.

## Decisiones del dueño (2026-12-23)
"Medir y afinar". Sin costo extra y **sin** ping para mantener despierto el servicio o la base.

## Qué hacer
1. `gunicorn.conf.py` en la raíz (gunicorn lo carga solo, sin tocar `Procfile`/`render.yaml`):
   `worker_class='gthread'`, `workers` desde `WEB_CONCURRENCY` (default 1), `threads` desde
   `GUNICORN_THREADS` (default 4), `timeout=60`.
2. Middleware nuevo, **primero** en `MIDDLEWARE`, que registre una línea por petición:
   método, **patrón de ruta** (`request.resolver_match.route`, o `-` si no hay), status, ms totales,
   ms en base de datos y cantidad de consultas (`connection.execute_wrapper`). Excluir `/health/` y
   estáticos. Nivel `WARNING` si supera `SLOW_REQUEST_MS` (default 2000), `INFO` si no.
3. **Nunca** registrar la ruta real, query string, cuerpo, IP, usuario ni correo: hay tokens en rutas
   (reset de contraseña, onboarding).
4. Que el logger salga por consola en `production.py`.
5. Nota en `Documentacion/Runbook_Incidentes.md`: cómo leer las líneas en los logs de Render.

## No tocar
`Procfile`, `render.yaml`, `build.sh`, `.env`, `templates/themes/ranchocachimba/`.

## Tests de rojo
`apps.core.tests.test_request_timing`: una línea por petición con patrón, status y ms; no aparece el
token de una URL de reset; `/health/` no se registra; petición lenta en `WARNING`;
`gunicorn.conf.py` importa y define `gthread` con más de 1 hilo.

## DoD
Test de rojo en verde, gate estricto en verde, sin dependencias ni migraciones.
