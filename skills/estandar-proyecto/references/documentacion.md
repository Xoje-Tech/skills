# Documentación como sistema

Se documenta a mano sólo lo que el código no puede contar. Toda regla dura es un check; el
resto se carga a demanda. Nada de esto depende de un harness: son archivos Markdown y un test.

## Qué se documenta y qué no

| Se documenta | No se documenta |
| --- | --- |
| Decisiones con su porqué (ADR) | Tours del código ni árboles de carpetas: el agente los lee del repo |
| Operación: cómo se accede, despliega, vuelve atrás y diagnostica | Cómo funciona hoy el código: esa explicación se genera a demanda y no se versiona |
| Producto: visión, capacidades en Gherkin, glosario | Lo que ya dice un test, un tipo o un comando con `--help` |
| Planes de trabajo en curso | Reglas que un linter o un test ya hacen cumplir (se apunta al check) |

Un documento que repite el código se desactualiza en silencio; uno que explica una decisión
sigue siendo cierto aunque el código cambie.

## Tipos, uno por archivo

Cada archivo es de un solo tipo. Mezclar un tutorial con una referencia obliga a leer todo para
encontrar una cosa.

| `tipo` | Para qué | Dónde suele vivir |
| --- | --- | --- |
| `tutorial` | Aprender haciendo, de cero a algo que funciona | `docs/` |
| `how-to` | Lograr una tarea concreta, con pasos | `docs/` |
| `referencia` | Consultar datos exactos: variables, puertos, flags | `docs/config.md` |
| `explicacion` | Entender el porqué de un diseño o un concepto | `docs/domain/` |
| `adr` | Una decisión: contexto, decisión, consecuencias | `docs/adr/NNNN-titulo.md` |
| `spec` | Comportamiento acordado del producto | `docs/product/` |
| `plan` | Trabajo en curso; se borra o archiva al cerrar | `odd/tasks/` |
| `runbook` | Una tarea de operación con comandos para copiar y pegar, **condiciones de pausa** (cuándo parar y avisar) y cada paso **destructivo** marcado como tal | `docs/operacion/` |
| `review` | Criterios de juicio para quien revisa un PR | raíz del repo |

Los cuatro primeros son los de [Diátaxis](https://diataxis.fr/).

## Front-matter mínimo

```yaml
---
tipo: runbook
estado: vigente
not_for: migraciones de esquema
---
```

- `tipo`: uno de la tabla de arriba.
- `estado`: `borrador | vigente | reemplazado`. Un documento `reemplazado` enlaza al que lo
  reemplaza; no se borra si otro documento lo cita.
- `not_for` (opcional): qué casos no cubre, para que nadie lo use donde no aplica.

No lleva fecha de última verificación: ningún check la puede comprobar, así que sería prosa
que miente con el tiempo.

## Índice

`docs/README.md` lista cada documento de `docs/` con su tipo y una línea de para qué sirve.
Los ADR están todos en el índice, y el log de decisiones vive en `docs/adr/log.md`. El índice
es lo que lee un agente para decidir qué cargar; lo que no está ahí, el test lo marca.

## Plantilla de test

El test corre en `verify` igual que el resto ([calidad y CI](calidad-ci.md)). Adaptalo al
lenguaje del proyecto; en Python:

```python
import pathlib, re, unittest

DOCS = pathlib.Path(__file__).resolve().parents[1] / "docs"
TIPOS = {"tutorial", "how-to", "referencia", "explicacion", "adr", "spec", "plan",
         "runbook", "review"}
ESTADOS = {"borrador", "vigente", "reemplazado"}
LINK = re.compile(r"\]\(([^)#\s]+)")


def front_matter(path):
    lines = path.read_text().split("\n")
    if lines[0] != "---":
        return {}
    end = lines.index("---", 1)
    return dict(l.split(": ", 1) for l in lines[1:end] if ": " in l)


class DocsTest(unittest.TestCase):
    def docs(self):
        return [p for p in DOCS.rglob("*.md") if p.name not in {"README.md", "log.md"}]

    def test_front_matter(self):
        for path in self.docs():
            meta = front_matter(path)
            with self.subTest(doc=str(path)):
                self.assertIn(meta.get("tipo"), TIPOS)
                self.assertIn(meta.get("estado"), ESTADOS)

    def test_relative_links_exist(self):
        for path in DOCS.rglob("*.md"):
            for target in LINK.findall(path.read_text()):
                if "://" not in target:
                    with self.subTest(doc=str(path), link=target):
                        self.assertTrue((path.parent / target).exists())

    def test_every_adr_is_in_the_index(self):
        index = (DOCS / "README.md").read_text()
        for adr in (DOCS / "adr").glob("[0-9]*.md"):
            with self.subTest(adr=adr.name):
                self.assertIn(f"adr/{adr.name}", index)
```
