# AGENTS.md

Repo canónico de las skills globales de Xoje-Tech. Lo instalado no es fuente.

- Editá `skills/<nombre>/`, nunca `~/.agents/skills/` ni `<proyecto>/.agents/skills/`.
- Skill nueva: `skills/<nombre>/SKILL.md` con frontmatter `name` (igual al directorio) y
  `description` escrito como "qué hace y cuándo usarla". Detalle en `references/`.
- Antes de commitear: `python3 scripts/check_links.py` con 0 enlaces rotos y
  `python3 scripts/check_public.py --history` con 0 hallazgos. El repo es público: un hallazgo
  (secreto, email personal, ruta absoluta) se saca antes del push, no después.
- Commits con el email noreply de GitHub, nunca el personal.
- Commits convencionales con la skill como scope, en rama; push, PR y merge los decide el humano.
- Sin rutas absolutas, credenciales ni datos personales.
