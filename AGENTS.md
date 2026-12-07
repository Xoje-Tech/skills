# AGENTS.md

Repo canónico de las skills globales de Xoje-Tech. Lo instalado no es fuente.

- Editá `skills/<nombre>/`, nunca `~/.agents/skills/` ni `<proyecto>/.agents/skills/`.
- Skill nueva: `skills/<nombre>/SKILL.md` con frontmatter `name` (igual al directorio) y
  `description` escrito como "qué hace y cuándo usarla". Detalle en `references/`.
- Skills de terceros (las de `apm.lock.yaml`): se copian sin cambios desde APM y no se
  editan; procedimiento en el README.
- Antes de commitear: `python3 scripts/check_links.py` con 0 enlaces rotos,
  `python3 scripts/check_vendored.py` con 0 diferencias,
  `python3 scripts/check_public.py --history` con 0 hallazgos y
  `python3 -m unittest discover -s tests` en verde. El repo es público: un hallazgo
  (secreto, email personal, ruta absoluta) se saca antes del push, no después.
- Commits con el email noreply de GitHub, nunca el personal.
- Commits convencionales con la skill como scope, en rama; push, PR y merge los decide el humano.
- Sin rutas absolutas, credenciales ni datos personales.
