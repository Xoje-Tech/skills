---
name: glitchtip-self-hosting
description: Despliega, configura, actualiza y opera una instancia self-hosted de GlitchTip (receptor de errores compatible con Sentry) con Docker Compose y PostgreSQL. Úsala al preparar o revisar el compose y las variables de entorno de GlitchTip, al dimensionar su servidor, al fijar retención, al pasar de 6.x a 7.x o al diagnosticar una instancia propia; no cubre instrumentar una aplicación con el SDK de Sentry ni el servicio gestionado app.glitchtip.com.
---

# GlitchTip self-hosted

Fuente: documentación oficial (<https://glitchtip.com/documentation/install>) y notas de la
release 7.0 (<https://glitchtip.com/blog/2026-11-09-glitchtip-7-0-release>), consultadas el
2026-12-08. Ante cualquier diferencia, la versión instalada manda: leer sus release notes.

## Reglas

- **Fijar la versión mayor y el digest de la imagen.** Las mayores salen aproximadamente una
  vez al año y rompen compatibilidad. Nunca `latest`.
- **La guía de instalación oficial va atrasada respecto de 7.0.** Su `compose.sample.yml`
  usa `glitchtip/glitchtip:6`, `SERVER_ROLE: all_in_one` y dice PostgreSQL 14+. En 7.0,
  `SERVER_ROLE` y `GLITCHTIP_EMBED_WORKER` no hacen nada y PostgreSQL mínimo es **15**.
  Si una regla de la guía choca con las notas de 7.0, ganan las notas.
- **Secretos fuera del repo:** `SECRET_KEY`, la contraseña de PostgreSQL, `EMAIL_URL` con
  credenciales y cualquier clave de almacenamiento se inyectan en el despliegue.
  El ejemplo oficial usa `POSTGRES_HOST_AUTH_METHOD: trust`: reemplazarlo por contraseña.
- **PostgreSQL necesita `max_locks_per_transaction = 512`.** Las tablas están particionadas;
  sin esto la ingesta falla con `out of shared memory` cuando se solapan consultas.
- **Backup de la base antes de cualquier actualización.** Las migraciones corren solas al
  arrancar (salvo `SKIP_INIT=true`).
- **Retención con los nombres nuevos.** Un nombre viejo se ignora en 7.0 y vuelve a
  90 días: lo más antiguo se **borra**.
- **No exponer más de lo necesario:** registro abierto, Django Admin, OpenAPI, MCP y la API
  de observabilidad se deciden explícitamente ([configuración](references/configuracion.md)).

## Topología mínima

| Pieza | Para qué | Nota |
| --- | --- | --- |
| `glitchtip/glitchtip:<mayor>` | Web, ingesta y tareas | Puerto 8000. En 7.0 `SERVER_ROLE` ya no existe; que todo corra en un único proceso está `[sin verificar]` en la doc oficial |
| PostgreSQL 15+ | Datos, y también cola, caché y sesiones si no hay Valkey | `-c max_locks_per_transaction=512` |
| Valkey 7+ | Cola y caché más rápidas | Opcional: `VALKEY_URL: ""` lo desactiva |
| Volumen `uploads` | Sourcemaps y archivos | Montado en `/code/uploads` |
| Proxy con TLS | HTTPS delante del puerto 8000 | Con buffering de requests (nginx o similar) |

Recursos según la guía oficial: 512 MB de RAM recomendados, 256 MB mínimo en un solo
proceso; x86 o arm64. Disco orientativo: unos 30 GB por millón de eventos al mes. Para
256–512 MB: sin Valkey, `GLITCHTIP_ENABLE_LOGS: "False"` y `GLITCHTIP_ENABLE_UPTIME: "False"`.

## Procedimientos

- **Instalar:** partir del `compose.sample.yml` oficial
  (<https://glitchtip.com/assets/compose.sample.yml>), aplicar las reglas de arriba y las
  variables requeridas ([configuración](references/configuracion.md)), levantar y crear el
  primer usuario. Después, cerrar el registro (`ENABLE_USER_REGISTRATION=False`).
- **Actualizar dentro de la misma mayor:** backup, `docker compose pull`, reiniciar.
- **Pasar de 6.x a 7.x:** seguir [actualizar](references/actualizar.md) en orden.
- **Diagnosticar:** `LOG_LEVEL=INFO` (o `DEBUG`) de forma temporal; `out of shared memory`
  apunta a `max_locks_per_transaction`; logins que comparten límite de intentos detrás de
  un proxy apuntan a `TRUSTED_PROXIES`.

## Reporte

Versión e imagen fijadas (tag y digest), versión de PostgreSQL, variables cambiadas (sin
valores secretos), retención efectiva, qué se dejó expuesto y dónde quedó el backup.
