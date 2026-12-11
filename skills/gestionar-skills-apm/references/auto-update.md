# Actualización automática de las skills de la organización

Plantillas en [`assets/`](../assets/). Un repo nuevo que usa APM las copia tal cual; un repo
existente las adopta en un PR propio.

| Plantilla | Destino en el repo | Qué hace |
| --- | --- | --- |
| [`check.sh`](../assets/check.sh) | `scripts/skills/check.sh` | `skills:check`: `apm audit --ci` en copia limpia |
| [`install.sh`](../assets/install.sh) | `scripts/skills/install.sh` | `skills:install`: instala desde el lock congelado sólo si falta `.agents/skills/`; si existe, audita |
| [`session.sh`](../assets/session.sh) | `scripts/skills/session.sh` | Al iniciar sesión: `install.sh` con timeout y aviso si el pin de `Xoje-Tech/skills` va atrasado. Nunca falla |
| [`bump.sh`](../assets/bump.sh) | `scripts/skills/bump.sh` | Sube los pins de `Xoje-Tech/skills` a la punta de `main` en un temporal, audita y copia de vuelta |
| [`skills-bump.yml`](../assets/skills-bump.yml) | `.github/workflows/skills-bump.yml` | Diario y manual: corre `bump.sh` y `check.sh` y abre un PR con el bump |

Además el repo versiona `.apm-version` (por ejemplo `0.35.0`): el workflow instala esa versión
con `pip install apm-cli==<versión>`.

## Al iniciar sesión

El hook de setup del worktree (por ejemplo `scripts/setup-worktree.sh`, que Orca corre desde
`orca.yaml`) llama `sh scripts/skills/session.sh` **sin** sumar su resultado a los faltantes:
el script sale siempre con 0 y avisa con líneas `skills-session: warning:`. Límites por
variable de entorno: `SKILLS_SESSION_TIMEOUT` (instalar o auditar, 300 s por defecto: la
auditoría tarda unos dos minutos) y `SKILLS_REMOTE_TIMEOUT` (consulta del pin, 15 s). Sin red
avisa y sigue. Un timeout durante la instalación puede dejar `.agents/skills/` a medias: la
próxima sesión lo audita y avisa.

## El PR de bump

`bump.sh` sólo escribe en el checkout si `apm install --no-trust-bin` y `apm audit --ci`
pasaron en el temporal, y para si cambiaría una skill desplegada que no viene de
`Xoje-Tech/skills`. Copia de vuelta `apm.yml`, `apm.lock.yaml` y las carpetas de las skills
fijadas. El PR lo revisa y lo mergea el owner, como cualquier subida de pin.

Decisiones del owner por repo, sin las que el workflow no queda completo:

- Activar *Allow GitHub Actions to create and approve pull requests* en Settings > Actions.
- **CI del PR.** Un PR abierto con `GITHUB_TOKEN` no dispara otros workflows. Opciones: un
  token fine-grained limitado **a ese único repo** (Contents y Pull requests en lectura y
  escritura) guardado como secreto `SKILLS_BUMP_TOKEN` y usado en lugar de `github.token`, o
  cerrar y reabrir el PR a mano para que corra la CI. Nunca un token con acceso a varios repos.

Descartado: que este repo empuje PRs a cada consumidor (token de escritura entre repos) y
Dependabot o Renovate mientras no manejen `apm.lock.yaml` de forma fiable.

## Plan de subida de APM desde 0.35

Las plantillas se probaron con 0.35.0. Subir la versión es un cambio por repo, en un PR propio,
nunca junto con un bump de skills:

1. Leer el CHANGELOG de `microsoft/apm` desde la versión fijada; atención a *Breaking changes
   and upgrade notes*. Entre 0.36 y 0.40 relevante para nosotros: 0.39 exige que un `ref`
   nombre exactamente una rama o tag y que el commit fijado sea alcanzable (nuestros pins son
   SHA de `main`: cumplen); 0.40 cambia `apm list` (no lo usamos); varios `apm audit --ci` más
   estrictos con hooks y MCP (no desplegamos ninguno).
2. En un temporal vacío con la versión nueva (`pip install apm-cli==<nueva>` en un venv
   temporal): `apm install --frozen --no-trust-bin` y `apm audit --ci` con el lock actual. Si
   el lock no se reproduce, `apm install --no-trust-bin` y revisar el diff de `apm.lock.yaml`
   (`apm_version` cambia; nada más debería).
3. `diff -r .agents/skills "$tmp"/.agents/skills` vacío.
4. Actualizar `.apm-version`, el lock si cambió y la tabla de reglas de
   [gestionar-skills-apm](../SKILL.md) si alguna regla de 0.35 dejó de valer; correr
   `skills:check`, `session.sh` y el workflow con `workflow_dispatch`.
5. Un repo a la vez; life-os primero.
