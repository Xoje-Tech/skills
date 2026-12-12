# Tarea desde un issue

Cómo un agente lleva trabajo de producto (una funcionalidad, un formulario, una escritura de
datos) desde el issue hasta el PR que lo cierra. Sin issue no hay trabajo, también de mantenimiento
(CI, dependencias, docs).

## Reglas

- **Sin issue no hay trabajo de producto.** Si el pedido no coincide con un issue abierto, parar
  y proponer uno (título, contexto, criterios de aceptación). Crearlo o comentarlo publica:
  sólo con aprobación del usuario. Push y apertura del PR también son del humano, salvo cuando
  la tarea la lanzó la skill [tarea en worktree](../../tarea-en-worktree/SKILL.md) con el
  issue aprobado (paso 7). El merge lo decide el humano; con su aprobación lo ejecuta el orquestador.
- El issue es la fuente del alcance: lo que no está en sus criterios de aceptación no entra sin
  confirmación. Si el usuario corrige el alcance en la conversación, proponer actualizar el
  issue para que no quede desalineado.
- **Contrato completo antes de implementar.** Si el issue define o cambia un contrato (formato
  de archivo, esquema, API, CLI), el contrato entero (campos, versiones, errores y ejemplos)
  queda escrito y aprobado en el issue o en un ADR antes del primer test. Si falta, parar y
  proponerlo: rehacer un contrato a mitad de camino cuesta más que escribirlo.
- **Amenazas en el diseño.** El issue que toca datos, entradas externas, credenciales o
  permisos lista sus amenazas (quién puede abusar de qué y cómo) y la defensa de cada una,
  con su test. La seguridad se diseña en el issue, no se endurece después del merge.
- Una escritura de datos necesita antes su regla de acceso o validación, con test. Si falta,
  esa regla es la primera tarea.
- Tests primero, por capa: dominio, después adaptador, después UI. Nunca debilitar un test.
- Las reglas propias del proyecto (`AGENTS.md`) ganan sobre este flujo.

## Pasos

1. Leer el issue (`gh issue view <n>`, con sus comentarios) y citar sus criterios de
   aceptación. Confirmar el alcance con el usuario si hay ambigüedad. Comprobar que el
   contrato y las amenazas están escritos si el cambio los necesita (reglas de arriba).
2. Crear la rama `tipo/<n>-slug` desde la rama principal actualizada.
3. Si el cambio toca datos, ubicar su regla de acceso y sus tests; correrlos.
4. Por capa: test que falla, implementación mínima, test que pasa.
5. Correr el comando de verificación completo del proyecto (el mismo que CI).
6. Actualizar en el mismo PR la documentación que cambió (modelo de dominio, ADR, `AGENTS.md`).
7. Proponer el PR con `Closes #<n>`, la evidencia de cada criterio de aceptación y lo que quedó
   fuera. Push y apertura los decide el humano. Excepción: si la tarea la lanzó la skill
   [tarea en worktree](../../tarea-en-worktree/SKILL.md) con el issue aprobado, el worker
   abre el PR y lo mantiene en verde (checks y comentarios de revisión) hasta que queda listo
   para merge. El merge lo decide el humano (con su aprobación lo ejecuta el orquestador).

## Reporte

Issue, rama, criterios de aceptación cubiertos y pendientes, commits, evidencia de que los
tests fallaron antes y pasaron después, y resultado de cada comando corrido.
