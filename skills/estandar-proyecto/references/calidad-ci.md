# Calidad y CI

## Comandos

Todo proyecto expone, con estos nombres o los equivalentes de su ecosistema:

| Comando | Garantía |
| --- | --- |
| `setup` | Valida versiones de herramientas, instala dependencias y activa los hooks. Idempotente. |
| `dev` | Levanta todo lo necesario para trabajar en local, emuladores incluidos. |
| `lint` / `lint:fix` | Formato, lint e imports con una sola herramienta. |
| `typecheck` | Tipos estrictos en todos los paquetes. |
| `test` | Unitarios rápidos, sin servicios externos, con umbral de cobertura. |
| `verify` | La suma que exige CI. Si pasa en local, CI no tiene sorpresas. |

Los tests que necesitan servicios (emuladores, navegador, base de datos) tienen comando propio
y CI los corre en un job aparte.

Si hay producto, `test:acceptance` (o equivalente) corre los escenarios Gherkin acordados ya
implementados; CI lo ejecuta y una falla de escenario hace fallar el job. Detalle en la skill
`especificar-con-gherkin`.

## Hook de pre-commit

- Versionado en el repo (por ejemplo `.githooks/`) y activado por `setup` con
  `git config core.hooksPath`.
- Corre las puertas baratas en orden de frecuencia de fallo: lint, tipos, secretos.
- El escaneo de secretos lee sólo lo staged y cubre al menos claves privadas, cuentas de
  servicio, credenciales de nube y de GitHub, y asignaciones de token o contraseña largas.
  Las excepciones (claves públicas por diseño) son explícitas y comentadas.

## Cobertura

El umbral se fija **después de medir**, se documenta con el número medido y su alcance, y sólo
sube. Un alcance acotado a propósito se explica en la config del runner.

## CI

- Un workflow que corre `verify` y los jobs con servicios; nada que no se pueda correr en local.
- `push` sólo en la rama principal; `pull_request` para todas. Cancelar ejecuciones viejas
  de una PR, nunca las de la rama principal.
- Filtros por rutas sólo donde el job no puede verse afectado por otros cambios.
- Endurecido: `permissions` mínimos por job, acciones fijadas a SHA, sin interpolar entrada
  no confiable en `run:`, sin `pull_request_target` con código de forks.
- Artefactos sólo de fallos (trazas, reportes), con retención corta.
- `.github/workflows/release-please.yml` sobre la rama de producción, con los permisos
  del job declarados ([releases](releases.md)).
- Dependabot (o equivalente) para el ecosistema del proyecto y para las acciones, agrupado
  para no inundar de PRs.
