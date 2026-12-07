# Escaneo de seguridad de skills

`apm audit` sólo detecta drift y Unicode oculto. Para el contenido hacen falta dos escaneos más.

## Secretos

El escáner de secretos del pre-commit revisa todo lo commiteado, `.agents/skills/` incluido.
Las guías de terceros traen contraseñas de prueba y tokens de mentira que dispara.

- Las excepciones van en una lista revisada (por ejemplo
  `scripts/check-secrets.allowlist.json`) con entradas `{ file, rule, sha256, reason }`.
  `sha256` es el hash de la línea exacta: mover la línea la mantiene permitida, editarla la
  vuelve a marcar.
- Sólo para ejemplos en skills **de terceros**, tras leer la línea. Nunca para código del repo
  ni skills propias: eso se saca del commit y se rota.
- La lista falla cerrada: una entrada sin `reason`, regla desconocida o JSON roto hace fallar
  el commit. Los hallazgos omitidos se cuentan, nunca se imprimen.

## SkillSpector

[NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector) (Apache-2.0) busca prompt
injection, exfiltración, escalada de privilegios y cadena de suministro en skills.

- Versión fijada en el repo (por ejemplo `.skillspector-version`), desde PyPI. Requiere
  Python 3.13: en 3.14 no hay wheels de YARA.
- **Siempre `--no-llm`**: el modo LLM envía el contenido de las skills a un proveedor externo.
- **Baseline por skill** (`.skillspector/baselines/<skill>.yaml`): SkillSpector no acepta
  `--baseline` en un escaneo recursivo. Falla sólo ante hallazgos nuevos.
- La primera pasada sobre skills de documentación da cientos de falsos positivos (`npx` sin
  versión, consejos de no hornear credenciales, `<!-- prettier-ignore -->` leído como
  instrucción oculta, `curl | sh` de instaladores oficiales). Leer cada uno antes de aceptarlo.
- Regenerar un baseline sólo tras revisar cada hallazgo nuevo, con el motivo de la revisión;
  se commitea con la skill que lo cambia y se revisa como cambio de seguridad.
- En CI: job propio cuando una PR toca skills, manifiesto, lock o la configuración del escaneo,
  y en cada push a la rama principal.
