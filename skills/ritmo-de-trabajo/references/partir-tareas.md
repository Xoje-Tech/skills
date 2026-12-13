# Partir y definir tareas

Cómo se dimensiona, se parte y se escribe un issue para que un worker de IA lo resuelva en
un solo PR revisable. La [checklist de Ready](checklist-ready.md) comprueba que se cumpla.

## Tamaño

| Medida | Objetivo | Techo |
| --- | --- | --- |
| Líneas cambiadas sin contar tests, lockfiles ni archivos generados | 100–250 | 400 en total, tests incluidos |
| Archivos tocados | 8 o menos | — |
| Esfuerzo, como si lo hiciera una persona | unas 2 horas | — |

- **Un issue es un PR.** Si el PR del worker pasa de 400 líneas, se parte antes de revisarlo;
  no hay excepciones.
- **Una sola cosa por PR.** Un refactor nunca va junto con un cambio de comportamiento. Los
  tests van en el mismo PR que el código que prueban.
- 400 es un techo, no un objetivo: sobre 200–400 líneas quien revisa deja de encontrar
  errores. Lo chico se justifica por revisar mejor y porque el agente acierta más en tareas
  cortas, no porque se mergee más rápido.

## Secciones obligatorias

1. **Objetivo:** una frase con lo que se va a poder ver o hacer.
2. **Dónde tocar:** archivos y módulos de entrada, más el ADR o el documento que aplica.
3. **Hecho cuando:** lista donde cada punto se comprueba con un test o un comando.
4. **Fuera de alcance:** lo que no entra, nombrado.
5. **Cómo verificar:** los comandos exactos (los de CI del repo).
6. **Tamaño estimado:** archivos y líneas esperadas contra la tabla de arriba. Si pasa, se
   parte.
7. **Ataques como tests**, sólo cuando toca entradas, permisos, rutas, secretos o red: de 2 a
   4 escenarios de atacante que fallan antes del cambio y pasan después.

Además, lo que ya pide la checklist: escenarios cuando cambia el comportamiento, diseño cuando
cambia la UI, riesgo y nivel de merge, dependencias mergeadas.

## Cómo partir

Cortes verticales: cada pieza funciona de punta a punta. Nunca "base de datos / lógica /
pantalla" por separado. En este orden:

1. Comprobar que la tarea tiene un resultado comprobable. Si no, reescribirla antes de partir.
2. Componente nuevo: primero un esqueleto que anda de punta a punta con lo mínimo.
3. Partir por pasos del flujo, después por operación (crear, editar, borrar), por regla, por
   variante de datos y por interfaz.
4. El caso simple primero; las variantes después.
5. Rendimiento, pulido y endurecimiento van en issues propios. Los controles de seguridad
   críticos no se postergan.
6. Si falta conocimiento, una investigación corta (2 horas como máximo) cuyo resultado es una
   respuesta escrita. Es el último recurso.
7. Si una pieza todavía pasa el techo, primero la interfaz compartida y después cada lado.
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
- Si más de 1 de cada 3 PRs se pasa de 400 líneas o hay que partirlo, los issues siguen siendo
  grandes: se baja el tamaño de los issues, no se le exige más a quien revisa.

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
- Ataques como tests: OWASP Abuse Case
  (<https://cheatsheetseries.owasp.org/cheatsheets/Abuse_Case_Cheat_Sheet.html>).
