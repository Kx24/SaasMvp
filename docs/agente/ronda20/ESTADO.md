# Ronda 20 — estado

Rama `agent/ronda20` · generado por `orchestrate.py` (no editar a mano).

| Card | Maestra | Título | Estado | Tests | Costo USD |
|---|---|---|---|---|---|
| `BOLT-88` | `BIZ-02` | BIZ-02: renovación anual por plan, cupos desde el plan y beneficios con respaldo | ✅ DONE | 1085 | 0.99 |

## Revisar a mano en el PR

- `BOLT-88`: Ensayar orders 0005 + tenants 0036 en una rama de Neon (método de CLAUDE.md), leer el informe de uso y comprobar que andesscale queda con max_images = NULL.
- `BOLT-88`: Tras desplegar, correr `python manage.py setup_plans --force` en el shell de Render; pisa lo editado a mano en el admin de Planes.
- `BOLT-88`: La migración 0036 depende de website 0028_media_pool_data, para poder imprimir el informe de uso. Es una decisión del dev que el spec no cubría.
- `BOLT-88`: El informe de uso cuenta servicios e imágenes subidas, sin las importadas (legacy_import). Decisión del dev.
- `BOLT-88`: Textos de beneficios visibles al cliente en /checkout/<plan>/: revisar cómo se leen.
- `BOLT-88`: Correr la suite en Python 3.11 antes de empujar. El dev no lo hizo.
