# Mapa de flujos

El mapa de navegación es un archivo de datos, no un diagrama: un test puede leerlo y fallar
cuando una pantalla queda sin entrada.

## Formato de `docs/flows.yaml`

```yaml
entry: /                       # donde empieza todo recorrido
routes:                        # toda ruta GET de la app, como plantilla
  - path: /
  - path: /channels
  - path: /channels/{id}
    example: /channels/1       # valor real para el recorrido con navegador
  - path: /settings
edges:                         # cómo se llega de una ruta a otra
  - { from: /, to: /channels, via: link, label: Canales }
  - { from: /channels, to: "/channels/{id}", via: link, label: nombre del canal }
  - { from: /, to: /settings, via: button, label: Ajustes }
journeys:                      # 3 a 5 recorridos reales de usuario
  - name: Abrir un canal desde el inicio
    steps: [/, /channels, "/channels/{id}"]
```

- `via` es `link`, `button` o `form`. Un `form` no cuenta como entrada de una ruta que se
  puede ver: toda ruta, salvo `entry`, tiene al menos un `link` o `button` que llega a ella.
- `label` es el texto visible o el nombre accesible del control: el recorrido con navegador lo
  usa para hacer clic.
- Las rutas que sólo existen para máquinas (API, webhooks, archivos) no van al mapa; se
  excluyen con una lista explícita en el test, nunca por omisión.

## Tests

Dos tests, los dos en la verificación del proyecto y en CI.

### 1. Alcanzabilidad estática

Compara el mapa con las rutas reales del router y recorre el grafo. Ejemplo en Python
(pytest); en otro stack, el mismo algoritmo con la introspección de rutas del framework:

```python
from collections import deque
import yaml

def test_every_get_route_is_reachable():
    flows = yaml.safe_load(open("docs/flows.yaml"))
    mapped = {r["path"] for r in flows["routes"]}
    assert app_get_routes() - EXCLUDED == mapped  # app_get_routes(): del router del framework
    for edge in flows["edges"]:
        assert {edge["from"], edge["to"]} <= mapped, edge
    inbound = {e["to"] for e in flows["edges"] if e["via"] in ("link", "button")}
    assert mapped - inbound - {flows["entry"]} == set(), "rutas sin enlace ni botón de entrada"
    seen, queue = {flows["entry"]}, deque([flows["entry"]])
    while queue:
        node = queue.popleft()
        for e in flows["edges"]:
            if e["from"] == node and e["via"] != "form" and e["to"] not in seen:
                seen.add(e["to"]); queue.append(e["to"])
    assert mapped - seen == set(), "rutas inalcanzables desde entry"
```

Agregar además un test que renderiza cada `from` y comprueba que su `label` aparece como
enlace o botón: así el mapa no puede mentir sobre la plantilla.

### 2. Recorrido que sólo hace clic

Con Playwright: abre `entry` y desde ahí sólo hace clic en enlaces y botones visibles, nunca
navega escribiendo una URL. Falla si queda una ruta del mapa sin visitar.

```ts
import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import { parse } from "yaml";

const flows = parse(readFileSync("docs/flows.yaml", "utf8"));
const toRegex = (p: string) => new RegExp("^" + p.replace(/\{[^}]+\}/g, "[^/]+") + "/?$");

test("todas las rutas se alcanzan haciendo clic", async ({ page }) => {
  const pending = new Set<string>(flows.routes.map((r: { path: string }) => r.path));
  const match = (url: string) =>
    [...pending].find((p) => toRegex(p).test(new URL(url).pathname));
  const queue: string[][] = [[]];               // caminos de clics desde entry
  while (queue.length && pending.size) {
    const path = queue.shift()!;
    await page.goto(flows.entry);               // único goto: volver al inicio
    for (const label of path) await page.getByRole("link", { name: label })
      .or(page.getByRole("button", { name: label })).first().click();
    const here = match(page.url());
    if (!here) continue;
    pending.delete(here);
    for (const e of flows.edges.filter((e: any) => toRegex(e.from).test(new URL(page.url()).pathname)
      && e.via !== "form" && pending.has(e.to)))
      queue.push([...path, e.label]);
  }
  expect([...pending]).toEqual([]);
});
```

Los datos de ejemplo (`example`) se cargan con los fixtures del proyecto antes del recorrido.
