# Checklist de Ready

Un issue pasa a `Etapa = Listo` con estos puntos hechos. Son pocos a propósito: el issue dice
**qué y por qué**; el **cómo** (archivos, tests concretos, plan) lo decide el worker al
lanzarse, contra el código del momento. Una checklist larga se vuelve una compuerta y lo que
se escribe de antemano envejece (retro de life-os del 2026-12-20).

- [ ] **Resultado comprobable:** 3 a 5 criterios en "Hecho cuando", cada uno observable (qué
      se hace y qué pasa), verificable con un test, un comando o un recorrido.
- [ ] **Fuera de alcance** escrito, con cuándo parar y avisar.
- [ ] **Cabe en el apetito:** el resultado entra en unas 2 horas de worker. Si no, se achica
      el problema o se separa una parte con valor propio
      ([partir y definir tareas](partir-tareas.md)).
- [ ] **Prioridad:** `Prioridad` (Alta, Media o Baja) puesta en el tablero por el owner o
      acordada en definir: primero lo que necesita la rebanada actual, después lo que más
      desbloquea.
- [ ] **Sin duda de producto abierta** (ninguna `duda-producto` sin responder en el issue).

Sólo cuando aplica:

- **Escenarios acordados** si el comportamiento o un término admite dos lecturas
  ([especificar con Gherkin](../../especificar-con-gherkin/SKILL.md)).
- **Diseño aprobado y visible en el issue** si agrega una pantalla nueva compleja: el cuerpo
  muestra las capturas aprobadas (375, 768 y 1280 px) como imágenes fijadas al commit
  (`https://github.com/<dueño>/<repo>/blob/<sha>/<ruta>.png?raw=true`) y enlaza el PR donde
  el humano lo aprobó. Un ajuste o una pantalla chica se construye directo y se revisa en el
  PR. Si el diseño no existe, antes va un issue de diseño.
- **Invariantes** si toca seguridad (auth, permisos, secretos) o datos irreversibles: 3 a 5
  líneas de lo que no debe poder pasar. No se escriben como tests: el worker decide los tests
  al ver el código.
- **Bloqueado por** `#n` sólo si la dependencia es real y no está mergeada. Si aparece
  seguido, la rebanada está cortada por capa.
