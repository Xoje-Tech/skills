# Validación en fronteras

Definir primero qué se acepta, qué se rechaza y qué normalizaciones están permitidas.
Validar antes de producir efectos. El dominio recibe valores válidos, no entradas
crudas ni modelos de una biblioteca elegida sólo para el transporte.

## Elegir el mecanismo

| Contrato | Mecanismo |
| --- | --- |
| Pocos valores y restricciones simples | Comprobaciones explícitas con if/raise y excepciones específicas |
| Estructura anidada, campos relacionados o múltiples formatos | Reutilizar el esquema existente; si no hay, proponer una biblioteca como Pydantic |
| Restricciones docentes o dependencias limitadas | Biblioteca estándar y validación manual completa |
| Sin entrada externa | No añadir validación o dependencias preventivas |

Leer un archivo o una variable de entorno no obliga por sí solo a usar un esquema.
La complejidad del contrato decide. Si se adopta una biblioteca, declararla como
dependencia de ejecución, verificar su versión y documentar coerciones; no instalarla
implícitamente. No usar constructores o atajos que omitan validación.

## Contrato observable

- Usar el parser apropiado para JSON, CSV u otro formato; comprobar además estructura,
  tipos, valores y relaciones que el parser no garantiza.
- Distinguir ausencia, vacío, cero y valor inválido. Declarar si se permiten campos
  desconocidos y conversiones de texto a número o booleano.
- Rechazar antes de escribir datos o llamar servicios; no dejar resultados parciales
  salvo que el contrato los defina y permita recuperarlos.
- Dar un diagnóstico útil sin mostrar credenciales, cuerpos privados ni valores
  sensibles. Revisar mensajes, logs y traceback, incluida la cadena causal.
- Conservar la causa internamente cuando ayude al diagnóstico, pero no publicar
  excepciones crudas si contienen datos sensibles.
- Probar entradas válidas, rechazo y límites del contrato; verificar código de salida,
  canales de diagnóstico y ausencia de efectos ante rechazo.

Los valores esperados de fixtures deben ser independientes de constantes de producción:
compartir un typo entre implementación y prueba no demuestra corrección.
