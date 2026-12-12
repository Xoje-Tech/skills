# Releases con release-please

Ejemplo mínimo de [versionado](entrega.md#versionado). Fuente oficial:
[googleapis/release-please-action](https://github.com/googleapis/release-please-action),
`v5.0.2` = `668c1de704f17c706ec89857d41bc761a4835d9a`. Al actualizarla, resolver el SHA del
tag nuevo (`gh api repos/googleapis/release-please-action/git/ref/tags/<tag>`), nunca copiarlo.

## Workflow

`.github/workflows/release-please.yml`, igual para Python y Node:

```yaml
name: release-please

on:
  push:
    branches: [main]

permissions: {}

jobs:
  release-please:
    runs-on: ubuntu-latest
    permissions:
      contents: write
      issues: write
      pull-requests: write
    steps:
      - uses: googleapis/release-please-action@668c1de704f17c706ec89857d41bc761a4835d9a # v5.0.2
        with:
          target-branch: main
          config-file: release-please-config.json
          manifest-file: .release-please-manifest.json
```

En el repo, *Settings > Actions > General* tiene que permitir que GitHub Actions cree PRs.
Un PR o tag creado con `GITHUB_TOKEN` no dispara otros workflows: CI no corre solo sobre el
PR de release.

## Config

`release-please-config.json`:

```json
{
  "packages": {
    ".": {
      "release-type": "python",
      "bump-minor-pre-major": true
    }
  }
}
```

`.release-please-manifest.json`, con la versión actual:

```json
{ ".": "0.1.0" }
```

| Stack | `release-type` | Fuente de la versión | Notas |
| --- | --- | --- | --- |
| Python (uv) | `python` | `version` en `pyproject.toml` | El producto la lee con `importlib.metadata.version("<paquete>")`. `uv.lock` guarda la versión del propio proyecto: el PR de release tiene que pasar `uv lock --check` antes de mergearse. |
| Node | `node` | `version` en `package.json` | release-please actualiza también `package-lock.json`. |

`CHANGELOG.md` lo crea y lo mantiene release-please; no se edita a mano.
