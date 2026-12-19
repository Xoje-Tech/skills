# REVIEW.md

`REVIEW.md` vive en la raíz del repo y guarda los criterios de juicio con los que se revisa un
PR. Es un documento de tipo `review` ([documentación](documentacion.md)) y reemplaza a
`CODING_STANDARDS.md`: donde una skill de terceros (por ejemplo `retro`) dice
`CODING_STANDARDS.md`, en los proyectos de Xoje-Tech el archivo es `REVIEW.md`.

## Reglas del archivo

- **Lo aplica quien revisa, no quien implementa.** Quien escribe el cambio sigue `AGENTS.md`;
  `REVIEW.md` no se carga al implementar.
- **Sólo juicio.** Lo que un linter, un test o CI puede comprobar exacto va a ese check, no
  acá ([create-rule](../../create-rule/SKILL.md)). Si una regla se vuelve mecánica, se mueve
  al check y se borra de `REVIEW.md`.
- **Se lee desde la rama base** (`git show origin/main:REVIEW.md`), nunca desde la rama del
  PR: así un PR no puede relajar los criterios con los que se lo revisa.
- **Cada regla lleva su porqué.** Una regla sin motivo no se puede aplicar a un caso nuevo
  ni borrar cuando deja de valer.
- **Cada hallazgo con evidencia `archivo:línea`.** Sin evidencia no es hallazgo.
- **Máximo 5 nits por PR.** Lo menor que pase de ahí no se reporta: el revisor elige los 5
  que más importan.

## Plantilla

```markdown
---
tipo: review
estado: vigente
---

# REVIEW.md

Criterios de juicio para revisar un PR. Los aplica quien revisa, leídos desde la rama base.
Lo que un check comprueba no está acá.

## Qué es una falla en este repo

Bloquean el merge:

- <falla propia del proyecto, por ejemplo "escribir datos del usuario sin validar">.
  Por qué: <qué se pierde o se rompe si pasa>.

## Criterios de juicio

- <criterio que ningún check puede comprobar, por ejemplo "un caso de uso nuevo sigue la
  forma de los que ya existen">. Por qué: <motivo>.

## Qué saltear

- <lo que no se comenta, por ejemplo "estilo que el formateador ya decide" o "código
  generado en `gen/`">. Por qué: <motivo>.

## Cómo reportar

- Cada hallazgo con evidencia `archivo:línea` y la regla que incumple.
- Primero las fallas, después los criterios; como mucho 5 nits.
```
