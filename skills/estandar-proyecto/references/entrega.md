# Entrega

## Ramas y commits

- Nunca trabajar sobre la rama principal: rama corta por unidad de trabajo, con el número
  de issue cuando lo hay (`feat/42-alta-clientes`, `fix/…`, `ci/…`, `docs/…`).
- Conventional Commits `tipo(scope): resumen`, con cuerpo que explica qué comportamiento
  cambia y por qué. Tests y docs en el mismo commit que el comportamiento que cubren.
- Commits revisables (alrededor de 400 líneas). Un cambio de alto riesgo (datos, seguridad,
  contratos, CI o despliegue) va en su propio commit.
- Si un agente escribió el cambio, trailer `Co-Authored-By` con herramienta y modelo.

## Pull requests

- Plantilla en `.github/pull_request_template.md`: qué cambia, por qué, cómo se verificó,
  riesgos y evidencia antes/después (salida, captura o video según el cambio).
- El PR enlaza su issue con `Closes #n`: el merge lo cierra. Un PR sin issue es mantenimiento
  (CI, dependencias, docs), no producto.
- PRs grandes se dividen en una cadena de PRs pequeñas.
- Formularios de issues versionados (`.github/ISSUE_TEMPLATE/`) para bugs y pedidos, con
  campo de criterios de aceptación.

## Decisiones humanas

Push, apertura de PR, merge, tag, release y deploy son decisiones del humano, igual que
crear, comentar o cerrar un issue a mano: todo eso publica. Un agente las
propone con evidencia; no las toma por inferencia ni porque los checks pasaron.

## Versionado

- Sólo SemVer, derivado de los Conventional Commits: `feat` sube minor, `fix` sube patch, `!`
  o `BREAKING CHANGE` sube major. Antes de `1.0.0`, con `bump-minor-pre-major`, un cambio
  incompatible sube minor; sin esa opción release-please salta a `1.0.0`.
- Herramienta: release-please (`googleapis/release-please-action`) fijada a SHA, sobre la
  rama de producción (`main` en proyectos con `develop`/`main`).
- Cada merge a `main` abre o actualiza un PR de release con la versión nueva y
  `CHANGELOG.md`. Mergearlo es decisión humana y crea el tag `vX.Y.Z` y la GitHub Release.
- Una sola fuente de la versión (`pyproject.toml` o `package.json`), que actualiza
  release-please; lo que el producto muestra como versión sale de ahí.
- `docs/releases.md` describe la configuración y qué publica cada release.

Ejemplo de workflow y config para Python y Node: [releases](releases.md).
