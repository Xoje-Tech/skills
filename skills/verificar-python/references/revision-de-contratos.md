# Revisión de contratos afectados

Elegir sólo los apartados que el cambio toque o las garantías que el proyecto prometa.
No configurar nuevos controles durante una revisión de solo lectura.

## Comportamiento y fronteras

- Cubrir resultados válidos, límites, errores y comportamiento previo compartido.
  Para CLI, comprobar stdout, stderr y código de salida cuando sean contractuales.
- Verificar rechazo antes de efectos: datos y contadores quedan sin cambios ante
  entradas inválidas, salvo contrato explícito de operaciones parciales.
- La validación manual es válida para contratos simples; un esquema no es obligatorio
  por recibir archivos o variables de entorno. Si existe un esquema, comprobar
  coerciones, campos desconocidos y que ningún recorrido lo saltee.
- Comprobar errores y logs completos, incluida la causa encadenada, con valores
  ficticios identificables para detectar exposición accidental de datos sensibles.
- Evitar que fixtures hereden un error de constantes de producción.

## Estructura e imports

Comprobar que cálculos reutilizables no dependan de impresión o escritura y que las
salidas no dupliquen algoritmos. Revisar ciclos y dependencia de módulos sólo en el
ámbito cambiado; no exigir una arquitectura nueva.

Si se promete un adaptador mínimo, inspeccionar import, destino, firma y delegación,
y probar el recorrido público con datos seguros. El análisis sintáctico no demuestra
que los nombres resuelvan ni que el destino sea invocable.

Si se promete importar sin efectos o sin opcionales, probar en un intérprete nuevo
con entorno controlado y sin recursos reales. No reutilizar un módulo ya cacheado
como evidencia de independencia. Revisar primero los efectos potenciales del import.

## Entornos y distribución

Cuando se promete un paquete instalado, probar el artefacto fuera del checkout en
un entorno aislado autorizado. No confundir import desde el árbol fuente con
instalación correcta. Verificar core/opcionales sólo si son perfiles soportados.
Si instalar requiere acceso o descarga no aprobados, informar la comprobación pendiente.

## Cálculos y documentación

Verificar población, ausentes, denominadores, unidades, redondeo y vacíos contra
ejemplos independientes. Comprobar preservación de entradas si se promete.

Si cambia una API documentada, contrastar firmas y ejemplos y ejecutar el build
existente cuando sea seguro. No añadir generadores, builders ni servicios por defecto.
