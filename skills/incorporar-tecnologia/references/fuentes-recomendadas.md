# Fuentes recomendadas

Fuentes ya revisadas en proyectos de Xoje-Tech. Una fuente de uso general en la organización
se distribuye desde este repo (README, «Skills de terceros») y los proyectos la fijan como
`Xoje-Tech/skills/skills/<nombre>#<sha>`; las demás se instalan en cada proyecto con su gestor,
fijadas a SHA. El SHA es el último probado: antes de usarlo,
resolver el `HEAD` actual y revisar el diff.

Clase: **oficial** (del proveedor de la tecnología), **comunidad** (requiere aprobación
explícita, una por una).

| Tecnología | Fuente (`owner/repo/ruta`) | Clase | Último SHA probado | Advertencias |
| --- | --- | --- | --- | --- |
| Firebase (CLI, Firestore, reglas, Auth, Hosting) | `firebase/agent-skills/skills/<skill>` | Oficial | `99954a3` | `firestore-rules-creation` para escribir reglas, `firebase-security-rules-auditor` para atacarlas |
| React, revisión de UI | `vercel-labs/agent-skills/skills/{react-best-practices,web-design-guidelines}` | Oficial (Vercel) | `5a37a63` | El `name` de react es `vercel-react-best-practices` |
| React Router | `remix-run/react-router/.agents/skills/react-router` | Oficial | `28d4033` | |
| TypeScript | `microsoft/typescript-skills/plugins/typescript/skills/{typescript-strict,typescript-update}` | Oficial | `2309204` | |
| APM | `microsoft/apm/packages/apm-guide/.apm/skills/apm-usage` | Oficial | `17a2fc4` (v0.35.0) | Fijar al commit de la release que usa el proyecto |
| Docker | `docker/skills/skills/{docker-build-strategies,docker-compose-patterns}` | Oficial | `7235e27` | Trae helpers ejecutables: no se ejecutan. `docker-compose-patterns` se distribuye desde este repo |
| Terraform tests | `hashicorp/agent-skills/plugins/terraform/skills/terraform-test` | Oficial | `5e30fa5` | Distribuida desde este repo. Para OpenTofu prevalece su doc. `terraform-style-guide` exige `>= 1.14` |
| Tailscale | `tailscale/tailscale-skill/skills/tailscale` | Oficial | `4f05d35` | Distribuida desde este repo. Gitleaks marca 12 ejemplos `curl -u`: excepción acotada en el proyecto |
| GitHub Actions, Dependabot | `github/awesome-copilot/skills/{github-actions-hardening,github-actions-efficiency,github-actions-runtime-upgrade-conventions,dependabot}` | Comunidad (alojada por GitHub) | `93fc8b9` | `[dependabot skip]` descarta commits extra, no rebasea |
| Vite, Vitest, pnpm | `antfu/skills/skills/{vite,vitest,pnpm}` | Comunidad | `0ecc25a` | No cambian los comandos ni versiones fijadas del proyecto |
| Calidad de UI web (DESIGN.md, impeccable, Modern Web Guidance) | `VoltAgent/awesome-design-md`, `pbakaus/impeccable`, `GoogleChrome/modern-web-guidance` | Comunidad (Modern Web Guidance: oficial de Chrome) | `7bbe41f`, `31e4a13`, `583b65a` | Las usa la skill propia `disenar-interfaz-web`; versiones de paquete en su referencia `checks.md` |
| Playwright Test | `currents-dev/playwright-best-practices-skill/playwright-best-practices` | Comunidad | `0b75b58` | |
| Zod 4 | `anivar/zod-skill` (raíz) | Comunidad | `619b0fb` | Despliega la raíz entera (workflows, `bun.lock`, evals): nunca ejecutarlos |
| React Testing Library | `agents-inc/skills/src/skills/web-testing-react-testing-library` | Comunidad | `845a1f2` | |
| TanStack Query v5 | `rbaumier/skills/tanstack-query` | Comunidad | `c73c0d7` | Paquete híbrido con script placeholder ejecutable y templates: sólo lectura |

Sin skill, por documentación oficial: Tailwind CSS, Biome, Cucumber.js y Storybook.

Flujo de entrega y métricas (lead time, frecuencia de deploy, tasa de fallos, tiempo de
recuperación, eficiencia de flujo): la guía oficial de DORA,
[Value stream mapping for software delivery](https://dora.dev/guides/value-stream-management/),
sin skill. No hay skill oficial; las de comunidad que la cubren (`dora-metrics`,
`flow-metrics-review`, `thinking-reversibility`) se revisaron el 2026-12-13 y no se
adoptaron.
Python: las skills propias `desarrollar-python` y `verificar-python` de este repo.

Al probar una fuente nueva en un proyecto, agregar su fila aquí en un PR.
