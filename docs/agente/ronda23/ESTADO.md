# Ronda 23 — estado

Rama `agent/ronda23` · generado por `orchestrate.py` (no editar a mano).

| Card | Maestra | Título | Estado | Tests | Costo USD |
|---|---|---|---|---|---|
| `BOLT-95` | `OPS-07` | OPS-07: medir cada petición y atender varias a la vez | ✅ DONE | 1175 | 0.73 |
| `BOLT-96` | `DASH-02` | DASH-02a: barra inferior en el celular | ⛔ BLOCKED |  | 0.59 |
| `BOLT-97` | `DASH-02` | DASH-02b: Publicar e Inicio para el celular | ⛔ BLOCKED |  | 0.72 |
| `BOLT-98` | `MOD-01` | MOD-01: explicar en la foto por qué no se puede borrar | ⏳ TODO |  |  |

## Revisar a mano en el PR

- `BOLT-95`: Con gthread cada hilo abre su propia conexión a Neon (conn_max_age=600): con 4 hilos y WEB_CONCURRENCY=1 son hasta 4 conexiones. Confirmar que cabe en el límite del plan de Neon.
- `BOLT-95`: El test del token de reset usa una ruta '/reset/uidb64/<token>/' que probablemente no resuelve (route='-'). Prueba que no se filtra la ruta real, pero no ejercita la URL real de reset de contraseña. Conviene comprobar en logs de Render que sale el patrón y no el token.
- `BOLT-95`: SLOW_REQUEST_MS se lee de la variable de entorno en cada petición. No hace falta crearla en Render (default 2000).
- `BOLT-95`: El dev usó el nombre 'OPS-07 (medición)' en el histórico porque OPS-07 ya existía. Revisar los textos del kanban y del runbook.

## Pendiente de tu decisión

- `BOLT-96` (BLOCKED): no puedo correr `npm run build:css` ni `npx playwright test` (piden aprobación en este entorno).
- `BOLT-97` (BLOCKED): falta compilar `output.css` (`npm run build:css`) y correr Playwright; este entorno denegó node/npm
