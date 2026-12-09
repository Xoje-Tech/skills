# Herramientas por stack

La herramienta se incorpora con la skill `incorporar-tecnologia` (fijada a versión, con
aprobación). Estas son las de referencia; un proyecto puede elegir otra en un ADR.

| Stack | Herramienta | Notas |
| --- | --- | --- |
| JavaScript / TypeScript | `@cucumber/cucumber` (Cucumber.js) | Configuración en `cucumber.mjs`, pasos en `*.steps.mjs`; reporte HTML con `--format html:<ruta>` |
| Python | `pytest-bdd` | Se integra con la suite de pytest y sus fixtures; `scenarios("<archivo>.feature")` en el módulo de test |

## Suite de aceptación

- Comando propio (por ejemplo `test:acceptance`), documentado en `AGENTS.md` y corrido por CI.
- Lee sólo la carpeta ejecutable, nunca `docs/product/features/`.
- Cada escenario prepara sus datos y no depende del orden de ejecución.
- Los pasos hablan con el producto por su interfaz pública (HTTP, CLI, navegador o emulador),
  no por su almacenamiento interno.
- Si un escenario falla, el comando falla; el reporte se sube como artefacto de CI.

## Qué va dónde

| Pregunta | Capa |
| --- | --- |
| ¿El negocio reconoce el compromiso? | Escenario de aceptación |
| ¿Es una variante técnica, un límite o una validación? | Test unitario o de reglas |
| ¿Es la experiencia en el navegador y el cableado? | Test de navegador |
