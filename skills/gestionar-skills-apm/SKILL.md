---
name: gestionar-skills-apm
description: Gestiona las skills de agente de un proyecto con APM (Agent Package Manager) sin perder lo versionado. Cubre manifiesto y lockfile, skills propias con fuente separada de lo desplegado, agregar, actualizar o quitar una skill de terceros fijada a commit, auditoría de drift en copia limpia, escaneo de seguridad con baseline y actualización automática del pin con plantillas. Úsala al tocar `apm.yml`, `apm.lock.yaml`, la carpeta fuente de skills propias o `.agents/skills/`, al preparar los comandos de skills de un repo nuevo o al subir la versión de APM.
---

# Gestionar skills con APM

Lo desplegado en `.agents/skills/` se **versiona** para que un clon funcione sin APM. Por eso
el riesgo principal no es instalar de menos sino **borrar o alterar en silencio** lo que ya
está commiteado. Todo el procedimiento existe para evitar eso.

## Reglas (APM 0.35.x)

| Regla | Por qué |
| --- | --- |
| Instalar siempre en un directorio **vacío** (`mktemp -d`) y copiar de vuelta sólo lo revisado | `apm install` (con o sin `--frozen`) sobre un checkout con skills versionadas puede borrarlas y salir con código 0 |
| Nunca `apm install` sobre el checkout, nunca `--force` | Mismo motivo; `--force` además continúa ante hallazgos críticos |
| `apm install --no-trust-bin` | Sin el flag, en una terminal interactiva despliega el `bin/` del paquete con sólo un aviso |
| Toda fuente de terceros fijada a **SHA**, nunca a rama o tag | El pin es el contrato; subirlo es un diff revisable de `apm.lock.yaml` |
| Lo desplegado no se edita | `apm audit` lo marca como drift. Las propias se editan en la carpeta fuente (`.apm/skills/`) |
| Versión de APM fijada en el repo (por ejemplo `.apm-version`) | El comportamiento de install y audit cambia entre versiones |

Qué se versiona: manifiesto, lockfile, versión de APM, fuente propia (`.apm/skills/`), lo
desplegado (`.agents/skills/`) y los baselines de escaneo. No se versionan `apm_modules/`
(caché) ni binarios locales de herramientas.

## Comandos que el proyecto tiene que ofrecer

| Comando | Qué garantiza |
| --- | --- |
| `skills:check` | `apm audit --ci` en una **copia limpia** (ver abajo). Falla ante drift, Unicode oculto o manifiesto y lock desalineados. No escribe en el checkout |
| `skills:install` | Reconstruye un `.agents/skills/` **ausente** desde el lock, en un temporal. Si existe, sólo audita: nunca corrige drift en silencio |
| `skills:scan` | Escaneo estático de seguridad, una skill por vez, contra baseline ([escaneo](references/escaneo.md)) |

Un repo nuevo **copia las plantillas** de [`assets/`](assets/) (los dos primeros comandos, el
chequeo al iniciar sesión y el workflow `skills-bump.yml` que propone subir el pin de
`Xoje-Tech/skills`); destinos, decisiones del owner y plan de subida de APM en
[actualización automática](references/auto-update.md).

### Auditoría en copia limpia

Una caché `apm_modules/` parcial en el checkout hace que `apm audit` reproduzca desde ella,
falle chequeos que no corresponden y **saltee el de drift** sin fallar. Auditar siempre así:

```bash
tmp=$(mktemp -d)
cp apm.yml apm.lock.yaml "$tmp"/ && cp -R .agents .apm "$tmp"/
(cd "$tmp" && git init -q && git remote add origin "$(git -C "$OLDPWD" remote get-url origin)" && apm audit --ci)
```

Necesita red y tarda del orden de **dos minutos**: si el comando la ejecuta con un timeout,
dale margen (un corte a los 120 s produce fallos por tiempo, no por contenido).

## Procedimientos

**Agregar, actualizar o quitar una skill de terceros**

1. Fuente oficial primero; comunidad sólo revisada y con aprobación explícita, una por una.
   Comprobar que no duplica otra instalada y que coincide con la versión que usa el proyecto.
2. Resolver el SHA (`gh api repos/<owner>/<repo>/commits/HEAD --jq .sha`) y editar `apm.yml`.
3. Copiar `apm.yml`, `apm.lock.yaml` y `.apm/` a un temporal vacío; ahí
   `apm install --no-trust-bin` y `apm audit --ci`.
4. `diff -r .agents/skills "$tmp"/.agents/skills`: las skills que no tocaste tienen que quedar
   **byte por byte** iguales. Si cambia otra, parar: el manifiesto no es el que creías.
5. Inspeccionar **todos** los archivos nuevos, no sólo el `SKILL.md`: ejecutables, scripts,
   `package.json`, workflows, symlinks. Lo que no sea Markdown se documenta como "no se ejecuta".
6. Escanear la skill en el temporal antes de copiarla ([escaneo](references/escaneo.md)).
7. Copiar al repo el lock y la carpeta de la skill; correr `skills:check` y `skills:scan`;
   actualizar el catálogo de skills y la tabla de `AGENTS.md`.

**Editar o agregar una skill propia**

1. Editar `.apm/skills/<nombre>/SKILL.md`; el `name` del frontmatter es el de la carpeta.
2. Generar en un temporal vacío con sólo `apm.yml` y `.apm/`, e instalar ahí.
3. Comparar con el checkout: sólo pueden cambiar la skill tocada y sus filas del lock.
4. Copiar al repo el lock y la skill desplegada; commitear juntos fuente, lock y desplegado.

**Skills de la organización.** Las genéricas viven en su repo canónico y el proyecto las
fija a commit como cualquier tercero. Una skill propia del proyecto que repite una genérica se
reduce a un envoltorio: carga la genérica y suma sólo lo específico del repo.

## Al terminar

Agregar, mover o quitar una skill es un cambio de comportamiento del agente: un commit propio
con manifiesto, lock, fuente y diff de lo desplegado. Reportar el SHA de cada fuente tocada,
el resultado de `skills:check` y `skills:scan`, y los archivos no Markdown nuevos.
