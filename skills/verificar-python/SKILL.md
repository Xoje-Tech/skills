---
name: verificar-python
description: "Revisar código Python o comprobar cambios con pruebas proporcionales, controles del proyecto y evidencia explícita. Usar en revisiones de scripts, aplicaciones, bibliotecas y ejercicios; no instala herramientas ni modifica archivos durante una revisión de solo lectura."
---

# Verificar Python

## Cuándo aplicarla

Aplicar al revisar Python o comprobar una implementación. Se puede usar por separado:
no exige instalar otra skill ni adoptar un stack nuevo.

## Reglas

- Una revisión es de solo lectura salvo autorización explícita de cambios.
  No completar configuración, instalar dependencias o corregir código por iniciativa propia.
- Leer instrucciones, versión, comandos, diff y consumidores afectados. En ejercicios,
  conservar requisitos docentes y autocalificación.
- Priorizar hallazgos demostrables con ubicación, consecuencia y reproducción.
  Distinguir defecto funcional de preferencia o convención acordada.
- Inspeccionar comandos, fixtures y configuración antes de ejecutar: no iniciar
  servicios, acceder a credenciales, descargar dependencias ni correr pruebas live
  implícitamente. El código de prueba también puede tener efectos.
- No debilitar tests, tipos o configuración para obtener aprobación. No sustituir
  pruebas funcionales con compilación, lint o imports.

## Decisiones

| Situación | Acción |
| --- | --- |
| Hay suite | Ejecutar primero pruebas afectadas y ampliar según consumidores y riesgo |
| Script sin suite | Usar una comprobación funcional reproducible si cubre el contrato |
| Herramienta ausente o ejecución sin autorización | Declarar el control bloqueado y continuar los independientes |
| Convención no adoptada por el proyecto | Informarla como propuesta, no como defecto |
| Validación, imports, empaquetado o cálculos afectados | Aplicar los casos pertinentes de [revisión de contratos](references/revision-de-contratos.md) |

## Pasos

1. Precisar alcance y resultados observables; revisar lógica, errores, recursos,
   compatibilidad y efectos antes de ejecutar.
2. Comprobar regresión y casos del contrato, incluidos límites y rechazos.
   Usar datos ficticios y estado temporal; no simular la lógica bajo prueba.
3. Ejecutar controles existentes con el entorno del proyecto siguiendo
   [ejecución y evidencia](references/ejecucion-y-evidencia.md).
4. Inspeccionar responsabilidades e imports sólo en el ámbito afectado.
   No imponer arquitectura, enums, herramientas ni una versión de Python.
5. Contrastar resultados con el contrato, no con la implementación.
   No atribuir un fallo al cambio o a la base sin evidencia.

## Resultado

Informar hallazgos por gravedad con ubicación y evidencia; después, comandos,
directorio de ejecución y resultado: aprobado, fallido, bloqueado o no ejecutado
con motivo. Separar configuración inspeccionada de garantías probadas e indicar
CI remoto observado o desconocido. Una revisión parcial no es una aprobación.

## Referencias

Las referencias anteriores contienen el procedimiento de verificación.
La skill [desarrollar-python](../desarrollar-python/SKILL.md) orienta una implementación
posterior autorizada, pero no es necesaria para ejecutar esta revisión.
