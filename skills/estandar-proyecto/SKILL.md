---
name: estandar-proyecto
description: Define cómo tiene que estar armado un repositorio de Xoje-Tech (estructura, AGENTS.md, ADR, calidad local igual a CI, hooks, secretos, skills y MCP fijados a commit, commits y PRs) y cómo auditar o completar uno existente. Úsala al crear un proyecto nuevo, al preparar su andamiaje o al revisar si un repo cumple el estándar; no sustituye las skills de cada tecnología ni impone un stack.
---

# Estándar de proyecto

Un proyecto cumple el estándar cuando un agente o una persona nueva puede, sin preguntar,
saber qué es, levantarlo, verificarlo igual que CI y entregar un cambio revisable. El estándar
fija **qué tiene que existir y qué garantiza**, no qué tecnología usar: el stack lo decide cada
proyecto en un ADR.

## Cómo aplicarla

1. **Proyecto existente:** auditar antes de escribir. Recorrer la lista de abajo y reportar
   cada punto como cumple, falta o no aplica (con el motivo). No reorganizar lo que ya es
   coherente; proponer lo que falta y esperar aprobación si cambia estructura o CI.
2. **Proyecto nuevo:** crear primero `AGENTS.md`, el ADR del stack y el comando de
   verificación; después el código. Cada pieza nueva entra con su comprobación.
3. Una convención que el usuario corrige se convierte en regla que falla (lint o test) antes
   que en prosa. Prosa sólo cuando ninguna herramienta la puede comprobar exacta.

## Lista mínima

| Área | Tiene que existir | Detalle |
| --- | --- | --- |
| Estructura | `AGENTS.md`, `README.md`, `docs/adr/`, `docs/operacion/` si el proyecto corre en algún lado, backlog en issues de GitHub con formularios, fronteras entre capas comprobadas | [estructura](references/estructura.md) |
| Calidad | Un comando `verify` que es exactamente lo que corre CI; hook de pre-commit versionado; escaneo de secretos; cobertura con umbral medido | [calidad y CI](references/calidad-ci.md) |
| Skills y MCP | Skills por tarea fijadas a commit, fuente propia separada de lo desplegado, chequeo de drift, plantillas de actualización automática copiadas de `gestionar-skills-apm`, MCP con permisos mínimos documentados | [skills y MCP](references/skills-mcp.md) |
| Documentación | Un tipo por archivo con front-matter `tipo` y `estado`, índice `docs/README.md` y un test de estructura de docs; nada de tours del código | [documentación](references/documentacion.md) |
| Verificación como usuario | `docs/verificacion.md`: levantarlo desde un clon limpio, cargar datos de prueba, qué camino recorrer y qué evidencia mostrar | [verificación como usuario](references/verificacion-usuario.md) |
| Rama por defecto | `main` como rama por defecto en GitHub (`gh repo view --json defaultBranchRef`) y única rama larga (trunk-based, sin `develop`) | Regla "Rama por defecto `main`" abajo |
| Entrega | Carril rápido sin issue para lo chico y sin alto riesgo, issue para el carril completo, Conventional Commits, ramas cortas, PR con plantilla (con Risk y How to revert), evidencia y `Closes #n`, `REVIEW.md` en la raíz con los criterios de juicio del revisor, nada de push ni merge sin decisión humana; SemVer y `CHANGELOG.md` con release-please (workflow fijado a SHA, `release-please-config.json`, `.release-please-manifest.json`) | [entrega](references/entrega.md), [review](references/review.md), [releases](references/releases.md), [tarea desde issue](references/tarea-desde-issue.md), [tarea en worktree](../tarea-en-worktree/SKILL.md) (Orca) |

## Reglas que no se negocian

- **Lo local y CI corren lo mismo.** Si CI comprueba algo que no se puede correr en local con
  un comando documentado, el estándar no se cumple.
- **No se debilita un control para pasar.** Ni borrar tests, ni bajar umbrales, ni
  `--no-verify`. Si no pasa, el trabajo está incompleto y se reporta con el error exacto.
- **Nada de secretos versionados.** Ni `.env`, ni claves de servicio. Un hallazgo del escáner
  es un fallo real: se saca del commit y se rota la credencial.
- **Toda dependencia de terceros fijada.** Acciones de CI y skills de terceros a un SHA;
  paquetes con lockfile commiteado.
- **Rama por defecto `main`.** La rama por defecto de GitHub es `main` en todos los repos y
  es la única rama larga: trunk-based, sin `develop` ni PRs de sincronización. La herramienta
  de releases fija `target-branch: main` de forma explícita y los PRs de trabajo pasan
  siempre `--base` (`gh pr create --base main`). Un repo que todavía tiene `develop` lo mergea a `main`, mueve sus
  PRs abiertos a `main` y lo borra.
- **Lean: valor primero.** Cada cambio entrega lo mínimo que se puede usar; la robustez extra
  entra cuando un fallo o un uso real la pide. La ceremonia (issue, worker, escenarios,
  mockup) crece con el riesgo, no por defecto
  ([tarea en worktree](../tarea-en-worktree/SKILL.md)). El mapa de principios Lean y
  desperdicios: [trabajo Lean](../trabajo-lean/SKILL.md).
- **Lo operativo vive en el repo.** Cómo se accede, se despliega, se vuelve atrás y se
  diagnostica el proyecto está en `docs/operacion/` ([estructura](references/estructura.md)),
  nunca sólo en la memoria de un agente o de una persona. Si algo operativo se pregunta dos
  veces, va ahí.
- **Decisión con consecuencias ⇒ ADR.** Elegir stack, base de datos, autenticación o forma de
  desplegar sin ADR deja al siguiente agente adivinando.
- **Las reglas duras del proyecto viven en `AGENTS.md`** y cada una apunta a la comprobación
  que la hace cumplir, si existe.
- **Las instrucciones se podan y la deuda va a issues.** `AGENTS.md`, `REVIEW.md` y las
  skills se auditan, un hallazgo repetido se vuelve regla y la deuda técnica es un issue con
  label: [poda y aprendizaje](../ritmo-de-trabajo/SKILL.md#poda-y-aprendizaje).

## Al terminar

Reportar la tabla de cumplimiento con evidencia (comando corrido y su salida resumida), lo que
quedó pendiente y por qué. No declarar cumplido un punto que no se comprobó.
