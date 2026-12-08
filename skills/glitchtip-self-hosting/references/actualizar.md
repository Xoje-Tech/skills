# Actualizar GlitchTip de 6.x a 7.x

Fuente: <https://glitchtip.com/blog/2026-11-09-glitchtip-7-0-release>. Seguir en orden;
cada paso se hace todavía sobre 6.x salvo el último.

1. **Backup de la base de datos** y comprobar que se puede restaurar.
2. **Si la versión es anterior a 6.0.9,** subir primero a 6.2.6 y dejar que migre. Si no,
   se pierden los eventos existentes.
3. **PostgreSQL a 15 o superior,** todavía en 6.x. La vía recomendada es `pg_dump` y
   restaurar en el servidor nuevo.
4. **Renombrar variables.** 7.0 ignora los nombres viejos y usa el valor por defecto
   (retención de 90 días: lo más antiguo se borra). 6.2.6 ya lee los nombres nuevos.

   | Nombre viejo | Nombre nuevo |
   | --- | --- |
   | `GLITCHTIP_MAX_EVENT_LIFE_DAYS` | `GLITCHTIP_RETENTION_DAYS` |
   | `GLITCHTIP_MAX_TRANSACTION_EVENT_LIFE_DAYS` | `GLITCHTIP_TRANSACTION_RETENTION_DAYS` |
   | `GLITCHTIP_MAX_UPTIME_CHECK_LIFE_DAYS` | `GLITCHTIP_UPTIME_RETENTION_DAYS` |
   | `GLITCHTIP_MAX_FILE_LIFE_DAYS` | `GLITCHTIP_FILE_RETENTION_DAYS` |
   | `GLITCHTIP_LOGS_COLD_DAYS` | `GLITCHTIP_LOG_RETENTION_DAYS` |
   | `GLITCHTIP_EVENTS_HOT_DAYS` | `GLITCHTIP_EVENT_HOT_DAYS` |
   | `GLITCHTIP_LOGS_HOT_DAYS` | `GLITCHTIP_LOG_HOT_DAYS` |
   | `ENABLE_OPEN_USER_REGISTRATION` | `ENABLE_ORGANIZATION_CREATION` |

   Con `ENABLE_OPEN_USER_REGISTRATION` definido, copiar su valor a
   `ENABLE_ORGANIZATION_CREATION` y quitar el viejo: en 6.x el viejo ganaba, en 7.0 se ignora.
5. **Revisar el resto de cambios de 7.0:**
   - Quitar `SERVER_ROLE`, `GLITCHTIP_EMBED_WORKER`, `IS_WORKER`, `USE_ASYNC_SERVER`,
     `DATABASE_CONN_MAX_AGE` y `GLITCHTIP_RUST_INGEST`: ya no hacen nada.
   - `TRUSTED_PROXIES` pasa de `*` a `private`: declarar los rangos del proxy si no son privados.
   - Sin uWSGI: si se sobrescribe el comando de arranque, volver al de la imagen (`bin/start.sh`).
   - Sin reinicios por memoria: dimensionar el contenedor para picos o usar
     `GRANIAN_WORKERS_LIFETIME`.
   - Los slugs de organización formados solo por dígitos se renombran con sufijo `-N`, sin
     redirección: actualizar enlaces y DSN que los usen.
   - Los tokens de API con permisos por encima del rol de su dueño dejan de funcionar.
6. **Subir la imagen a 7.x** (tag mayor y digest), `docker compose pull`, reiniciar y revisar
   los logs del arranque: avisos de variables ignoradas y migraciones.
