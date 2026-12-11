---
name: disenar-interfaz-web
description: "Da a una interfaz web un proceso de calidad agnóstico de stack - sistema visual en DESIGN.md, mapa de flujos como datos (docs/flows.yaml) con test de alcanzabilidad, checks automáticos (impeccable detect, axe, capturas en 375, 768 y 1280 px) y checklist de Leyes de UX en el PR. Úsala al crear o cambiar pantallas, rutas o navegación de una app web, al preparar el andamiaje de UI de un proyecto, o cuando aparecen páginas sin entrada o estilos que no siguen un sistema; no reemplaza la revisión manual de accesibilidad."
---

# Diseñar interfaz web

Una UI de calidad se puede comprobar: tiene un sistema visual escrito, cada pantalla tiene una
forma de llegar a ella haciendo clic, y cada cambio pasa por checks que la ven renderizada.
Esta skill instala esas tres cosas en el proyecto y las usa en cada cambio de UI. No depende
del stack: los ejemplos usan Python o TypeScript y se traducen al test runner del proyecto.

## Qué deja en el proyecto

| Archivo | Qué es | Detalle |
| --- | --- | --- |
| `DESIGN.md` (raíz) | Sistema visual que leen los agentes: tokens en front matter y reglas en prosa | [design-md](references/design-md.md) |
| `docs/flows.yaml` | Rutas GET, enlaces entre ellas y recorridos de usuario, como datos | [mapa de flujos](references/mapa-de-flujos.md) |
| Test de alcanzabilidad | Toda ruta GET tiene una entrada; un recorrido que sólo hace clic llega a todas | [mapa de flujos](references/mapa-de-flujos.md#tests) |
| Checks de UI | `impeccable detect`, axe y capturas en 375, 768 y 1280 px, en local y también en CI | [checks](references/checks.md) |
| Checklist del PR | Leyes de UX revisadas en cada PR que toca UI | [leyes de UX](references/leyes-ux.md) |

`AGENTS.md` enlaza `DESIGN.md` y `docs/flows.yaml`: todo agente que toca una plantilla, una
ruta o un estilo los lee antes.

## Reglas

- **Herramientas por [incorporar-tecnologia](../incorporar-tecnologia/SKILL.md).** impeccable,
  Playwright, axe y Modern Web Guidance entran fijados (versión exacta en el lockfile del
  proyecto, fuente revisada a SHA) y con aprobación del humano. Esta skill no instala nada
  por su cuenta.
- **El sistema manda.** Colores, tipografía, espaciado y componentes salen de `DESIGN.md` y de
  los componentes del proyecto. Un valor nuevo se agrega primero a `DESIGN.md` (y a los tokens
  del código) en el mismo PR; nunca un estilo suelto en una pantalla.
- **El color nunca lleva el significado solo:** cada estado tiene también ícono o texto.
- **Plataforma antes que JavaScript propio.** Para diálogos, pestañas, popovers, transiciones o
  tema oscuro, buscar primero la guía de Modern Web Guidance
  (`npx modern-web-guidance@<versión> search "<tarea>"` y `retrieve <id>`) y usar el elemento
  o la API nativa que recomienda.
- **Toda ruta nueva entra al mapa** en el mismo PR, con al menos un enlace o botón que lleve a
  ella. Un formulario no cuenta como única entrada a una pantalla que se puede ver.
- **Los checks corren en local en todo cambio de UI**, incluidas maquetas y artboards de
  diseño, exista o no la CI. La CI es un segundo lugar donde corren, no una condición para
  correrlos. Si una herramienta no puede correr (no está aprobada, falla el entorno), es un
  bloqueo que se reporta con su motivo, nunca "pendiente para otro issue".
- **Los checks se corrigen, no se silencian.** Ignorar una regla de impeccable o de axe va con
  comentario en línea y motivo, y se revisa en el PR.
- Esta skill cubre el proceso y los checks automáticos; la revisión manual de accesibilidad
  (teclado, lector de pantalla, contraste en contexto) sigue siendo necesaria.

## Pasos

### Preparar el proyecto (una vez)

1. Proponer las herramientas con [incorporar-tecnologia](../incorporar-tecnologia/SKILL.md)
   (versiones y SHA en [checks](references/checks.md#versiones-revisadas)) y esperar aprobación.
2. Escribir `DESIGN.md` a partir de los tokens y componentes que ya existen, con el formato de
   [design-md](references/design-md.md). Terminado cuando cada token del código está en
   `DESIGN.md` y cada color tiene rol.
3. Listar las rutas GET de la app y escribir `docs/flows.yaml` con sus enlaces y 3 a 5
   recorridos de usuario. Las rutas sin entrada que aparezcan son hallazgos: se arreglan o se
   anotan como issue.
4. Agregar los dos tests de alcanzabilidad y los checks de UI al comando de verificación del
   proyecto y a CI (el mismo comando en los dos).
5. Enlazar `DESIGN.md` y `docs/flows.yaml` desde `AGENTS.md`.

### En cada cambio de UI

1. Leer `DESIGN.md` y la parte de `docs/flows.yaml` que toca el cambio.
2. Si agrega o cambia rutas o enlaces, actualizar `docs/flows.yaml` primero; el test de
   alcanzabilidad falla hasta que la pantalla tenga entrada.
3. Implementar con los componentes y tokens del sistema.
4. Correr en local la verificación: tests de alcanzabilidad, `impeccable detect` sobre los
   archivos y la URL local, axe por página y capturas en 375, 768 y 1280 px.
5. Completar en el PR la [checklist de Leyes de UX](references/leyes-ux.md) y adjuntar las
   capturas antes y después, visibles en el cuerpo (formato en
   [create-pull-request](../create-pull-request/SKILL.md#screenshots)).

## Reporte

Este es el criterio de terminado: el cambio no está terminado mientras falte un punto, salvo
que esté marcado como bloqueo con su motivo.

Rutas y recorridos tocados, resultado de cada check (con hallazgos corregidos o ignorados y su
motivo), capturas adjuntas, checklist de Leyes de UX y lo que quedó sin revisar a mano.
