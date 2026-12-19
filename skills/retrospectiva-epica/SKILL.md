---
name: retrospectiva-epica
description: Conduce la retrospectiva al cerrar una épica trabajada con workers, sumando a la skill retro el valor de producto contra los escenarios, el vocabulario, la orquestación y el compromiso de aplicar las acciones antes de la siguiente épica, y el paso medir con uso real al cerrar cada rebanada. Úsala cuando el humano pide una retrospectiva de una épica, al cerrar una rebanada o antes de lanzar la orquestación de la épica siguiente.
disable-model-invocation: true
---

# Retrospectiva de épica

Una épica cerrada es evidencia para mejorar la siguiente. Esta skill suma a
[retro](../retro/SKILL.md) lo que pasa en una épica con varios workers; durante la retro
**no se cambia nada**: se decide qué cambiar y se aplica después.

## Medir al cerrar cada rebanada

Una rebanada ([especificar con Gherkin](../especificar-con-gherkin/SKILL.md)) se cierra con
este paso, no sólo con sus merges, y antes de planificar la siguiente:

1. **Uso real.** El owner usa el producto para la tarea de la hipótesis (producir un video de
   verdad, no una demo guiada).
2. **Registro.** El orquestador anota en la épica el valor medido de la métrica de la
   hipótesis y cada cosa que bloqueó o frenó al owner: en qué paso y cuánto tiempo costó.
3. **Decidir** con el owner: la hipótesis se confirma, se ajusta o se descarta. Lo que más
   bloqueó o frenó define la rebanada siguiente, que sale del backlog y se especifica; si se
   descarta, el backlog de esa hipótesis se cierra.

Terminado cuando la épica tiene el valor medido, lo que bloqueó o frenó y la decisión, con
la rebanada siguiente (o el descarte) escrita. La retro completa de abajo queda para el
cierre de la épica.

## Pasos

1. **Reunir evidencia.** Issues y PRs de la épica (`gh issue view`, `gh pr view --comments`),
   el `.feature` de sus capacidades, las conversaciones y la memoria del proyecto. Anotar
   hechos con número: PRs devueltos, horas de un worker bloqueado, vueltas por una ambigüedad.
2. **Candidatos de retro.** Aplicar los pasos de [retro](../retro/SKILL.md) (entorno del agente:
   checks automáticos, navegación, `AGENTS.md`, herramientas, acceso a información).
3. **Candidatos propios de la épica.** Revisar, con evidencia, cada una de estas lentes:

   | Lente | Pregunta |
   | --- | --- |
   | Valor | ¿Los escenarios de [especificar con Gherkin](../especificar-con-gherkin/SKILL.md) se cumplen usando el producto, no sólo los checkboxes? ¿Faltó algún escenario? ¿Cada rebanada se midió con uso real contra su hipótesis? |
   | Vocabulario | ¿Qué término se entendió de dos formas y cuánto costó? ¿Está en el glosario? |
   | Verificación | ¿Qué encontró el humano, el navegador o un verificador que la suite no vio? |
   | Orquestación | ¿Workers o esperas bloqueados, ramas atrasadas, issues cerradas a mano, prompts mal entregados? |
   | Flujo escrito | ¿La skill del flujo dice lo que de verdad hicimos? ¿Hay pins desactualizados? |

4. **Presentar** candidatos ordenados por severidad, cada uno con evidencia, causa y una acción
   propuesta. Preferir un check que falle antes que una regla escrita; un hallazgo repetido
   en varios PRs sigue la [poda y aprendizaje](../ritmo-de-trabajo/SKILL.md#poda-y-aprendizaje). Mostrar también lo que
   funcionó y conviene mantener. Preguntar al humano qué vio y no está en la lista.
5. **Elegir** con el humano 3 o 4 temas. Para cada uno: una acción concreta (issue, cambio de
   skill, check o configuración) con dueño.
6. **Comprometer.** Crear las issues o PRs de las acciones elegidas con aprobación del humano
   y versionar la lista de acciones de la retro (por ejemplo `docs/retros/<épica>.md`), cada
   una con su enlace y estado.

## Puerta antes de la siguiente épica

La lista de acciones de la última retro es la puerta: **no se lanza ninguna épica** (ni su
primer worker) mientras quede una acción abierta. Antes de lanzar, recorrer la lista y
comprobar cada acción en su fuente (PR mergeado, issue cerrado, configuración visible). Una
acción sólo sale de la lista aplicada o pospuesta por el humano de forma explícita, con el
motivo anotado; "la hacemos durante la épica" no la cierra. Si al lanzar falta alguna,
reportar cuáles y parar.

## Reporte

Temas elegidos con causa y acción, acciones creadas (enlaces), lo que se mantiene y lo que
quedó pospuesto.
