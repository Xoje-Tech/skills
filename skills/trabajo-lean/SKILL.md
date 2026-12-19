---
name: trabajo-lean
description: Marco Lean que une las prácticas de trabajo de Xoje-Tech (objetivo de valor semanal, carriles, límite de WIP, hipótesis y rebanada, medir, retro) bajo los cinco principios Lean y los siete desperdicios del software, con el control que hace cumplir cada uno y una auditoría Lean del proyecto. Úsala al decidir qué trabajar o qué no, al agregar o quitar una práctica o un ritual, al detectar trabajo que no entrega valor (retrabajo, inventario, proceso de más) o cuando el humano pide revisar si un proyecto aplica Lean; no reemplaza a las skills que implementan cada práctica.
---

# Trabajo Lean

Las prácticas de trabajo no son rituales sueltos: cada una existe para cumplir un principio
Lean y atacar un desperdicio. Esta skill es el mapa; el detalle de cada práctica vive en su
skill. Si una práctica no aparece en el mapa, o no sirve a ningún principio, es proceso de más.

## Principios y dónde se cumplen

| Principio | Qué pide | Práctica | Control que lo hace cumplir |
| --- | --- | --- | --- |
| **Valor** | Definirlo desde lo que el owner puede hacer y hoy no | Objetivo de valor semanal ([ritmo de trabajo](../ritmo-de-trabajo/SKILL.md)); resultado de valor en cada issue | La daily dice cuánto falta; lo que no sirve al objetivo va a la lista de parking |
| **Flujo de valor** | Ver los pasos de idea a uso real y quitar los que no aportan | Dos carriles: la ceremonia crece con el riesgo ([tarea en worktree](../tarea-en-worktree/SKILL.md)) | Lo chico y sin alto riesgo va por el carril rápido, sin issue ni worker |
| **Flujo** | Lotes chicos que avanzan sin esperas | Trunk-based sobre `main`, PRs de unas 400 líneas, ventanas de merge ([estandar proyecto](../estandar-proyecto/SKILL.md)) | Merge por nivel de riesgo; un issue = un PR |
| **Pull** | Empezar sólo lo que hay capacidad de terminar | Definition of Ready, prioridad, límite de WIP ([ritmo de trabajo](../ritmo-de-trabajo/SKILL.md)) | `lanzar-worker` rechaza lo no listo, una cola de 5 PRs o más y workers por encima del cupo |
| **Perfección** | Aprender y mejorar en cada ciclo | Hipótesis falsable y rebanada mínima ([especificar con Gherkin](../especificar-con-gherkin/SKILL.md)); medir y retro ([retrospectiva de épica](../retrospectiva-epica/SKILL.md)) | La rebanada se cierra midiendo; la puerta de la retro antes de la épica siguiente |

## Los siete desperdicios

Al decidir qué hacer, y en cada retro, nombrar el desperdicio por su nombre:

| Desperdicio | Señal en un proyecto | Contramedida |
| --- | --- | --- |
| Trabajo a medio hacer | Ramas, PRs o worktrees abiertos sin avanzar | Terminar antes de empezar; límite de WIP |
| Funcionalidad de más | Algo que ningún escenario ni uso real pidió | Sólo los criterios de aceptación; robustez cuando un fallo real la pide |
| Reaprender | Lo operativo o una decisión vive sólo en una memoria | Runbook en `docs/operacion/`, ADR |
| Traspasos | Un worker relanzado o una duda que se pierde entre sesiones | Issue listo de una vez; carril de dudas |
| Cambio de contexto | Muchas épicas a la vez, interrupciones fuera de bloque | Una rebanada activa; bloques fijos |
| Esperas | PRs que esperan revisión, dudas que esperan al owner | Ventanas de merge; preguntas agrupadas |
| Defectos | Fallos en producción que los tests no vieron | Paridad de los tests con producción; un check que falla primero |

Dos desperdicios extra que se ven seguido con agentes: **retrabajo** (un contrato rehecho
varias veces) e **inventario** (un backlog o lista de issues que crece más rápido de lo que
se cierra). El backlog sin refinar es una línea por idea, no un plan comprometido. La
documentación de más (instrucciones que el modelo ya cumple, docs que repiten el código) también
es inventario: se poda con el ritual de
[poda y aprendizaje](../ritmo-de-trabajo/SKILL.md#poda-y-aprendizaje).

## Al agregar o quitar una práctica

1. Nombrar el principio que cumple y el desperdicio que ataca. Sin las dos cosas, no entra.
2. Buscar en la tabla si ya hay una práctica para eso; si la hay, cambiar esa, no sumar otra.
3. Darle un control: un script o un test que falla, o el punto exacto del ciclo donde se mira
   (daily, definir, retro). Una práctica que nadie revisa se olvida.
4. Actualizar esta tabla y la skill que la implementa en el mismo PR.

Una práctica que lleva dos retros sin evitar ningún desperdicio se quita.

## Auditoría Lean de un proyecto

Cuando el humano la pide, o en la retro de una épica:

1. Por cada principio, buscar evidencia en el repo y en el tablero de que se cumple; citar
   archivo y línea, o el issue/PR. Sin evidencia, es un hueco.
2. Por cada desperdicio, buscar su señal: PRs y ramas abiertos, issues abiertos contra los
   cerrados en las últimas semanas, líneas de proceso contra líneas de producto, contratos o
   esquemas rehechos, fallos que se escaparon a producción.
3. Revisar la última épica: si su hipótesis se midió y qué resultó. Una hipótesis sin
   medición es el ciclo de aprendizaje abierto.

## Reporte

- Por principio: se cumple, hueco o parcial, con la evidencia.
- Desperdicios encontrados, del más caro al más barato, con su contramedida.
- Las prácticas que no sirven a ningún principio, propuestas para quitar.
- Una sola acción siguiente, la de más valor por esfuerzo.
