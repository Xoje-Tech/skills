---
name: incorporar-tecnologia
description: Incorpora una tecnología nueva a un proyecto (dependencia, CLI, servicio, GitHub Action, imagen Docker o servidor MCP) consiguiendo primero su skill, MCP o documentación oficial, fijada a commit y con aprobación del usuario. Úsala de forma proactiva en la misma tarea que introduce la tecnología, antes de escribir código con ella, o cuando un código existente empieza a usar algo que ninguna skill ni ruta documentada cubre.
---

# Incorporar una tecnología

## Reglas

- **Oficial primero:** skill del proveedor, después MCP del proveedor, después documentación
  oficial o `llms.txt`. Comunidad sólo si no hay nada oficial que sirva.
- Toda fuente de terceros se fija a un **SHA de commit**, nunca a una rama.
- **Proponer antes de instalar.** Nada de skills, MCP ni binarios sin aprobación; las de
  comunidad se aprueban una por una.
- Las skills entran sólo por el gestor del proyecto (por ejemplo `apm`). Nunca se copia un
  `SKILL.md` a mano en la carpeta desplegada ni se edita lo desplegado.
- Si el gestor puede borrar lo vendorizado al instalar (`apm install` sobre el checkout lo
  hace), instalar en un directorio temporal vacío y copiar de vuelta sólo lo revisado.
- No desplegar ejecutables de un paquete por defecto: con `apm`, `apm install --no-trust-bin`
  (en una terminal interactiva, sin ese flag, despliega su `bin/` con sólo un aviso). Confiar
  en ellos es una aprobación explícita, paquete por paquete.
- MCP con privilegio mínimo: versión fijada, lista de herramientas permitidas, sólo lectura
  cuando exista, sin herramientas de escritura o despliegue por defecto, sin secretos en el repo.

## Decisiones

| Situación | Acción |
| --- | --- |
| Ya cubierta en el inventario o en `AGENTS.md` | Cargar esa skill o ruta y seguir |
| Hay skill oficial para la versión fijada | Proponerla con fuente, SHA, licencia y alcance |
| Sin skill, hay MCP oficial | Proponer el MCP con su lista de herramientas |
| Sólo hay documentación oficial | Registrar la ruta de documentación; no instalar nada |
| Sólo hay skill de comunidad | Fijar a SHA, revisar el árbol, pedir aprobación |
| El árbol trae ejecutables, symlinks o Unicode oculto | Avisar y preferir la ruta de documentación |

## Pasos

1. Revisar el inventario de skills y la tabla de `AGENTS.md` del proyecto, y las
   [fuentes recomendadas](references/fuentes-recomendadas.md) ya revisadas en la organización.
2. Buscar fuentes en orden oficial primero. Comprobar licencia y que coincida con la versión
   del lockfile.
3. Resolver el SHA, listar el árbol fijado e inspeccionar cada archivo.
4. Proponer los candidatos y esperar aprobación.
5. Instalar con el gestor (en un directorio vacío si aplica), auditar (`apm audit --ci` o
   equivalente), revisar el diff y correr el chequeo de drift del proyecto.
6. Actualizar la tabla de skills de `AGENTS.md` y el inventario. Si cambia la arquitectura,
   abrir un ADR.

## Reporte

Tecnología, qué se eligió (skill, MCP, documentación o nada) con fuente, SHA y licencia,
estado de la aprobación, archivos cambiados y resultado del chequeo de drift.
