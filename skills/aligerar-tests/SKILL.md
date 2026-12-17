---
name: aligerar-tests
description: Aligera una suite de tests lenta o grande sin perder protección, con evidencia antes y después - perfil de tiempos, abaratar el setup (plantillas copiadas por test), tamaños small/medium/large, correr sólo lo afectado (pytest-testmon) y borrar tests sólo con una matriz de kills de mutación. Úsala cuando la suite tarda demasiado, cuando el humano sospecha que hay tests de más o redundantes, o al decidir si un test sobra; no sirve para encontrar huecos de cobertura (eso es mutation testing normal).
---

# Aligerar tests

Aligerar es **abaratar antes que borrar**. Lo que pesa casi nunca es la cantidad de tests: es
el setup caro repetido (repos git, claves, procesos, servidores). Borrar rinde poco y es la
única acción que puede perder protección, así que va última y con prueba.

Toda medición de tiempo es **evidencia** sólo si se tomó con la máquina en reposo: mirá
`sysctl -n vm.loadavg` (o `uptime`) y esperá a que el promedio de 5 minutos baje, no sólo el
de 1 minuto. Un tiempo tomado con carga no se compara con nada. En una máquina compartida no
corras dos mediciones, una matriz y un gate a la vez.

## Pasos

### 1. Perfilar

`pytest -q -p no:cacheprovider --durations=0` sobre la suite completa, una vez, y sumar el
tiempo por archivo. Listo cuando tenés: los archivos que se llevan la mayor parte del tiempo
(suele ser menos del 10 % de los archivos para más de la mitad del tiempo), y cuánto suman los
tests baratos (por debajo de 0,05 s). Si los baratos son el grueso de los tests pero una
fracción mínima del tiempo, borrar tests no aligera: seguí con el paso 2.

### 2. Abaratar el setup de los archivos caros

Para cada archivo caro, compará el tiempo de pared del archivo con la suma de sus tests: la
diferencia es arranque e importación; un setup alto por test es setup repetido.

- **Plantilla copiada por test.** Lo caro (git init, commits base, claves de firma, clones) se
  arma una vez por sesión o worker de xdist (`tmp_path_factory`) y cada test recibe una copia
  en `tmp_path` (`shutil.copytree(..., symlinks=True)`); se re-apuntan las rutas absolutas que
  la copia necesite (remotes). La plantilla nunca se toca: una huella (ruta, tamaño, mtime,
  modo de cada archivo) tomada al construirla y comparada al terminar cada test hace fallar al
  test que la cambió.
- Mismos tests, mismas aserciones y parametrización; nada se borra en este paso.
- Medí antes y después en serie, tres corridas de cada lado con el mismo intérprete, y reportá
  medianas. Listo cuando el archivo pasa igual, también en otro orden, y la tabla de tiempos
  está en el commit y en el PR.

### 3. Marcar tamaños

Tamaños por recursos, como Google: `small` (un proceso, sin disco, sin red, sin sleeps),
`medium` (disco, localhost, subprocesos), `large` (sistema completo, aceptación).

- Asignación automática en `conftest.py` (`pytest_collection_modifyitems`, `tryfirst`):
  `large` por carpeta de aceptación, `medium` si el cierre de fixtures llega a `tmp_path` o
  similares, `small` el resto. Una marca explícita gana; dos tamaños explícitos son error de
  colección. Marcadores registrados con `--strict-markers`.
- Después medí `pytest -m small` en serie: los archivos que lanzan procesos sin `tmp_path`
  quedan mal clasificados como `small`; marcalos `medium` a mano con un comentario del porqué.
- CI y el gate siguen corriendo todos los tamaños. Listo cuando cada test tiene exactamente
  un tamaño (`-m "not small and not medium and not large"` no recoge nada) y el tiempo de
  `-m small` está medido.

### 4. Correr sólo lo afectado mientras se desarrolla

`pytest-testmon` (dependencia de desarrollo fijada, incorporada con
[incorporar-tecnologia](../incorporar-tecnologia/SKILL.md)): `pytest --testmon -q` corre sólo
los tests cuyo código cambió. Es opt-in: nunca en `addopts`, CI ni el gate; un test lo fija.
No sigue archivos estáticos (plantillas, `.feature`, datos TOML): tras cambiarlos, corré los
tests del área por ruta. `-m`/`-k` apagan la selección salvo `--testmon-forceselect`.

### 5. Borrar sólo con matriz de kills

Coverage no prueba redundancia: dos tests que recorren las mismas líneas pueden comprobar
cosas distintas. La única evidencia es la **matriz de kills**: cada mutante contra todos los
tests que lo alcanzan, sin cortar en el primer fallo (mutmut corta; hace falta correr cada
mutante con todos los tests, por ejemplo con `MUTANT_UNDER_TEST` y un pytest por mutante).

- Mutá sólo el módulo bajo prueba. Un módulo que todos los tests cargan al arrancar los hace
  fallar a todos con cualquier mutante y los muestra falsamente redundantes.
- Partí la matriz en tandas por módulo (minutos, no horas) y combiná las tandas del mismo
  archivo de tests antes de decidir: un test sin kills únicos en un módulo puede tenerlos en
  otro.
- Candidato: un test sin kills únicos. Set cover ponderado por tiempo: el subconjunto mínimo
  que conserva todos los kills, y cuánto ahorra frente al total.
- Se borra sólo si el ahorro importa frente al tiempo del archivo y el test no es de seguridad
  ni de contrato: los escenarios de ataque (otra clave, sin firma, historial manipulado) se
  quedan aunque la matriz diga que otro test mata los mismos mutantes. Antes de borrar,
  repetí la matriz de esos tests para descartar kills inestables.
- Listo cuando el PR trae la tabla de tests, tiempo y puntaje de mutación antes y después, y
  el puntaje es igual o mayor.

## Evidencia en el PR

| Qué | Antes | Después |
| --- | --- | --- |
| Tests | | |
| Tiempo (mediana de 3, en serie, máquina en reposo) | | |
| Puntaje de mutación del módulo (si se borró algo) | | |

El gate o CI corre **antes** del merge: después del merge ya no prueba nada.

## Seguimiento continuo

Con un runner propio, guardar el `--junitxml` de cada corrida da sin costo la duración por test
en el tiempo (regresiones de velocidad), la tasa de tests inestables (casi siempre los
`large`) y los tests que nunca fallaron, candidatos a revisar con el paso 5.

## Caso de referencia

life-os, diciembre de 2026 (`odd/tasks/aligerar-suite.md`): 15 de 160 archivos se llevaban el
57 % del tiempo y los tests de menos de 0,05 s sumaban el 1 %. Plantillas git: −21 % y −49 % en
los dos archivos piloto. La matriz de `test_signed_approvals.py` (737 mutantes) mostró 6 de 12
tests suficientes, pero borrar los otros 6 ahorraba 2,8 s y eran escenarios de ataque: se
abarató en vez de borrar. `-m small` bajó de 110 s a 56 s al marcar `medium` dos archivos que
lanzaban procesos.
