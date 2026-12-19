# Verificación como usuario

Un test en verde dice que el código hace lo que el test espera; no dice que el producto se
pueda usar. Cada proyecto documenta cómo un agente o una persona lo levanta y lo recorre como
lo haría quien lo usa, para que la evidencia de un PR muestre el producto funcionando y no sólo
la suite.

Nada de esto depende de un harness: es un documento del proyecto, en Markdown, con comandos
para copiar y pegar. No se guarda como configuración de un agente concreto.

## Dónde vive

- `docs/verificacion.md`, de tipo `how-to` ([documentación](documentacion.md)), listado en
  `docs/README.md`. Si el proyecto ya gestiona skills propias
  ([skills y MCP](skills-mcp.md)), puede vivir como skill del proyecto en su carpeta fuente
  y `docs/verificacion.md` apunta a ella; nunca en los dos sitios con contenido distinto.
- `AGENTS.md` lo nombra en su mapa de punteros ([estructura](estructura.md)).

## Qué documenta

Cuatro secciones, en este orden. Cada paso es un comando o una acción concreta, sin "configurá
el entorno" a secas.

1. **Levantarlo desde un clon limpio.** Requisitos (versiones de lenguaje y herramientas), el
   comando de instalación con lockfile y el comando que lo arranca. Si necesita secretos, de
   dónde salen los de desarrollo y cuál es el valor de ejemplo; nunca el valor real.
2. **Cargar datos de prueba.** El comando que siembra un estado conocido y cómo volver a él.
   Los datos son ficticios y se reconstruyen siempre igual; nunca una copia de producción.
3. **Qué camino recorrer.** Los caminos principales del producto, cada uno con su punto de
   entrada (URL, comando, pantalla) y lo que se espera ver. Si hay escenarios Gherkin, cada
   camino nombra el escenario que recorre.
4. **Qué evidencia mostrar.** Qué se adjunta al PR por cada camino: captura en los anchos que
   fije el proyecto, salida del comando, registro o fila creada. La evidencia muestra el
   resultado, no sólo que el comando terminó.

Si algo no aplica (un CLI sin pantallas, una biblioteca sin datos), la sección lo dice con su
motivo en vez de desaparecer.

## Plantilla

````markdown
---
tipo: how-to
estado: vigente
---

# Verificar como usuario

## Levantarlo desde un clon limpio

Requisitos: <lenguaje y versión>, <herramientas>.

```sh
<instalar con lockfile>
cp .env.example .env   # valores de desarrollo, sin secretos reales
<arrancar>
```

## Cargar datos de prueba

```sh
<sembrar datos ficticios>   # vuelve siempre al mismo estado
```

## Caminos

| Camino | Entrada | Se espera | Escenario |
| --- | --- | --- | --- |
| <nombre> | <URL o comando> | <resultado visible> | <archivo.feature: escenario> |

## Evidencia para el PR

- <camino>: <captura, salida o registro que lo demuestra>.
````

## Cuándo se usa y se mantiene

- Quien cierra un cambio que toca el producto recorre los caminos afectados y adjunta su
  evidencia al PR; quien verifica antes del merge hace lo mismo desde el worktree.
- Un paso que falla desde un clon limpio es un defecto del documento o del proyecto: se
  corrige en el mismo PR que lo descubre.
- Un camino nuevo del producto entra en la tabla en el mismo PR que lo crea.
