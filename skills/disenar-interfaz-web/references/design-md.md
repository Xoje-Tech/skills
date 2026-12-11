# DESIGN.md

`DESIGN.md` es el sistema visual del proyecto en un archivo de texto que leen los agentes, como
`AGENTS.md` dice cómo construir. Sigue el formato de Google Stitch que usa la colección
[awesome-design-md](https://github.com/VoltAgent/awesome-design-md/tree/7bbe41f49bf73c902d5825b4374976c3be3f3f62)
(MIT): tokens en front matter YAML y reglas en prosa debajo.

## Front matter

```yaml
---
version: alpha
name: <proyecto>
description: "Una o dos frases: atmósfera, superficie base, acento y cómo se usa."
colors:
  primary: "#3b5bdb"        # nombre de rol, no de matiz
  on-primary: "#ffffff"
  canvas: "#0f1115"
  ink: "#f1f3f5"
  ink-muted: "#adb5bd"
  success: "#2f9e44"
  danger: "#e03131"
typography:
  body: { family: "Inter, system-ui, sans-serif", size: 16px, weight: 400, line-height: 1.5 }
  heading-1: { family: "Inter, system-ui, sans-serif", size: 32px, weight: 600 }
rounded: { sm: 4px, md: 8px }
spacing: { 1: 4px, 2: 8px, 3: 16px, 4: 24px }
components:
  button-primary: { background: primary, color: on-primary, radius: md }
---
```

Los valores son los del código: si el proyecto tiene `tokens.css` o un tema, se copian de ahí y
los dos cambian juntos en el mismo PR.

## Secciones

En este orden; una sección que no aplica se omite, no se rellena.

| Sección | Qué dice |
| --- | --- |
| `## Overview` | Atmósfera y principios: densidad, tono, qué se evita |
| `## Colors` | Cada color con nombre, valor y rol (marca, superficie, texto, semánticos). Si hay fases o estados, un color e ícono por cada uno |
| `## Typography` | Familias con su alternativa, jerarquía (tamaño, peso, interlineado) y principios |
| `## Layout` | Escala de espaciado, grilla y contenedores, uso del espacio en blanco |
| `## Elevation & Depth` | Sombras, bordes y capas |
| `## Shapes` | Escala de radios; forma de imágenes e íconos |
| `## Components` | Botones, tarjetas, formularios, navegación, estados vacíos: aspecto y cuándo usar cada variante |
| `## Do's and Don'ts` | Reglas cortas con ejemplo |
| `## Responsive Behavior` | Qué cambia en 375, 768 y 1280 px |
| `## Iteration Guide` | Cómo proponer un token o componente nuevo |
| `## Known Gaps` | Lo que el sistema todavía no cubre |

## Partir de un ejemplo

La colección tiene `DESIGN.md` de productos conocidos (por ejemplo `design-md/linear.app` para
herramientas densas). Sirven para tomar la **estructura** y el nivel de detalle; los valores son
los del proyecto. Leerlos en el SHA fijado de arriba.
