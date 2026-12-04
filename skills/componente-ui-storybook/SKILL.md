---
name: componente-ui-storybook
description: Construye o cambia un componente de UI React en la carpeta de componentes del proyecto con su story de Storybook, un estado por story y revisión de accesibilidad. Úsala cuando una pantalla necesita marcado o estilo que ningún componente existente da, o al modificar un componente compartido. Requiere React y Storybook.
---

# Componente de UI con Storybook

## Reglas

- Las pantallas se construyen sólo con los componentes compartidos del proyecto (por ejemplo
  `src/ui/`). Componente nuevo ⇒ `<nombre>.tsx` más `<nombre>.stories.tsx` al lado.
- Sin estilos sueltos en las pantallas: un aspecto nuevo es una variante del componente.
- Reutilizar los helpers y las convenciones de estilo existentes. No sumar un framework CSS ni
  un kit de UI sin pasar por `incorporar-tecnologia`.
- Las pantallas consumen puertos o hooks de datos, nunca un SDK de infraestructura.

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

Rutas del componente y la story, estados cubiertos, hallazgos de accesibilidad corregidos y el
resultado de cada comando.
