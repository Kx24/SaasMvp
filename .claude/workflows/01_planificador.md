# Rol: Planificador (ronda 4 en adelante)

Desde la ronda 4 el planificador **no es un turno del bucle desatendido**. Lo hace una sesión
interactiva con el modelo grande, junto al dueño del producto, antes de lanzar la ronda:

1. Elegir las cards del kanban maestro (`Documentacion/KANBAN_PROYECTO.md`) que se pueden cerrar
   sin secretos, sin producción y sin decisiones abiertas. Lo que necesita una decisión se
   resuelve con el dueño **antes** y la decisión se escribe en el spec.
2. Leer el código y escribir un spec por card en `docs/agente/ronda<N>/BOLT-XX.md` con: contexto
   verificado (archivos y líneas), decisiones ya tomadas, qué hacer, qué no tocar, tests de rojo
   (labels exactos), DoD verificable y cierre documental. Partir de `docs/agente/PLANTILLA_BOLT.md`.
   - **Cards con UI** (templates, CSS, JS, textos visibles, pantallas del dashboard): el
     **contrato visual** es obligatorio (`DOC-02`). Define los estados vacío / cargando / error /
     éxito / sin permiso, la vista a 375 px y a ≥ 1024 px, el teclado y el foco, y cómo se
     verifica cada estado: un test de Playwright con nombre exacto, o "a mano en el PR". Se
     escribe con el dueño **antes** de lanzar la ronda: sin contrato, la card no entra a la cola.
   - **Referencias (opcional, ≤ 30 min):** 2 o 3 capturas o notas de pantallas reales en
     `docs/agente/ronda<N>/ref/BOLT-XX/`, con qué se toma y qué no. Nunca marca, colores ni textos
     de terceros.
3. Registrar la card en `docs/agente/ronda<N>/cola.json`:

```json
{
  "id": "BOLT-17", "maestra": "SEC-17", "titulo": "…", "estado": "TODO", "spec": "BOLT-17.md",
  "red_tests": ["apps.website.tests.test_x"],
  "permite_migracion": false,
  "deps_permitidas": [],
  "rutas_permitidas_extra": []
}
```

   - `red_tests`: labels que `gatekeeper.py --red-check` corre contra HEAD; deben fallar sin el
     cambio. Vacío solo en cards sin comportamiento nuevo (borrado puro, documentos).
   - `permite_migracion`, `deps_permitidas`, `rutas_permitidas_extra`: lo único que abre el
     control de alcance de `orchestrate.py` para esa card.
4. Orden de la cola = orden de ejecución (WIP 1). Cards que tocan el mismo archivo van seguidas y
   la más invasiva al final.

Ejecución: `python orchestrate.py --ronda docs/agente/ronda<N>/cola.json --max-cards 4`.
El orquestador toma la primera card `TODO`; el estado legible queda en
`docs/agente/ronda<N>/ESTADO.md`. Detalle operativo en `docs/agente/README.md`.
