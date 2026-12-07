# Ejecución y evidencia

## Preparar sin alterar el entorno

Identificar raíz del subproyecto, versión, gestor y comandos documentados.
Preferir su comando de verificación si su alcance y efectos son adecuados.
No asumir que uv, pytest, Ruff o Pyright estén instalados por activar esta skill.

Inspeccionar configuración de tests, fixtures, plugins y marcadores: excluir live
sólo mediante mecanismos conocidos y comprobar que la selección los excluye realmente.
Si no se pueden separar con seguridad, no ejecutar esa suite; informar el bloqueo.
Usar servicios reales sólo con autorización expresa para sus efectos y datos.

## Controles

Con herramientas ya disponibles, adaptar estas invocaciones al proyecto:

| Control | Ejemplo | Qué demuestra |
| --- | --- | --- |
| Lint | ruff check . | Reglas configuradas sobre los archivos incluidos |
| Formato | ruff format --check . | Conformidad con el formato configurado, sin autoarreglo |
| Tipos | pyright | Contratos estáticos según modo y rutas reales |
| Pruebas | python -m pytest | Casos seleccionados y efectivamente ejecutados |

Los ejemplos no son órdenes de instalación. Usar ejecutables del entorno existente.
Si uv es el gestor, comprobar su política de sincronización antes de usar uv run:
puede modificar el entorno o descargar dependencias. No añadir flags de versiones
desconocidas; consultar documentación oficial aplicable.

Comprobar modo estricto de Pyright si forma parte del contrato; no exigir migrarlo
en una revisión. Inspeccionar que exclusiones y rutas no dejan fuera el código cambiado.
Un resultado verde sobre cero tests o archivos excluidos no cubre el cambio.

Revisar efectos antes de probar el arranque. Usar datos de prueba o una invocación
sin efectos cuando baste; --help sólo demuestra ayuda, no el flujo completo.
No importar módulos desconocidos como prueba inocua.

## Reportar

Por cada control: comando exacto, directorio relativo, resultado y evidencia relevante.
Indicar fallos, skips, selección parcial y controles bloqueados o no ejecutados.
Los tests que requieren servicios no disponibles siguen pendientes.

No afirmar que CI pasó por resultados locales. Para declarar un fallo preexistente,
usar evidencia comparable de la base; si no existe, mantener la atribución abierta.
Tras una corrección autorizada, repetir el control fallido y los afectados por ella.
