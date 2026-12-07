# Contratos condicionales

Cargar sólo el apartado afectado. No convertir estas opciones en una lista obligatoria
para todo script.

## Responsabilidades e imports

Mantener el punto de entrada pequeño cuando su contrato sea delegar. Una CLI puede
coordinar configuración, lectura, cálculo y salida; los cálculos reutilizables deben
poder probarse sin imprimir ni escribir.

Agrupar por responsabilidades del proyecto, respetando una estructura coherente.
Mantener tipos y constantes con su propietario; varios consumidores no justifican
por sí solos un paquete compartido. Evitar duplicación y ciclos de imports.
No imponer árboles de directorios ni límites arbitrarios de líneas.

Un import no debe iniciar red, escribir archivos o ejecutar la aplicación.
Comprobar dependencias opcionales sólo cuando el contrato prometa imports sin ellas.
Una revisión AST no demuestra ejecución correcta ni ausencia de efectos en imports.

## Entorno, arranque y distribución

Declarar qué se soporta: checkout, paquete instalado o ambos. Si se promete un artefacto,
construirlo e instalarlo en un entorno temporal fuera del checkout y probar su interfaz.
Si sólo se entrega un script, no inventar un wheel.

Verificar perfiles core y opcionales sólo cuando existan garantías para ellos.
Distinguir omisión prevista de dependencia ausente accidental. Documentar qué falta.
No sincronizar entornos ni ejecutar instalaciones sin autorización.

## Datos y cálculos

Definir población, filtros, ausentes, denominador, unidades, redondeo y resultados vacíos
según el problema real; no asumir convenciones estadísticas universales.
Probar límites e invariancia de la entrada cuando el contrato prometa no mutarla.

Centralizar nombres externos repetidos cuando representan un contrato estable,
sin catalogar columnas o categorías que nadie usa. Conservar claves literales de
TypedDict si el verificador ya las comprueba. Elegir Enum, Literal o strings según
el contrato, no por una regla universal.

## Documentación de API

Añadir documentación generada sólo si hay audiencia y alcance acordados.
Reutilizar la herramienta existente, mantener una fuente de verdad y comprobar
el build cuando cambie la API o documentación publicada. No incorporar un generador
ni activar descargas externas para cumplir esta referencia.
