# Plantilla de spec `BOLT-XX.md` (`DOC-02`, 2026-11-29)

Copiar a `docs/agente/ronda<N>/BOLT-XX.md` y borrar lo que no aplique. Las secciones marcadas
**(UI)** son **obligatorias** en toda card que cambie algo que una persona ve o usa: templates,
CSS, JS, textos visibles, pantallas del dashboard. Una card de UI sin "Contrato visual" no entra
a la cola.

---

# BOLT-XX — `<ID maestra>`: <título corto>

## Contexto verificado (<fecha>)

Archivos y líneas leídos de verdad, no supuestos (`ruta/archivo.py:120`). Qué hace hoy el código y
por qué no alcanza.

## Decisiones del dueño (<fecha>)

Lo que ya se resolvió con el dueño. El dev no reabre nada de esta lista.

## Referencias (UI, opcional, ≤ 30 min)

2 o 3 referencias reales de la pantalla o el componente (capturas o notas), guardadas en
`docs/agente/ronda<N>/ref/BOLT-XX/`. Por cada una: qué se toma (un patrón, un estado, un orden) y
qué **no** (marca, colores, textos). Es inspiración de comportamiento, no algo que copiar.

## Contrato visual (UI, obligatorio)

Cómo se ve y se comporta cada estado **antes** de escribir código. Cada fila dice cómo se
verifica: un test de Playwright (nombre exacto) o "a mano en el PR" (va a `revisar_humano`).

| Estado | Qué ve la persona | Verificación |
|---|---|---|
| Vacío | Sin datos todavía: mensaje + acción siguiente (nunca una tabla vacía) | `e2e: …` |
| Cargando | Indicador y control deshabilitado; sin doble envío | `e2e: …` |
| Error | Mensaje en lenguaje del cliente, junto al campo o la acción; se puede reintentar | `e2e: …` |
| Éxito | Confirmación visible y qué pasó (no solo un toast que desaparece) | `e2e: …` |
| Sin permiso | Qué ve un rol sin acceso (`viewer`, `editor`): oculto o deshabilitado con motivo | `e2e: …` |

Además, en todos los estados:

- **375 px** (móvil) y **≥ 1024 px** (escritorio): qué cambia de lugar, qué se oculta, nada se
  corta ni queda bajo el navbar fijo.
- **Teclado y foco:** orden de tabulación, foco visible, Escape cierra lo que se abre, el foco
  vuelve al disparador.
- **Marca del tenant:** solo tokens (`primary`, `primary-a11y`…), nunca hex. Con un primario
  claro el texto sigue llegando a 4.5:1 (`DASH-07`).
- **CSP de producción:** nada que necesite un host nuevo, `eval` o un plugin de Alpine que no
  esté cargado. Si hace falta, va en "Decisiones del dueño".

## Qué hacer

Pasos concretos, en orden. Archivos que se crean o cambian.

## No tocar

Rutas y comportamientos fuera de alcance (siempre: `templates/themes/ranchocachimba/`, `.env`).

## Tests de rojo

Labels exactos (los mismos de `red_tests` en `cola.json`) y qué afirma cada uno. En UI, los
tests de Playwright del contrato visual van acá con su archivo (`tests/e2e/…spec.js`).

## DoD

Lista verificable. En UI incluye: cada fila del contrato visual con su verificación en verde o
anotada para el PR; `npx playwright test` en verde (corre con la CSP real y falla ante errores de
consola, `TOOL-09`); axe sin violaciones en las pantallas tocadas.

## Cierre documental

Qué se actualiza: fila en `historico/KANBAN_HISTORICO.md`, card borrada o ajustada en
`KANBAN_PROYECTO.md`, docs afectadas (`docs/design-system.md` si nace un patrón nuevo).
