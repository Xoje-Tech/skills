# Renderer `server` (HTML generado en el backend)

Con `@storybook/server-*`, Storybook no renderiza: pide HTML a un endpoint del backend por
cada story y lo muestra. El componente es la plantilla o el macro del backend.

- Componente nuevo ⇒ la plantilla o el macro compartido (por ejemplo un macro Jinja) más su
  story en el formato que ya usa el proyecto (`*.stories.js` o `*.stories.json`).
- La story envía `parameters.server.id` y sus `args`; el backend arma el HTML con la misma
  plantilla que usa la app. Si el proyecto tiene un registro o contrato de stories del lado
  del servidor, cada control nuevo (nombre, opciones, límites) se declara en los dos lados y
  el backend rechaza los argumentos que no conoce.
- Usar los helpers compartidos de las stories para declarar controles, no `argTypes` a mano.
- Los datos de las stories son sintéticos; nunca datos reales ni secretos.
- CSS y assets se sirven desde los mismos archivos estáticos que la app (`staticDirs`), no
  copias.
- Comportamiento ⇒ test del endpoint o de la plantilla en el lenguaje del backend, más el
  test de las stories si el proyecto lo tiene.
- Verificar además que el endpoint de stories sólo existe en desarrollo o en el build
  estático, nunca expuesto en producción.
