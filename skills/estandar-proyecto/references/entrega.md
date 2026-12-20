# Entrega

## Ramas y commits

- Trunk-based: `main` es la única rama larga, sin `develop`. Nunca trabajar sobre `main`
  directamente: rama corta por unidad de trabajo, que sale de `main` y vuelve a `main`, con
  el número de issue cuando lo hay (`feat/42-alta-clientes`, `fix/…`, `ci/…`, `docs/…`).
- Conventional Commits `tipo(scope): resumen`, con cuerpo que explica qué comportamiento
  cambia y por qué. Tests y docs en el mismo commit que el comportamiento que cubren.
- Commits revisables (alrededor de 400 líneas). Un cambio de alto riesgo (datos, seguridad,
  contratos, CI o despliegue) va en su propio commit.
- Si un agente escribió el cambio, trailer `Co-Authored-By` con herramienta y modelo.

## Pull requests

- Plantilla en `.github/pull_request_template.md` (abajo): qué cambia, por qué, cómo se
  verificó, evidencia antes/después (salida, captura o video según el cambio), riesgo y cómo
  revertirlo. La revisión sigue `REVIEW.md` ([review](review.md)).
- Dos carriles ([tarea en worktree](../../tarea-en-worktree/SKILL.md)): el PR del carril
  rápido (sin alto riesgo, cabe en una sesión) no necesita issue y explica en su cuerpo qué
  cambia y qué valor da; el del carril completo enlaza su issue con `Closes #n` y el merge
  lo cierra.
- PRs grandes se dividen en una cadena de PRs pequeñas.
- Formularios de issues versionados (`.github/ISSUE_TEMPLATE/`) para bugs y pedidos, con
  campo de criterios de aceptación.

### Plantilla de PR

Los títulos de sección van en inglés, igual que el resto del PR:

```markdown
## Why

<!-- El problema o el objetivo en 1-3 frases. `Closes #n` si hay issue. -->

## What changes

-

## Evidence

<!-- Antes y después: salida, captura o video según el cambio. -->

## How I verified it

<!-- Comandos con su resultado y lo que NO se comprobó. -->

## Risk

<!-- `none` o el ítem de alto riesgo que toca (datos, seguridad, contratos, concurrencia,
entrega o entorno, sin test que lo cubra) con su motivo, y qué podría romper. -->

## How to revert

<!-- Pasos en orden. Sólo código: "Revert this PR." Con migración, flag o config externa:
el comando exacto de cada paso y qué datos se pierden. Si no se puede deshacer, decilo y
qué hacer en su lugar. -->
```

## Decisiones humanas

Push, apertura de PR, merge, tag, release y deploy son decisiones del humano, igual que
crear, comentar o cerrar un issue a mano: todo eso publica. Un agente las
propone con evidencia; no las toma por inferencia ni porque los checks pasaron. La única
excepción es el merge que permite la regla de merge.

## Regla de merge

Es la única definición: las skills la enlazan en vez de repetirla. Quién mergea depende
primero del autor del PR y después de su riesgo:

1. **PR de release** (release-please o cualquier bot de versión): siempre el humano.
2. **Otro autor** (un colaborador, su agente o alguien desconocido): mergea siempre el dueño,
   sea cual sea el riesgo.
3. **Autor de confianza** (un worker propio o el orquestador, con la cuenta del dueño o una de
   `ORCA_TRUSTED_AUTHORS`): rige la tabla por riesgo, con CI en verde.

| Nivel | Qué cambia | Quién mergea |
| --- | --- | --- |
| Bajo | Docs, tests, sin ítem de alto riesgo, CI verde (carril rápido o issue aprobado) | El orquestador, sin esperar; lo lista en el reporte diario |
| Medio | UI visible, cambios de comportamiento, contratos | El humano, en una ventana de merge |
| Alto | Seguridad, firmas o aprobaciones, despliegue, datos | El humano, tras la revisión del orquestador; verificador independiente sólo en seguridad (auth, permisos, secretos) o datos irreversibles (borrar, reescribir o migrar datos guardados) |

En duda entre dos niveles, el más alto. El guard de los workers
([orca-worker-rules](../../tarea-en-worktree/extensions/orca-worker-rules.ts)) bloquea el
`gh pr merge` de un autor que no es de confianza; `main-guard` lo detecta después si pasó
por otro lado. Los tests de aceptación, los checks y el CI deciden qué pasa: el guard no deja
editarlos sin autorización en el traspaso, y la plantilla
[protegidos.yml](../../tarea-en-worktree/assets/protegidos.yml) marca con la etiqueta
`toca-protegidos` los PRs que los tocan, para que el revisor los mire primero.

## Versionado

- Sólo SemVer, derivado de los Conventional Commits: `feat` sube minor, `fix` sube patch, `!`
  o `BREAKING CHANGE` sube major. Antes de `1.0.0`, con `bump-minor-pre-major`, un cambio
  incompatible sube minor; sin esa opción release-please salta a `1.0.0`.
- Herramienta: release-please (`googleapis/release-please-action`) fijada a SHA, sobre la
  rama `main`.
- Cada merge a `main` abre o actualiza un PR de release con la versión nueva y
  `CHANGELOG.md`. Mergearlo es decisión humana y crea el tag `vX.Y.Z` y la GitHub Release.
- Una sola fuente de la versión (`pyproject.toml` o `package.json`), que actualiza
  release-please; lo que el producto muestra como versión sale de ahí.
- `docs/releases.md` describe la configuración y qué publica cada release.

Ejemplo de workflow y config para Python y Node: [releases](releases.md).

## Prueba de humo en producción

Una release no está entregada hasta que alguien usó producción. Después de cada release (y de
cada deploy que la publica), el orquestador recorre en producción el camino principal de lo
que cambió: entrar, crear o mostrar el entregable nuevo y comprobar que se ve o se descarga.

- El acceso lo da el owner (usuario de prueba, URL, permisos de lectura de logs); el agente
  no se lo procura por su cuenta ni usa credenciales personales.
- Sin datos reales de usuarios: se crea y se borra lo de la cuenta de prueba.
- Se reporta la versión probada, cada paso con su evidencia (captura o salida) y lo que
  falló. Un fallo abre un issue con el log del contenedor y bloquea la siguiente release
  hasta corregirlo con su test de regresión.
- Si el owner todavía no dio acceso, la release queda como "sin probar en producción" y se
  le pide; no se da por entregada.
