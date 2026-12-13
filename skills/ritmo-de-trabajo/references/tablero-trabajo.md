# Tablero "Trabajo" (GitHub Projects)

Todo el trabajo pendiente vive en un GitHub Project de usuario con el campo de selección
única `Etapa`: **Borrador → Listo → En curso → En revisión → Hecho**, y el de selección única
`Prioridad`: **Alta, Media, Baja** ([orden de lanzamiento](../SKILL.md#prioridad)). El dueño y el número
del proyecto son configuración: `WORKER_PROJECT_OWNER` y `WORKER_PROJECT_NUMBER` (o
`--project-owner` y `--project-number` en `lanzar-worker`). Los comandos necesitan el scope
`project` del token (`gh auth refresh -s project`).

| Etapa | Quién la pone |
| --- | --- |
| Borrador | Cualquiera, como ítem borrador (sin issue) |
| Listo | La sesión de definir, al convertir el borrador en issue tras la [checklist](checklist-ready.md) |
| En curso | `lanzar-worker`, cuando pi arranca |
| En revisión | El orquestador, cuando el worker reporta listo para merge |
| Hecho | El orquestador, después del merge |

## Comandos

```bash
P="<número> --owner <dueño>"
gh project item-list $P --format json --limit 500     # ítems; la etapa va en .etapa y la prioridad en .prioridad
gh project item-create $P --title "<título>" --body "<cuerpo>"   # borrador
gh project field-list $P --format json                # id del campo Etapa y de cada opción
gh project view $P --format json                      # id del proyecto (.id)
gh project item-edit --id <ítem> --project-id <proyecto> \
  --field-id <campo Etapa> --single-select-option-id <opción>
```

En `item-list`, un borrador tiene `content.type = "DraftIssue"` y un issue
`content.type = "Issue"` con `content.url`. `gh issue view --json projectItems` sólo muestra
el campo `Status`, no `Etapa`: la etapa se lee siempre de `item-list`.

**Convertir un borrador en issue** (gh no trae subcomando): con el id del ítem (`PVTI_…`) y
el del repo (`gh repo view <repo> --json id`):

```bash
gh api graphql -f query='mutation($item:ID!,$repo:ID!){
  convertProjectV2DraftIssueItemToIssue(input:{itemId:$item,repositoryId:$repo}){item{id}}}' \
  -f item=<ítem> -f repo=<repo-id>
```

Después, `item-edit` con la opción `Listo`.
