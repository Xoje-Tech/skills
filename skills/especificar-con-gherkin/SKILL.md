---
name: especificar-con-gherkin
description: Especifica el comportamiento de un producto en Gherkin antes de crear issues o escribir código, con escenarios de operación, glosario y escenarios acordados con el humano que después se vuelven pruebas de aceptación ejecutables. Úsala al definir una épica, una capacidad o un issue de producto, cuando un término admite dos lecturas, o al convertir un escenario acordado en un test de aceptación.
---

# Especificar con Gherkin

Una capacidad está definida cuando una persona del negocio lee su `.feature` y reconoce lo que
va a poder hacer. Los criterios de aceptación de un issue dicen **qué construir**; los
escenarios dicen **para qué sirve**. Una épica sin escenarios de operación puede cumplir cada
checkbox y aun así no servir.

## Dónde vive

| Ruta | Qué es | ¿Se ejecuta? |
| --- | --- | --- |
| `docs/product/features/<capacidad>.feature` | El contrato de producto, una capacidad por archivo | No |
| `docs/product/glosario.md` | Términos del dominio y su significado único | No |
| Suite de aceptación del proyecto (por ejemplo `tests/acceptance/`) | Escenarios acordados ya implementados, con sus pasos | Sí, en CI |

Ver [herramientas por stack](references/herramientas.md) para la suite ejecutable.

## Pasos

1. **Glosario primero.** Listar los sustantivos que aparecen en el pedido. Por cada uno que
   admita dos lecturas (por ejemplo "pipeline": ¿el proceso del canal o el recorrido de un
   video?), **preguntar al humano** antes de seguir y anotar la respuesta en el glosario con
   la definición y un ejemplo. Terminado cuando ningún término de los escenarios falta en el
   glosario.
2. **Historia por capacidad.** Encabezar el `.feature` con `# language: <idioma del proyecto>`
   y `Característica:` más la historia: quién, qué quiere, para qué. La historia dice qué
   **crea o muestra** la app en esa capacidad o fase (un guion, un tablero, un archivo
   exportado), no sólo qué se revisa o se aprueba. Si la respuesta es "nada", la capacidad no
   aporta valor todavía: preguntar al humano antes de seguir.
3. **Escenarios de operación.** Una `Regla:` por compromiso del producto y, debajo, escenarios
   `Dado / Cuando / Entonces` en lenguaje de negocio: el uso real de punta a punta (abrir,
   revisar, decidir, recuperarse de un error), no la lista de pantallas. Incluir al menos un
   caso negativo por regla. Nada de selectores, rutas de archivo, tablas ni APIs: eso va en los
   pasos. Ver [cómo escribirlos](references/escribir-escenarios.md).
4. **Acordar.** Mostrar el `.feature` al humano. Lo que aprueba se marca `@acordado`; lo que no,
   se corrige o se borra. Terminado cuando todo escenario que va a entrar en issues está
   `@acordado`.
5. **De escenarios a issues.** Cada issue cita los escenarios que cubre (archivo y nombre); sus
   criterios de aceptación salen de esos escenarios. Un escenario sin issue que lo cubra es un
   hueco del desglose.
   Si la issue crea o cambia escenarios, su cuerpo lleva la sección que imprime
   `scripts/escenarios-md --changed` corrida en local (tabla, un `<details>` por regla y marcas
   🆕 ✏️ 🗑️ contra la rama base). Terminado cuando la sección está en el cuerpo y salió de la
   herramienta, no escrita a mano. Ver [escenarios en Markdown](references/escenarios-md.md).
6. **Ejecutable.** Al implementar un escenario acordado, se copia a la suite de aceptación con
   sus pasos, y en el `.feature` de producto queda un comentario que enlaza al archivo
   ejecutable en vez de repetirlo. El PR que lo implementa hace pasar ese escenario.
   Si el PR crea o cambia escenarios, su cuerpo lleva la misma sección, regenerada sobre el
   último commit de la rama; terminado cuando coincide con la salida actual de la herramienta.

## Reglas

- El escenario describe **qué ve o logra** quien usa el producto; el cómo cambia sin tocarlo.
  Si cambia un compromiso, el escenario se actualiza en el mismo PR.
- **Valor, no sólo control.** Toda fase o capacidad tiene al menos un escenario en el que la
  app crea o muestra algo. Todo escenario que aprueba, rechaza o pasa un check nombra el
  entregable y su formato ("apruebo el guion en markdown de 600 palabras", no "apruebo la
  fase"). Una épica cuyos escenarios son todos de revisar o aprobar no se acuerda así.
- Un escenario por comportamiento. Los ejemplos concretos (nombres, cantidades) ayudan; las
  variantes técnicas (límites de permisos, formatos) van a tests unitarios o de reglas.
- La herramienta de ejecución se incorpora con la skill
  [incorporar-tecnologia](../incorporar-tecnologia/SKILL.md), fijada a versión.
