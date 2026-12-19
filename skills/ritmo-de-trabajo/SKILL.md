---
name: ritmo-de-trabajo
description: Ciclo diario de trabajo con workers de IA - objetivo de valor semanal, bloques horarios (daily, ventanas de merge, desarrollo, definir), Definition of Ready del carril completo, carril de dudas, merge por nivel de riesgo, cola de revisión y reporte diario. Úsala al empezar una sesión de orquestador, antes de lanzar un worker o mergear, al planificar el día siguiente o al escribir el reporte diario.
---

# Ritmo de trabajo

El día se trabaja en bloques fijos y el horizonte es **día a día**: la sesión de definir
planifica sólo el día siguiente. La semana tiene 6 días de trabajo iguales y el **jueves** es
de descanso. El orquestador aplica esta skill junto con
[tarea en worktree](../tarea-en-worktree/SKILL.md), que define cómo se lanza y se cuida cada
worker. Cada práctica de esta skill cumple un principio Lean; el mapa y cómo agregar o quitar
una está en [trabajo Lean](../trabajo-lean/SKILL.md).

## Objetivo de valor semanal

Cada semana arranca con **un objetivo de valor**: una frase con lo que el owner va a poder
hacer al final de la semana que hoy no puede ("el viernes veo en Inicio los vídeos que esperan
mi aprobación"), y la lista corta (3 a 5 cosas) que lo entrega. Lo que no sirve a ese objetivo
espera, salvo un fallo real en producción. El hardening que no pidió un fallo real va a una
lista de parking, no al trabajo de la semana. La daily dice cuánto falta para el objetivo.

## Bloques (Europe/Madrid)

| Bloque | Hora | Qué entra |
| --- | --- | --- |
| Daily | 09:00–09:15 | Presentar el [reporte diario](references/reporte-diario.md) del día anterior y el plan con estimaciones |
| Ventana de merge | 09:15–09:45 | El humano revisa los PRs de su nivel (ver Merge por riesgo) |
| Desarrollo | 09:45–15:30 | Lanzar y cuidar workers; sin interrupciones salvo bloqueos reales de seguridad o datos |
| Ventana de merge | 15:30–16:00 | Igual que la de la mañana |
| Definir | 16:00–19:00 | Responder dudas de producto, aprobar diseños, acordar escenarios, partir en issues listos para mañana |

En definir, una épica nueva empieza por su hipótesis y su rebanada mínima, y sólo se parten
los issues de la rebanada ([especificar con Gherkin](../especificar-con-gherkin/SKILL.md)).

**Al empezar cada sesión**, leer el reloj con [`scripts/ritmo`](scripts/ritmo) (imprime el
bloque actual y el siguiente; `--bloque` sólo la clave), decir en qué bloque estamos y hacer
sólo lo que le corresponde. El script es la única fuente de los horarios: `lanzar-worker`
no los repite, le pregunta `ritmo --bloque` (ver
[tarea en worktree](../tarea-en-worktree/SKILL.md) para cómo lo encuentra). Los workers nunca corren sin atender fuera del bloque de
desarrollo ni de noche. La ventana de 5 horas de uso del modelo empieza con el primer
lanzamiento; el chat de la sesión de definir gasta el mismo presupuesto.

`ritmo` también imprime cuánto de esa ventana se usó (`Cupo IA: 62% de la ventana de 5 h (se
renueva 16:10)`; `--cupo` sólo el número o `desconocido`; `--cupo-detalle` el número y los
minutos hasta renovarse, `62 150`, o `desconocido`). Lo lee del archivo que escribe la
extensión [cupo-ia](extensions/cupo-ia.ts), que el dueño instala en
`~/.pi/agent/extensions/cupo-ia.ts`: copia el dato que Claude manda en cada respuesta, el
mismo que muestra la barra de Gentle Shell. Sin dato de los últimos 10 minutos dice
`sin dato reciente`.

## Definition of Ready

Vale para el carril completo de [tarea en worktree](../tarea-en-worktree/SKILL.md); el carril
rápido no tiene issue ni tablero. Ningún issue se lanza sin estar **listo**: el ítem del tablero "Trabajo" tiene
`Etapa = Listo`. El trabajo que no está listo vive como borrador en el tablero; aprobarlo en
la sesión de definir lo convierte en issue del repo correcto con `Etapa = Listo`. Antes de
marcarlo, recorrer la [checklist de Ready](references/checklist-ready.md) punto por punto.
Cómo se dimensiona, se parte y se escribe cada issue, y cuándo va una épica:
[partir y definir tareas](references/partir-tareas.md). El
tablero y sus comandos: [tablero Trabajo](references/tablero-trabajo.md).

`lanzar-worker` rechaza (sin crear ni enviar nada) un issue que no esté listo, un lanzamiento
fuera del bloque de desarrollo, una cola de 5 o más PRs y un worker más de los que deja el
cupo de IA. El cupo no frena: ajusta cuántos workers pueden correr según el ritmo de gasto
hasta la renovación (`ritmo --cupo-detalle`). Si el ritmo actual llega al 100% antes de
renovarse, baja a 2 o a 1 worker; nunca menos de 1, salvo con el cupo al 95% o más y más de
30 minutos para renovarse. Si es desconocido sólo avisa y deja 3 (la cuenta, en
[tarea en worktree](../tarea-en-worktree/SKILL.md)). Sólo se fuerza con
el OK explícito del humano, con `--forzar "<motivo>"`, que deja el motivo como comentario en
el issue. Todo lanzamiento, también el de mantenimiento, va con su issue: sin `--issue` no se
lanza, ni forzado.

## Prioridad

Cada issue en `Listo` lleva `Prioridad` (Alta, Media o Baja), campo del tablero que pone el
owner o se acuerda en la sesión de definir. Criterio: primero lo que necesita la rebanada
actual, después lo que más desbloquea. Un issue en `Listo` sin `Prioridad` es un hueco de
definir: el orquestador le propone una al owner y no lo lanza hasta que la tenga.

Al liberarse un lugar de worker, el orquestador lanza sin preguntar el primer issue de
`Listo` por `Prioridad` (Alta > Media > Baja; a igual prioridad, el que más desbloquea y
después el más antiguo) que pueda empezar ya: sin dependencia abierta ni choque con el
trabajo en curso (por ejemplo, dos issues que editan el mismo archivo). Sólo le pregunta al
owner ante un empate real que no puede romper o cuando el issue mismo pide un OK explícito.

## Carril de dudas

Una duda nunca deja a un worker esperando al humano:

- **Técnica** (cómo implementar dentro del alcance): la decide el orquestador y la anota en
  el issue con el motivo.
- **De producto** (qué debe hacer el producto, alcance, textos visibles): comentario en el
  issue con la etiqueta `duda-producto`; el worker sigue con lo que no depende
  de ella y la deja como pregunta en el PR. La sesión de definir las lista
  (`gh issue list --label duda-producto`) y el humano las responde.

## Cómo preguntarle al owner

- Una decisión por mensaje, con las opciones y la recomendación.
- Nada que el owner no pidió: ni planes ni propuestas extra.
- Lenguaje simple y un ejemplo concreto antes de cualquier término técnico ("si apruebas
  el guion y después cambias de fase, la aprobación se pierde", no "el hash invalida el
  binding").
- Si el owner dice "para" o "explicame", dejar lo que se estaba haciendo y explicar,
  sin preguntar nada en ese mensaje.

## Merge por riesgo

| Nivel | Qué cambia | Quién mergea |
| --- | --- | --- |
| Bajo | Docs, tests, sin ítem de alto riesgo, CI verde (carril rápido o issue aprobado) | El orquestador, sin esperar; lo lista en el reporte diario |
| Medio | UI visible, cambios de comportamiento, contratos | El humano, en una ventana de merge |
| Alto | Seguridad, firmas o aprobaciones, despliegue, datos | Verificación independiente y decisión del humano |

En duda entre dos niveles, el más alto.

## Cola de revisión

Como mucho **3 workers** a la vez (menos si el cupo de IA no llega a la renovación) y ningún lanzamiento nuevo mientras **5 o más PRs no
borrador** esperan revisión del humano en los repos configurados. Los PRs de bots
(release-please y cualquier autor bot) no cuentan; tampoco cuentan como workers la sesión
del orquestador ni las del humano, sólo los lanzados con `lanzar-worker`. Con la cola llena, el
bloque de desarrollo se dedica a cuidar los PRs abiertos y a mergear los de nivel bajo.

## Poda y aprendizaje

Las instrucciones envejecen y los hallazgos se repiten. Este ritual es la única fuente de
cómo se podan y cómo un hallazgo se vuelve regla; las demás skills lo enlazan.

- **Poda en cada cambio de modelo.** Al pasar a otro modelo (o a otra versión del mismo),
  auditar `AGENTS.md`, `REVIEW.md` y las skills del proyecto: quitar cada línea que el
  modelo ya cumple sin que se la digan, que repite otra fuente o que ningún check ni hallazgo
  sostiene. Lo que queda tiene que decir algo que el código no cuenta
  ([documentación](../estandar-proyecto/references/documentacion.md)).
- **Hallazgo repetido, regla.** Un hallazgo de revisión que aparece en 2 o más PRs se
  convierte en test, lint o línea de `REVIEW.md` ([review](../estandar-proyecto/references/review.md)),
  en ese orden de preferencia, con enlace a los PRs donde apareció. Lo detecta la retro
  ([retro](../retro/SKILL.md) o [retrospectiva de épica](../retrospectiva-epica/SKILL.md)).
- **Deuda técnica, issue.** La deuda que no se paga en el PR que la descubre va a un issue
  con la etiqueta `deuda-tecnica` (qué, dónde y qué cuesta dejarla), nunca a un TODO en el
  código ni a una lista en un doc.

## Reporte diario

Al cerrar el día (o en la daily, si no se hizo), completar la
[plantilla](references/reporte-diario.md), presentarla en el chat y guardarla en el vault del
humano en `machine/agent-logs/daily/<YYYY-MM-DD>.md`. La ruta del vault es configuración
(`RITMO_VAULT`), está fuera de todo repo y nunca se escribe en uno.

## Reporte

Terminado significa, cada punto hecho o bloqueado con motivo:

- El bloque actual se dijo al empezar y lo hecho le correspondía.
- Cada lanzamiento tiene su issue, que estaba en `Listo` o tiene su `--forzar` con motivo
  en el issue.
- Cada lanzamiento sin preguntar fue el primero de `Listo` por `Prioridad` que podía empezar.
- Cada duda está decidida y anotada (técnica) o etiquetada `duda-producto` (producto).
- Cada merge del orquestador es de nivel bajo y figura en el reporte diario.
- El reporte diario está en el chat y en el vault.
- Cada pregunta al owner fue una sola decisión, en lenguaje simple y con ejemplo.
- Tras un cambio de modelo, la poda está hecha; cada hallazgo repetido tiene su regla.
