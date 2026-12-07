# Skills

Skills globales de Xoje-Tech. Este repositorio es la **fuente única**: las carpetas
`~/.agents/skills/` y `<proyecto>/.agents/skills/` son instalaciones, no fuentes.

## Regla principal

1. Editar `skills/<nombre>/`.
2. Ejecutar `python3 scripts/check_links.py` (0 enlaces rotos) y
   `python3 scripts/check_public.py --history` (0 hallazgos).
3. Commit convencional (`feat(<skill>): ...`) en una rama y PR.
4. Después del merge, propagar con `npx skills update -g`. Si `update` no refleja el
   cambio en un repo privado, `npx skills add Xoje-Tech/skills -g -s '*' -y` reescribe la
   instalación.

## Instalación

```bash
npx skills add Xoje-Tech/skills --list            # ver qué expone
npx skills add Xoje-Tech/skills -g -s '*' -y      # todas, global, con symlinks
npx skills add Xoje-Tech/skills -s estandar-proyecto -y   # una, en un proyecto
```

Un proyecto que gestiona sus skills con `apm` puede fijarla a un commit:
`Xoje-Tech/skills/skills/estandar-proyecto#<sha>`.

## Qué entra

Sólo skills **autocontenidas**: todos sus enlaces relativos resuelven dentro de este repo
(`scripts/check_links.py` lo comprueba). Si una skill necesita datos de un proyecto concreto,
vive en ese proyecto.

## Contenido

| Skill | Qué resuelve |
| --- | --- |
| `estandar-proyecto` | Qué tiene que tener todo repo (estructura, AGENTS.md, ADR, verify igual a CI, hooks, secretos, skills y MCP fijados, entrega) y cómo auditar uno existente |
| `incorporar-tecnologia` | Sumar una dependencia, servicio, action o MCP: oficial primero, fijado a SHA, con aprobación |
| `cambiar-reglas-firestore` | Cambiar `firestore.rules` con test que falla primero, casos obligatorios y auditoría adversarial |
| `componente-ui-storybook` | Componente React compartido con story por estado y revisión de accesibilidad |
| `desarrollar-python` | Implementar Python respetando el stack y los contratos; validación y base de herramientas según alcance |
| `verificar-python` | Revisar Python y comprobar cambios con pruebas proporcionales, ejecución segura y evidencia explícita |

Las dos skills Python se pueden usar por separado. Sus referencias se cargan según el
cambio; no requieren instalar un checker ni migrar las herramientas del proyecto.

## Convenciones

- El `description` del frontmatter define cuándo se dispara la skill: cambiarlo es un cambio
  de comportamiento.
- Español, con los términos técnicos en su idioma.
- Sin rutas absolutas de máquina, credenciales ni datos personales: el repo es público y
  `scripts/check_public.py` lo comprueba en los archivos y en los emails de los commits.
  Commits con el email noreply de GitHub.
- El detalle va en `references/` y se carga bajo demanda.
