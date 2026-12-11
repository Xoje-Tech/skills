# Checks de UI

Corren en cada cambio de UI, en local y en CI con el mismo comando, contra la app levantada con
datos de prueba.

| Check | Qué ve | Cómo |
| --- | --- | --- |
| impeccable detect (archivos) | Patrones de UI genérica y problemas de calidad en el código (62 reglas deterministas, sin LLM) | `npx impeccable detect --json <dir-de-ui>`; código de salida 2 = hallazgos |
| impeccable detect (página) | Lo mismo sobre la página renderizada: contraste bajo, texto diminuto | `npx impeccable detect http://localhost:<puerto>/<ruta>` (usa Chrome o Edge instalado) |
| axe | Infracciones WCAG por página | `@axe-core/playwright`: `new AxeBuilder({ page }).analyze()` y `expect(violations).toEqual([])` |
| Capturas | Cómo se ve cada página del mapa en móvil, tableta y escritorio | Playwright con viewport 375, 768 y 1280 px de ancho; `page.screenshot({ fullPage: true })` |

- En CI, `impeccable detect --sarif` sube los hallazgos como code scanning y falla sólo por los
  nuevos del PR: `npx impeccable detect --sarif src/ > impeccable.sarif || test $? -eq 2` y
  luego el paso de subida del SARIF.
- Las capturas se guardan como artefacto de CI y las del cambio se adjuntan al PR (antes y
  después). Una regresión visual se ve en el PR, no después del merge.
- axe y las capturas recorren las rutas de `docs/flows.yaml` con sus `example`: una página
  nueva queda revisada en cuanto entra al mapa.
- Revisar también con teclado solo y con `prefers-reduced-motion`; eso no lo cubre un check.

## Versiones revisadas

Última revisión de estas fuentes (2026-12-11). Antes de incorporarlas, resolver la versión
actual con [incorporar-tecnologia](../../incorporar-tecnologia/SKILL.md) y fijarla exacta en el
lockfile del proyecto.

| Herramienta | Paquete y versión | Fuente (SHA) | Licencia |
| --- | --- | --- | --- |
| impeccable | `impeccable@4.13.8` | `pbakaus/impeccable@31e4a13` | Apache-2.0 |
| Playwright | `@playwright/test@1.66.0` | `microsoft/playwright@990fe8a` | Apache-2.0 |
| axe para Playwright | `@axe-core/playwright@4.14.1` | `dequelabs/axe-core-npm@ff3a772` | MPL-2.0 |
| Modern Web Guidance | `modern-web-guidance@1.0.4` (Node 22 o más) | `GoogleChrome/modern-web-guidance@583b65a` | Apache-2.0 |
| DESIGN.md (formato y ejemplos) | sin paquete | `VoltAgent/awesome-design-md@7bbe41f` | MIT |

impeccable también trae comandos para agentes (`critique`, `audit`, `polish`) y un hook de
diseño: son opcionales y se aprueban aparte. Su orden de prioridades (P0 a P3) es consejo, no
especificación.
