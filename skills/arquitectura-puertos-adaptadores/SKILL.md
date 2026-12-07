---
name: arquitectura-puertos-adaptadores
description: Mantiene un proyecto con dominio aislado de la infraestructura (puertos y adaptadores, arquitectura hexagonal) y hace cumplir esa frontera con un test que falla. Úsala al crear la estructura de un proyecto, al agregar persistencia, un servicio externo o un SDK, al escribir un caso de uso, o cuando un import de infraestructura aparece en el dominio o en la UI; no impone un lenguaje ni un framework.
---

# Puertos y adaptadores

El dominio describe **qué** necesita (puertos); la infraestructura dice **cómo** (adaptadores).
La UI y los puntos de entrada consumen puertos, nunca un SDK. Así se puede cambiar de base de
datos, testear el dominio sin emuladores y leer las reglas de negocio en un solo lugar.

## Capas

| Capa | Contiene | Puede importar | Nunca importa |
| --- | --- | --- | --- |
| Dominio (`core`) | Entidades, esquemas de validación, reglas, casos de uso, **interfaces de puerto** | Su lenguaje, una librería de validación pura | SDK, ORM, cliente HTTP, framework de UI, adaptadores |
| Adaptadores (`data-*`, `infra-*`) | Una implementación por puerto y tecnología; mapeo entre el formato externo y el dominio | Dominio + el SDK que implementan | UI |
| Entrada (UI, CLI, API) | Pantallas, comandos, handlers; el **cableado** que elige qué adaptador usar | Dominio (puertos y casos de uso) | SDK directamente |

El cableado (composition root) es el único lugar fuera de los adaptadores que nombra un
adaptador concreto: un módulo que construye las implementaciones y las inyecta.

## Reglas

- **La frontera se comprueba, no se promete.** Un test de arquitectura recorre las fuentes del
  dominio y falla si importa algo fuera de una lista permitida. Mejor lista permitida que lista
  prohibida: un SDK nuevo queda bloqueado sin actualizar el test. Si el linter lo soporta,
  sumar también una regla de imports restringidos para fallar en el editor.
- **Puerto nuevo antes que import nuevo.** ¿El dominio necesita persistir, enviar o consultar
  algo? Se agrega la interfaz en el dominio y su implementación en el adaptador, en ese orden.
- **El puerto habla el idioma del dominio**: recibe y devuelve tipos del dominio, nunca tipos del
  SDK (documentos, snapshots, respuestas HTTP). El adaptador valida lo que lee con el esquema del
  dominio antes de devolverlo.
- **Un puerto, una responsabilidad**: repositorios por agregado o servicios por capacidad, no un
  "DataService" que lo hace todo. Un método de escritura existe sólo cuando hay un caso de uso
  que lo pide.
- **Errores del dominio, no del SDK**: el adaptador traduce los errores de la tecnología a
  errores que el dominio y la UI entienden.

## Tests por capa

| Capa | Cómo | Qué no hace falta |
| --- | --- | --- |
| Dominio | Unitarios puros; los puertos con dobles en memoria | Red, emuladores, base de datos |
| Adaptador | Contra la tecnología real o su emulador; mismo contrato que el doble | Lógica de negocio (ya está testeada) |
| Arquitectura | El test de frontera, en la suite normal | — |

Orden al agregar algo: test que falla del caso de uso → puerto → caso de uso → test del
adaptador → adaptador → UI.

## Test de frontera (ejemplo TypeScript con Vitest)

```ts
import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { expect, it } from 'vitest'

const SRC = join(import.meta.dirname, '..', 'src')
const ALLOWED = /^(zod|\.{1,2}\/)/ // dependencias permitidas en el dominio

const files = (dir: string): string[] =>
  readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? files(join(dir, e.name)) : e.name.endsWith('.ts') ? [join(dir, e.name)] : [],
  )

it('el dominio sólo importa dependencias permitidas', () => {
  expect(files(SRC).length).toBeGreaterThan(0) // que el test no pase por vacío
  const offenders = files(SRC).flatMap((f) =>
    [...readFileSync(f, 'utf8').matchAll(/from\s+(?:'|")(.+?)(?:'|")/g)]
      .map((m) => m[1] ?? '')
      .filter((spec) => !ALLOWED.test(spec))
      .map((spec) => `${f}: ${spec}`),
  )
  expect(offenders).toEqual([])
})
```

En otros lenguajes, lo mismo con su herramienta: `import-linter` en Python, ArchUnit en Java,
`depguard` en Go.

## Al terminar

Reportar qué puerto se agregó o cambió, qué adaptador lo implementa, dónde se cablea y el
resultado del test de frontera.
