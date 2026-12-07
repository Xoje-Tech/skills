---
name: desarrollar-python
description: "Crear, corregir o refactorizar código Python respetando el contrato y el stack del proyecto. Usar al modificar scripts, aplicaciones, bibliotecas o ejercicios Python; no para una revisión de solo lectura ni para imponer una migración de herramientas."
---

# Desarrollar Python

## Cuándo aplicarla

Aplicar al implementar cambios Python. Para revisar sin escribir, usar
[verificar-python](../verificar-python/SKILL.md); no es un prerrequisito instalado:
el procedimiento de desarrollo de esta skill es autónomo.

## Reglas

- Leer instrucciones, versión mínima, configuración, dependencias y comandos del
  subproyecto afectado. En ejercicios, respetar firmas, técnicas permitidas, archivos,
  salida exacta y autocalificación.
- Resolver el comportamiento solicitado con el cambio mínimo. No reorganizar código
  ajeno ni instalar herramientas por el solo hecho de activar esta skill.
- Preservar API, formatos, stdout, stderr y códigos de salida salvo cambio autorizado.
- Separar cálculo de entrada/salida cuando permita probarlo o reutilizarlo. Mantener
  responsabilidades reconocibles; no imponer DDD, capas, enums ni paquetes por defecto.
- Anotar contratos públicos y funciones modificadas con tipos compatibles con la
  versión real. Las anotaciones no validan entradas en ejecución.
- Usar parsers del formato, nunca ejecutar datos. Manejar recursos con cierre
  garantizado y errores esperables con excepciones específicas. No ocultar fallos,
  filtrar datos sensibles ni ejecutar operaciones al importar.

## Decisiones

| Situación | Acción |
| --- | --- |
| Proyecto existente | Conservar gestor, estructura y controles; informar carencias sin migrar por iniciativa propia |
| Proyecto nuevo o preparación autorizada | Aplicar [base Python](references/base-python.md) |
| Entrada externa nueva o modificada | Elegir validación manual o esquema con [fronteras](references/fronteras.md) |
| Cambio de módulos, arranque, empaquetado o cálculos | Consultar sólo lo pertinente de [contratos](references/contratos.md) |
| Dependencia nueva | Proponer motivo, coste y alternativa antes de instalar; respetar la aprobación del proyecto |

## Pasos

1. Identificar entradas, efectos, consumidores y resultados esperados del cambio.
2. Reutilizar pruebas existentes. Para comportamiento determinista, reproducir el
   fallo con una prueba antes de corregirlo; justificar cuando no haya un RED útil.
3. Implementar sin duplicar lógica entre CLI, pruebas y ejemplos. Revisar imports y
   efectos de ejecución antes de invocar el programa.
4. Ejecutar pruebas pertinentes y controles disponibles del proyecto. Comprobar
   también el comportamiento previo que comparta la lógica modificada.
5. Actualizar ayuda y documentación de los contratos cambiados. Para una revisión
   sistemática adicional, consultar la skill verificadora enlazada arriba.

## Resultado

Informar archivos cambiados, comportamiento cubierto, comandos y resultados,
controles no ejecutados con motivo y riesgos pendientes. No declarar verificado
lo que sólo se inspeccionó.

## Referencias

Las tres referencias anteriores son condicionales; no cargarlas todas por defecto.
