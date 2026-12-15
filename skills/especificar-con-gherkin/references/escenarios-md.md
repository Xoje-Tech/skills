# Escenarios en Markdown para issues y PRs

`scripts/escenarios-md` lee los `.feature` del repo con el parser oficial de Cucumber e
imprime Markdown para pegar en el cuerpo de una issue o un PR. Así se leen los escenarios
acordados sin abrir los archivos.

## Uso

Desde cualquier carpeta del repo (requiere `uv`; la primera corrida instala el parser fijado,
después no usa red):

```sh
SCRIPT=<ruta a esta skill>/scripts/escenarios-md
"$SCRIPT" --changed                     # sólo los .feature con cambios contra la base
"$SCRIPT" --changed docs/product/features/storyboard.feature
"$SCRIPT" --base origin/main --head mi-rama --changed   # lee la rama sin tocar el worktree
"$SCRIPT" --changed | gh issue create --title "..." --body-file -
```

- Base por defecto: la rama por defecto del remoto (`origin/HEAD`); los repos son trunk-based.
  Sin ninguna de las dos, `--base` es obligatorio.
- Sin `--head` lee el worktree, incluidos archivos nuevos sin commitear.
- Salida 0 si imprimió; 1 si un `.feature` no parsea (nombra archivo y línea); 2 por uso.

## Qué imprime

Por cada `.feature`: una tabla Regla → Escenario → primer paso `Then` (lo que la app crea o
muestra) y un `<details>` por regla con cada escenario copiado tal cual, con sus tags y
`Examples`. Marcas contra la base: 🆕 escenario o archivo nuevo, ✏️ cambiado (el bloque del
escenario difiere), 🗑️ eliminado (se muestra el bloque de la base). Un escenario se identifica
por su nombre: renombrarlo se ve como 🗑️ más 🆕.

Para pegar la sección en un cuerpo que ya tiene texto, generarla aparte y reemplazar la
sección `## 📖 Escenarios` anterior; nunca editarla a mano.

## Dependencia fijada

| Paquete | Versión | Fuente | Licencia |
| --- | --- | --- | --- |
| `gherkin-official` (PyPI) | 43.1.0 | [cucumber/gherkin](https://github.com/cucumber/gherkin) tag `v43.1.0`, commit `26347ace90ba6303e313779cbaaf813dd3df043a` | MIT |

La versión exacta va en la cabecera PEP 723 del script y `scripts/escenarios-md.lock` fija
hashes de ella y de su dependencia; `uv run --locked` falla si no coinciden. Para subirla:
cambiar la versión en la cabecera, correr `uv lock --script scripts/escenarios-md`, actualizar
esta tabla y el test que comprueba el pin, y correr los tests del repo.
