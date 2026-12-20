# Partir y definir tareas

Cómo se dimensiona, se parte y se escribe un issue para que un worker de IA lo resuelva en
un solo PR. La [checklist de Ready](checklist-ready.md) comprueba que se cumpla.

## Tamaño: un resultado de valor que cabe en el apetito

- **Un issue es un resultado de valor**, comprobable por sí solo, y un PR. No se parte por
  repo, por capa ni por paso técnico: si un paso no entrega nada comprobable por sí mismo, va
  junto con el siguiente.
- **Apetito, no estimación:** el resultado tiene que entrar en unas 2 horas de worker. Si no
  entra, se achica el problema o se separa una parte con valor propio; el worker que llega al
  apetito sin terminar para y reporta, no amplía.
- **Las líneas son un aviso para quien revisa, no una regla para partir.** Más de unas 400
  líneas de código (sin contar tests, lockfiles ni archivos generados) se anotan en el PR
  para revisarlas con más cuidado. Los tests no cuentan para partir.
- **Una sola cosa por PR.** Un refactor nunca va junto con un cambio de comportamiento. Los
  tests van en el mismo PR que el código que prueban.
- **Lo mecánico va por el carril rápido** aunque toque un contrato, si no cambia el
  comportamiento (por ejemplo, subir un pin con sus tests ya existentes).

## Plantilla del issue

El humano escribe qué y por qué; el worker planifica el cómo al lanzarse. Nada de lo que el
agente encuentra leyendo el repo va en el issue: envejece antes de usarse.

1. **Título:** el resultado de valor y dónde ocurre.
2. **Objetivo y por qué:** 2 a 4 líneas: qué cambia para quien usa el producto y lo que el
   agente no puede sacar del repo (decisiones tomadas fuera, preferencia entre enfoques).
3. **Hecho cuando:** 3 a 5 criterios observables (qué se hace y qué pasa). Un caso negativo
   sólo si ese fallo es grave. Un test por criterio; tests de más no suman.
4. **Contexto:** 1 a 3 punteros (un ADR, un patrón a imitar, una decisión no escrita). Sin
   archivos ni números de línea.
5. **Fuera de alcance:** los límites, y cuándo parar y avisar.
6. **Apetito:** el tope de tiempo de worker.
7. **Invariantes**, sólo para seguridad o datos irreversibles: lo que no debe poder pasar, sin
   escribirlo como tests.

Los comandos de verificación viven en `AGENTS.md` y CI; el nivel de riesgo y de merge, en la
[tabla de merge](../../estandar-proyecto/references/entrega.md); no se copian en cada issue.

## Cómo partir

Sólo se parte lo que no cabe en el apetito. Cortes verticales: cada pieza funciona de punta a
punta. Nunca "base de datos / lógica / pantalla" ni "un repo / el otro" por separado. En
este orden:

1. Comprobar que la tarea tiene un resultado comprobable. Si no, reescribirla antes de partir.
2. Componente nuevo: primero un esqueleto que anda de punta a punta con lo mínimo.
3. Partir por pasos del flujo, después por operación (crear, editar, borrar), por regla, por
   variante de datos y por interfaz.
4. El caso simple primero; las variantes después.
5. Rendimiento, pulido y endurecimiento van en issues propios. Los controles de seguridad
   críticos no se postergan.
6. Si falta conocimiento, una investigación corta (2 horas como máximo) cuyo resultado es una
   respuesta escrita. Es el último recurso.
7. Si una pieza todavía no cabe en el apetito, primero la interfaz compartida y después cada
   lado.
8. Preferir el corte que deja descartar una pieza de poco valor y el que da piezas de tamaño
   parecido.

*Ejemplo:* los borradores del guion no van en un issue. Se parten en "guardar y descartar un
borrador", después "editar texto y tiempo en pantalla", después "agregar, quitar y reordenar
beats".

## Épicas

Una épica cuando hacen falta más de 3 issues, una decisión de diseño (ADR) antes, o tocar
varios componentes. La épica sólo tiene su hipótesis, su rebanada mínima, el backlog sin
refinar y cuándo se da por terminada
([especificar con Gherkin](../../especificar-con-gherkin/SKILL.md)); nunca lleva código. Se
escriben sólo los issues de la rebanada en curso: los siguientes salen de medirla.

## Medir

- Se cuentan issues cerrados por semana; no se estiman puntos.
- Se mide el tiempo de lanzar el worker a mergear y cuántos issues se cerraron para un mismo
  resultado de valor: si un resultado necesitó más de un issue, estaba cortado por capa.

## Fuentes

- Revisión de código: SmartBear/Cisco, 200–400 líneas por revisión
  (<https://smartbear.com/learn/code-review/best-practices-for-peer-code-review/>); Google,
  cambios chicos (<https://google.github.io/eng-practices/review/developer/small-cls.html>);
  sin relación entre tamaño y tiempo de merge, Kudrjavets et al., MSR 2022
  (<https://doi.org/10.1145/3524842.3528448>).
- Lotes chicos y adopción de IA: DORA (<https://dora.dev/capabilities/working-in-small-batches/>).
- Agentes: METR, horizonte de tareas
  (<https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/>); Anthropic,
  una funcionalidad por vez
  (<https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents>);
  GitHub Copilot
  (<https://docs.github.com/en/copilot/tutorials/coding-agent/get-the-best-results>); Devin
  (<https://docs.devin.ai/essential-guidelines/when-to-use-devin>).
- Partir historias: Richard Lawrence
  (<https://www.humanizingwork.com/the-humanizing-work-guide-to-splitting-user-stories/>);
  INVEST, Bill Wake (<https://xp123.com/invest-in-good-stories-and-smart-tasks/>).
- Plantilla y detalle justo a tiempo: Factory
  (<https://factory.com/articles/coding-agent-task-specifications>); Claude Code
  (<https://code.claude.com/docs/en/best-practices>); Spotify
  (<https://engineering.atspotify.com/2025/11/context-engineering-background-coding-agents-part-2>);
  Kiro, invariantes (<https://kiro.dev/docs/specs/best-practices/>).
- Apetito: Shape Up (<https://basecamp.com/shapeup/1.2-chapter-03>). Riesgo de una Definition
  of Ready rígida: Mike Cohn
  (<https://www.mountaingoatsoftware.com/agile/the-dangers-of-a-definition-of-ready>).
