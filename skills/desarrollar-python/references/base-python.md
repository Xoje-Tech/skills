# Base Python al preparar un proyecto

Aplicar sólo al crear o preparar explícitamente el entorno, no como requisito
previo de cualquier corrección. Las instrucciones locales y restricciones docentes
prevalecen; documentar incompatibilidades sin alterar CI para evitarlas.

## Elegir y declarar

- Acordar versión mínima según despliegue y dependencias; no exigir Python 3.11
  por defecto. Alinear entorno, metadatos y herramientas con esa versión.
- Conservar el gestor existente. Si no hay uno, proponer uv; no instalarlo ni
  descargar dependencias sin la aprobación correspondiente.
- Proponer Ruff para formato y lint, y Pyright estricto para tipos. Una vez aceptada
  esa base, declararlos como dependencias locales de desarrollo y configurar sus
  rutas reales. No ocultar diagnósticos con exclusiones amplias.
- Como punto de partida aceptado para Ruff: longitud 88, reglas E, F e I y objetivo
  correspondiente a la versión mínima. Respetar una configuración existente coherente.
- Centralizar configuración compatible en pyproject.toml; conservar lockfile y
  distinguir dependencias de ejecución, desarrollo y opcionales.
- Añadir pytest sólo si se necesita una suite que lo utilice. Una comprobación
  funcional reproducible puede bastar para un script sencillo.
- No añadir hooks, CI, backend de construcción ni herramientas de arquitectura sin
  una necesidad concreta y autorización para ese alcance.

## Arranque y evidencia

Para aplicaciones empaquetadas, declarar un comando en project.scripts que apunte
a una función real y configurar el backend y descubrimiento de paquetes. Conservar
main.py cuando sea parte del contrato. Una biblioteca no necesita una CLI inventada.

Documentar instalación reproducible y comandos de formato, lint, tipos, pruebas
y arranque pertinentes. Consultar documentación oficial de las versiones elegidas
antes de escribir opciones o configuración; no copiar un archivo de otro proyecto.

Validar cada garantía adoptada: una configuración presente no demuestra que
el arranque o los controles funcionen. No ejecutar el arranque contra recursos
reales si sus efectos no están autorizados.
