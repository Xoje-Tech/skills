# Entrega

## Ramas y commits

- Nunca trabajar sobre la rama principal: rama corta por unidad de trabajo
  (`feat/…`, `fix/…`, `ci/…`, `docs/…`).
- Conventional Commits `tipo(scope): resumen`, con cuerpo que explica qué comportamiento
  cambia y por qué. Tests y docs en el mismo commit que el comportamiento que cubren.
- Commits revisables (alrededor de 400 líneas). Un cambio de alto riesgo (datos, seguridad,
  contratos, CI o despliegue) va en su propio commit.
- Si un agente escribió el cambio, trailer `Co-Authored-By` con herramienta y modelo.

## Pull requests

- Plantilla en `.github/pull_request_template.md`: qué cambia, por qué, cómo se verificó,
  riesgos y evidencia antes/después (salida, captura o video según el cambio).
- PRs grandes se dividen en una cadena de PRs pequeñas.
- Formularios de issues versionados (`.github/ISSUE_TEMPLATE/`) para bugs y pedidos.

## Decisiones humanas

Push, apertura de PR, merge, tag, release y deploy son decisiones del humano. Un agente las
propone con evidencia; no las toma por inferencia ni porque los checks pasaron.

## Versionado

`docs/releases.md` dice cómo se numera (SemVer o calendario), qué dispara una release y
qué se publica. Sin releases todavía, lo dice explícitamente.
