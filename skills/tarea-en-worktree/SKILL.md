---
name: tarea-en-worktree
description: Flujo por defecto para cualquier tarea en Orca. El orquestador (la sesión actual) toma o redacta un issue de GitHub, pide aprobación humana para crearlo y para lanzar el worker, y crea un worktree de Orca con pi como worker; pi resuelve el issue, abre el PR y lo cuida hasta que queda listo para merge. Úsala al recibir cualquier tarea en un repo gestionado con Orca, al lanzar un worker sobre un issue o al trabajar como ese worker; el merge siempre es del humano.
---

# Tarea en worktree

Toda tarea sigue el mismo camino: **issue aprobado → worktree de Orca → pi resuelve → PR
listo para merge → el humano mergea**. El trabajo queda declarado en el issue, aislado en
su rama y revisable en su PR.

## Roles

| Rol | Quién | Hace | No hace |
| --- | --- | --- | --- |
| Orquestador | La sesión actual | Encuentra o redacta el issue, pide las dos aprobaciones, lanza el worker, sigue el PR y reporta | Implementar la tarea, mergear |
| Worker | pi, en un worktree de Orca | Resuelve el issue, abre el PR, lo mantiene en verde y responde la revisión | Ampliar el alcance por su cuenta, mergear |

El worker es siempre pi.

## Reglas

- **Un issue = un worktree = una rama = un PR.** Si el alcance pide dos PRs, son dos issues.
- **Sin issue aprobado no hay trabajo.** Mantenimiento (CI, dependencias, docs) puede ir sin
  issue, como en [tarea desde issue](../estandar-proyecto/references/tarea-desde-issue.md);
  igual va en su worktree y su PR.
- **Dos aprobaciones humanas explícitas:** antes de crear el issue y antes de lanzar el worker.
  Un "sí" a una no vale por la otra.
- **El merge es siempre del humano.** Ni el orquestador ni el worker mergean, aunque los checks
  pasen.
- **Flags de Orca comprobados, nunca adivinados:** `orca worktree create --help` y la guía de
  la versión instalada, `orca skills get orchestration` (o las skills `orca-cli` y
  `orchestration`).
- Las reglas del proyecto (`AGENTS.md`) ganan sobre este flujo.

## Orquestador

1. **Issue.** Buscar uno abierto que cubra el pedido (`gh issue list --search "<palabras>"`,
   `gh issue view <n>`). Si no hay, redactar título, contexto, criterios de aceptación y fuera
   de alcance, mostrarlo y **parar** hasta que el humano lo apruebe. Recién entonces
   `gh issue create --title "<título>" --body-file <archivo>`.
2. **Segunda aprobación.** Mostrar el comando de lanzamiento completo (issue, rama, prompt de
   traspaso) y **parar** hasta que el humano apruebe lanzarlo.
3. **Worktree y worker.** Escribir el [traspaso](references/traspaso.md) en un archivo
   temporal fuera del repo y pasárselo a pi como archivo, nunca como texto en `--prompt`:
   Orca escribe el comando en el shell de la terminal (fish, zsh…) y caracteres como
   `(`, `$` o comillas lo rompen antes de que pi arranque.

   ```bash
   orca worktree create --repo path:<repo> --name <n>-<slug> \
     --branch <tipo>/<n>-<slug> --issue <n> --json
   orca terminal list --json   # handle de la terminal de ese worktree
   orca terminal send --terminal <handle> --text "pi @<archivo-traspaso>" --enter
   ```

   `<tipo>` es el de Conventional Commits (`feat`, `fix`, `docs`, `ci`…). Sin
   `--base-branch`, Orca parte de la rama base del repo.
4. **Confirmar el arranque.** El `ok` de Orca sólo dice que entregó el comando. Leer la
   terminal del worktree (`orca terminal list` y `orca terminal read --terminal <handle>
   --screen`) y comprobar que pi está trabajando en la rama correcta. Si hay un error de
   shell, corregir y relanzar; no reportar el lanzamiento hasta verlo.
5. **Seguimiento.** Reportar al humano el worktree, la rama y el issue; cuando el worker
   avise, el enlace del PR, el estado de los checks y los criterios cubiertos y pendientes.
   No mergear.

## Worker

1. Seguir los pasos de [tarea desde issue](../estandar-proyecto/references/tarea-desde-issue.md):
   leer el issue y citar sus criterios, tests primero, verificación completa del proyecto,
   docs en el mismo PR. La rama ya la creó Orca.
2. Push de la rama y `gh pr create` con `Closes #<n>`, la evidencia de cada criterio de
   aceptación y lo que quedó fuera.
3. **Cuidar el PR hasta que quede listo para merge:**
   - `gh pr checks <pr> --watch`; si algo falla, leer el log, corregir la causa y volver a
     pushear.
   - Leer los comentarios de revisión (`gh pr view <pr> --comments`); corregir y responder
     los que están dentro del alcance, y resolverlos.
   - Nunca debilitar un control, ni `--no-verify`. Force-push sólo sobre la propia rama y si
     hace falta (`--force-with-lease`), nunca sobre ramas compartidas.
4. **Parar en "listo para merge"** y reportar al orquestador: URL del PR, estado de los checks
   y criterios cubiertos y pendientes. Nunca mergear.
5. Si el alcance cambia (un comentario pide algo que el issue no incluye), no implementarlo:
   proponer al orquestador o al humano actualizar el issue o abrir otro.
