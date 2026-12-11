# Skills y MCP

## Skills

- **Oficial primero:** skill del proveedor, después MCP del proveedor, después documentación
  oficial. Comunidad sólo si no hay oficial, fijada a commit y aprobada una por una.
- **Por tarea, no por cantidad:** cada tecnología que el proyecto usa tiene skill o ruta
  documentada; no se cargan skills de tecnologías ausentes.
- **Fijadas a SHA** en un manifiesto versionado con su lockfile (por ejemplo `apm.yml` +
  `apm.lock.yaml`). Subir un pin es un cambio deliberado y revisable.
- **Fuente separada de lo desplegado:** las skills propias del proyecto se escriben en una
  carpeta fuente y se despliegan; lo desplegado no se edita a mano.
- **Chequeo de drift** como comando (`skills:check` o equivalente) que falla si lo desplegado
  no coincide con el manifiesto o trae Unicode oculto. Opcional: escaneo estático de las skills.
- Procedimiento detallado con APM: skill `gestionar-skills-apm`.
- Un repo nuevo copia las plantillas de `gestionar-skills-apm` (`assets/`): `skills:check`,
  `skills:install`, el chequeo al iniciar sesión desde el setup del worktree y el workflow
  `skills-bump.yml` que propone subir el pin de las skills de la organización.
- Las skills globales de la organización viven en su repo canónico; el proyecto las referencia,
  no las copia.
- Agregar, mover o quitar una skill es un cambio de comportamiento del agente: commit propio
  con manifiesto, lock y diff de lo desplegado.

## Tecnología nueva

Antes de escribir código con una tecnología nueva: conseguir su skill, MCP o documentación
oficial, registrarla en la tabla de `AGENTS.md` y, si cambia la arquitectura, abrir un ADR.

## MCP

- Configuración versionada por cliente de agente que use el equipo.
- Permisos mínimos: herramientas de lectura y validación por defecto; escritura o despliegue
  sólo con justificación en `docs/mcp.md`.
- Navegadores y servicios locales limitados a loopback. Nunca credenciales en la config.
