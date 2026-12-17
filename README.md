# Skills

Skills globales de Xoje-Tech. Este repositorio es la **fuente única**: las carpetas
`~/.agents/skills/` y `<proyecto>/.agents/skills/` son instalaciones, no fuentes.

## Regla principal

1. Editar `skills/<nombre>/`, salvo las [skills de terceros](#skills-de-terceros), que no se
   editan.
2. Ejecutar `python3 scripts/check_links.py` (0 enlaces rotos),
   `python3 scripts/check_vendored.py` (0 diferencias),
   `python3 scripts/check_public.py --history` (0 hallazgos) y
   `python3 -m unittest discover -s tests` (tests de esos controles).
3. Commit convencional (`feat(<skill>): ...`) en una rama y PR.
4. Después del merge, propagar con `npx skills update -g`. Si `update` no refleja el
   cambio en un repo privado, `npx skills add Xoje-Tech/skills -g -s '*' -y` reescribe la
   instalación.

## Instalación

Dos usos, cada uno con su herramienta:

| Dónde | Cómo | Por qué |
| --- | --- | --- |
| **Proyecto** (repo de equipo) | `apm`, fijada a un commit en `apm.yml` + `apm.lock.yaml` | Reproducible: todo clon y CI usan exactamente la misma versión, y subirla es un diff revisable |
| **Tu máquina** (global) | `npx skills ... -g` | Cómodo para uso personal; sigue `main` y no queda registrado en ningún repo |

Un proyecto **nunca** depende de la instalación global: si una skill aplica al proyecto, se
declara en su `apm.yml`:

```yaml
dependencies:
  apm:
    - Xoje-Tech/skills/skills/estandar-proyecto#<sha>
```

Global, en tu máquina:

```bash
npx skills add Xoje-Tech/skills --list            # ver qué expone
npx skills add Xoje-Tech/skills -g -s '*' -y      # todas, global, con symlinks
```

Si una skill está instalada global y en el proyecto con el mismo nombre, gana la del
proyecto; borrar la copia global evita avisos de colisión.

## Qué entra

Sólo skills **autocontenidas**: todos sus enlaces relativos resuelven dentro de este repo
(`scripts/check_links.py` lo comprueba en las propias; las de terceros se verifican por hash). Si una skill necesita datos de un proyecto concreto,
vive en ese proyecto.

## Contenido

| Skill | Qué resuelve |
| --- | --- |
| `trabajo-lean` | Marco Lean que une las prácticas: los cinco principios y los siete desperdicios, con la práctica y el control que cumple cada uno, la regla para agregar o quitar una práctica y la auditoría Lean de un proyecto |
| `aligerar-tests` | Aligera una suite lenta sin perder protección: perfil de tiempos, abaratar el setup con plantillas copiadas por test, tamaños small/medium/large, sólo lo afectado con pytest-testmon y borrar sólo con matriz de kills de mutación; evidencia antes y después en cada PR |
| `estandar-proyecto` | Qué tiene que tener todo repo (estructura, AGENTS.md, ADR, runbooks en `docs/operacion/`, verify igual a CI, hooks, secretos, skills y MCP fijados, trunk-based sobre `main`, entrega Lean) y cómo auditar uno existente |
| `tarea-en-worktree` | Flujo por defecto en Orca con dos carriles: el rápido (chico y sin alto riesgo) va inline con PR directo a `main`, sin issue ni worker; el completo, issue listo, worktree con pi como worker (`lanzar-worker` rechaza lo no listo, fuera de bloque o con la cola llena; lee los bloques del script de `ritmo-de-trabajo`, que se instala al lado), PR cuidado hasta quedar listo para merge; merge según el nivel de riesgo. Trae la extensión de pi `orca-worker-rules`, que el dueño instala en `~/.pi/agent/extensions/` y bloquea lo que rompe el entorno compartido |
| `ritmo-de-trabajo` | Ciclo diario con workers de IA: objetivo de valor semanal, bloques horarios (`scripts/ritmo`), Definition of Ready del carril completo en el tablero "Trabajo", carril de dudas, merge por nivel de riesgo, cola de revisión y reporte diario |
| `especificar-con-gherkin` | Cuando hay una duda real o una épica de varias rebanadas, definirla con glosario y escenarios Gherkin acordados, mostrarlos en Markdown en issues y PRs (`scripts/escenarios-md`) y pasarlos a una suite de aceptación ejecutable |
| `retrospectiva-epica` | Sólo a pedido: retrospectiva al cerrar una épica (valor contra escenarios, vocabulario, orquestación) sobre `retro`, con acciones antes de la épica siguiente |
| `incorporar-tecnologia` | Sumar una dependencia, servicio, action o MCP: oficial primero, fijado a SHA, con aprobación; incluye el catálogo de fuentes ya revisadas |
| `cambiar-reglas-firestore` | Cambiar `firestore.rules` con test que falla primero, casos obligatorios y auditoría adversarial |
| `gestionar-skills-apm` | Skills de un proyecto con APM: fijar a SHA, instalar en un directorio vacío, auditar en copia limpia, escanear con baseline y plantillas de actualización automática (chequeo al iniciar sesión y workflow `skills-bump.yml`) |
| `glitchtip-self-hosting` | Levantar, configurar y actualizar GlitchTip propio con Docker Compose y PostgreSQL (incluye el paso de 6.x a 7.x) |
| `arquitectura-puertos-adaptadores` | Dominio aislado de la infraestructura con puertos y adaptadores, y un test que hace cumplir la frontera |
| `disenar-interfaz-web` | Proceso de calidad de UI web: `DESIGN.md`, mapa de flujos con test de alcanzabilidad, impeccable, axe y capturas en 375-768-1280, Leyes de UX en el PR |
| `componente-ui-storybook` | Componente React compartido con story por estado y revisión de accesibilidad |
| `desarrollar-python` | Implementar Python respetando el stack y los contratos; validación y base de herramientas según alcance |
| `verificar-python` | Revisar Python y comprobar cambios con pruebas proporcionales, ejecución segura y evidencia explícita |

Además se distribuyen cuatro [skills de terceros](#skills-de-terceros) (`create-rule`,
`deterministify`, `git-commit` y `create-pull-request`).

Las dos skills Python se pueden usar por separado. Sus referencias se cargan según el
cambio; no requieren instalar un checker ni migrar las herramientas del proyecto.

## Skills de terceros

Este repo también distribuye skills de terceros, para instalarlas junto con las propias.
Se declaran en `apm.yml`, fijadas a SHA; `apm.lock.yaml` registra el hash de cada archivo.
Se copian **sin cambios** a `skills/<nombre>/` y `scripts/check_vendored.py` comprueba que
coinciden byte a byte con el lock. No se editan: una diferencia es un fallo. Están en inglés,
como en su origen.

| Skill | Origen | Cuándo aplica |
| --- | --- | --- |
| `create-rule` | `CodelyTV/agent-harness` | Tras una corrección o convención nueva: convertirla en una comprobación que falle |
| `deterministify` | `CodelyTV/agent-harness` | Sólo a pedido: pasar convenciones escritas del repo a reglas |
| `git-commit` | `CodelyTV/agent-harness` | Al commitear: Conventional Commits y atribución |
| `create-pull-request` | `CodelyTV/agent-harness` | Al abrir un PR: plantilla y evidencia; enlaza una referencia de `git-commit` |
| `docker-compose-patterns` | `docker/skills` (oficial) | Al crear o cambiar archivos Compose |
| `terraform-test` | `hashicorp/agent-skills` (oficial) | Al escribir o correr `.tftest.hcl`; en OpenTofu prevalece su documentación |
| `tailscale` | `tailscale/tailscale-skill` (oficial) | Al consultar o configurar Tailscale; trae tokens de ejemplo que un escáner de secretos marca |
| `retro` | `mattpocock/skills` (MIT) | Sólo a pedido: retrospectiva de una sesión o épica para mejorar el entorno del agente (checks antes que reglas escritas) |
| `writing-for-agents` | `mattpocock/skills` (MIT) | Al escribir skills o `AGENTS.md`; `retro` la usa en su primer paso |

Las de Codely: el repo de origen no tiene `LICENSE`; cada `SKILL.md` declara MIT y autoría de
Codely en su frontmatter, que se conserva intacto. Las oficiales de Docker (Apache-2.0),
HashiCorp (MPL-2.0) y Tailscale (BSD-3-Clause) conservan la licencia de su repo. Si una de estas skills contradice `AGENTS.md`, gana
`AGENTS.md`.

Excepciones en los controles, sólo para este material:

- `check_links.py` omite las skills listadas en `apm.lock.yaml`: contienen enlaces de ejemplo
  (`](link)`, capturas en `/var/folders/`) que no son enlaces reales.
- `check_public.py` admite en el contenido, no como identidad de commit, emails exactos
  no personales: el soporte de Codely, los co-autores de herramientas de `git-commit` y las
  identidades de ejemplo (`alice@example.com`, etc.) de la documentación de `tailscale`.

Reglas de APM 0.35.0:

- **Nunca `apm install` sobre el checkout** ni con `--force`: puede borrar lo desplegado y salir
  con código cero. Instalar en un directorio vacío y copiar de vuelta sólo lo revisado:

  ```bash
  tmp=$(mktemp -d) && cp apm.yml apm.lock.yaml "$tmp" && (cd "$tmp" && git init -q && apm install --frozen)
  python3 scripts/check_vendored.py   # las copias de skills/ coinciden con el lock
  ```

- Para agregar una skill o cambiar un pin: editar `apm.yml`, instalar en un directorio vacío
  sin `--frozen`, revisar el árbol nuevo, reemplazar `skills/<nombre>/` por
  `"$tmp/.agents/skills/<nombre>"`, copiar `"$tmp/apm.lock.yaml"` y correr
  `scripts/check_vendored.py`.
- `.agents/` y `apm_modules/` están en `.gitignore`: son despliegue y caché de APM.

## Licencia

Las skills propias se publican bajo [MIT](LICENSE). Las de terceros conservan la licencia y la
autoría que declaran en su origen.

## Convenciones

- El `description` del frontmatter define cuándo se dispara la skill: cambiarlo es un cambio
  de comportamiento.
- Español, con los términos técnicos en su idioma.
- Sin rutas absolutas de máquina, credenciales ni datos personales: el repo es público y
  `scripts/check_public.py` lo comprueba en los archivos y en los emails de los commits.
  Commits con el email noreply de GitHub.
- El detalle va en `references/` y se carga bajo demanda.
