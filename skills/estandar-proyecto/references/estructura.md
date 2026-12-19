# Estructura

## Archivos raíz

- `AGENTS.md`: un mapa de punteros, corto. Qué es el proyecto en dos párrafos, tabla de
  skills a leer antes de trabajar (nombre, ruta, cuándo leerla), tabla de comandos, reglas
  duras numeradas con su porqué y el check que las hace cumplir, qué correr antes de dar algo
  por terminado, lo que no se deriva del código y un enlace a `docs/README.md`. No describe
  carpetas ni el código: eso el agente lo lee del repo
  ([documentación](documentacion.md)).
- `README.md`: para personas. Cómo levantarlo, requisitos y versiones, y enlaces a `docs/`.
  No repite `AGENTS.md`; lo enlaza.
- Archivos de versión de herramientas (`.nvmrc`, `packageManager`, `.python-version`,
  lo que use el stack) para que `setup` valide versiones en vez de suponerlas.
- `CHANGELOG.md`, `release-please-config.json` y `.release-please-manifest.json`: los
  genera y mantiene release-please ([versionado](entrega.md#versionado)).

## `docs/`

| Ruta | Contenido |
| --- | --- |
| `docs/README.md` | Índice de `docs/`: cada documento con su tipo y para qué sirve ([documentación](documentacion.md)). |
| `docs/adr/NNNN-titulo.md` | Una decisión por archivo: contexto, decisión, consecuencias. Numeradas, no se reescriben; una decisión nueva reemplaza a la vieja y la enlaza. El log de decisiones vive en `docs/adr/log.md`. |
| `docs/domain/` | Reglas de negocio del modelo, si hay dominio. |
| `docs/product/` | Visión, `glosario.md` y una capacidad por `features/<capacidad>.feature` en Gherkin, si hay producto. Cómo escribirlas y acordarlas: skill `especificar-con-gherkin`. |
| `docs/config.md` | Variables de entorno, puertos, usuarios de demo. Nunca valores secretos. |
| `docs/operacion/` | Runbooks del proyecto que corre en algún lado, uno por tarea y con comandos para copiar y pegar: `acceso.md` (cómo entrar a cada máquina: red, host, usuario, dónde está la clave), `deploy.md` (manual y automático), `rollback.md`, `secretos.md` (nombres, ubicación y rotación, nunca valores), `servicios.md` (qué corre, puertos, units y volúmenes) y `diagnostico.md` (síntoma → qué mirar). Un cambio que altera la operación actualiza su runbook en el mismo PR. |
| `docs/skills.md`, `docs/mcp.md` | Política de fuentes de skills y servidores MCP con sus permisos. |
| `docs/releases.md` | Configuración de release-please y qué publica cada release ([versionado](entrega.md#versionado)). |

## Backlog

El backlog son los **issues de GitHub**, no un archivo: cada pedido o bug es un issue con
criterios de aceptación, creado desde los formularios de `.github/ISSUE_TEMPLATE/`. El orden lo
da un milestone o un GitHub Project; tipo y área, las labels. El trabajo del carril completo
arranca desde un issue ([tarea desde issue](tarea-desde-issue.md)); el del carril rápido, desde
un PR. Un follow-up sin fallo real detrás no es un issue: se anota en el PR. En un repo público los issues son
públicos: nada de datos de clientes ni información sensible en ellos.

## Fronteras

- Separar dominio de infraestructura: el núcleo define puertos (interfaces) y no importa SDKs
  externos; un adaptador por tecnología los implementa; la UI consume puertos.
- La frontera se **comprueba**, no se pide: un test de arquitectura o una regla del linter que
  falla si el núcleo importa el SDK.
- Detalle, reglas por capa y ejemplo del test: skill `arquitectura-puertos-adaptadores`.
- En monorepos, un paquete por responsabilidad y un workspace declarado. No crear capas vacías
  "por si acaso".

## Trabajo en curso

`odd/tasks/<feature>.md` para features grandes: el issue que la origina, specs con las
palabras exactas del usuario, tareas con su commit y un log. Se borra o archiva al cerrar la feature.
