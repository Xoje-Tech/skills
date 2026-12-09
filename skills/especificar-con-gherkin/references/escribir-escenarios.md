# Cómo escribir escenarios

## Forma

```gherkin
# language: es
Característica: Aprobar fases de un video
  Como dueño de varios canales
  quiero revisar y aprobar cada fase que lo necesita desde un solo lugar
  para que los agentes avancen sin esperar a que yo revise el repositorio.

  Regla: Sólo se aprueba lo que pasó sus checks

    @acordado
    Escenario: Apruebo el guion revisado
      Dado que el video "Por qué importan los primos" espera mi aprobación del guion
      Y que todos sus checks pasan
      Cuando apruebo la fase
      Entonces el agente puede pasar al storyboard

    @acordado
    Escenario: No puedo aprobar con checks fallando
      Dado que el video "Contar el infinito" tiene un check del guion fallando
      Cuando abro la fase
      Entonces veo el motivo del fallo
      Y no puedo aprobarla
```

## Buenas prácticas

- **Declarativo, no imperativo:** "apruebo la fase", no "hago clic en el botón Approve".
- **Un `Cuando` por escenario.** Si hay dos acciones, son dos escenarios.
- **`Entonces` observable:** algo que la persona ve o puede hacer, no un estado interno.
- **`Antecedentes:`** sólo para contexto que comparten todos los escenarios del archivo.
- **`Esquema del escenario:`** con `Ejemplos:` cuando la misma regla se prueba con varios
  valores; no para mezclar reglas distintas.
- Usar los términos del glosario tal cual; un sinónimo es un término nuevo.

## Señales de que falta algo

- La épica tiene pantallas pero ningún escenario empieza en una tarea del usuario.
- Ningún escenario cubre el caso con más de una entidad (varios canales, varios clientes).
- Un escenario necesita un detalle técnico para entenderse.
- Dos escenarios usan palabras distintas para lo mismo.

## Fuentes

Patrón de `docs/product/features/` y de la suite de aceptación del proyecto crm de Xoje-Tech;
guía de Cucumber sobre Gherkin y estilo declarativo (cucumber.io/docs/gherkin/reference,
cucumber.io/docs/bdd/better-gherkin).
