---
name: componente-ui-storybook
description: Construye o cambia un componente de UI compartido del proyecto con su story de Storybook, un estado por story y revisión de accesibilidad, sea cual sea el renderer (React, Vue, Svelte, web components o HTML generado en el servidor con Storybook `server`). Úsala cuando una pantalla necesita marcado o estilo que ningún componente existente da, o al modificar un componente compartido. Requiere Storybook.
---

# Componente de UI con Storybook

## Antes de empezar

Leer `.storybook/main.*` y anotar el `framework`. Cargar la referencia del renderer:

| `framework` | Referencia |
| --- | --- |
| `@storybook/react-*`, `@storybook/nextjs*` | [references/react.md](references/react.md) |
| `@storybook/server-*` (HTML del backend: Jinja, Django, Rails, PHP...) | [references/server.md](references/server.md) |
| Otro (Vue, Svelte, Angular, web components, HTML) | Seguir las reglas de abajo y las convenciones del componente más parecido |

## Reglas

- Las pantallas se construyen sólo con los componentes compartidos del proyecto. Componente
  nuevo ⇒ su archivo de componente más su story, en la ubicación y con el nombre que ya usa
  el proyecto.
- Sin estilos sueltos en las pantallas: un aspecto nuevo es una variante del componente.
- Reutilizar los helpers y las convenciones de estilo existentes. No sumar un framework CSS ni
  un kit de UI sin pasar por `incorporar-tecnologia`.
- Las pantallas consumen puertos o datos ya preparados, nunca un SDK de infraestructura.
- La story renderiza el mismo componente que usa la app, no una copia.

## Decisiones

| Situación | Acción |
| --- | --- |
| Un componente existente lo cubre | Usarlo; extenderlo con una variante sólo si hace falta |
| El componente tiene comportamiento (eventos, estado) | Agregar o ampliar su test |
| Muestra datos asíncronos | Stories de carga, vacío, error y éxito |
| Es un control de formulario | Etiqueta, texto de error y orden de foco en una story |

## Pasos

1. Leer el componente y la story más parecidos.
2. Escribir el componente y su story, una story por estado relevante.
3. Revisar accesibilidad: semántica, teclado, foco, contraste y anchos chicos (la skill
   `web-design-guidelines` si el proyecto la tiene). Corregir cada hallazgo.
4. Usar el componente en la pantalla y quitar todo estilo inline.
5. Correr lint, tipos, tests, el build de la app y el build de Storybook.

## Reporte

Renderer, rutas del componente y la story, estados cubiertos, hallazgos de accesibilidad
corregidos y el resultado de cada comando.
