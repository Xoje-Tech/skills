# Configuración de GlitchTip

Variables de entorno de la documentación oficial
(<https://glitchtip.com/documentation/install#configuration>), con los cambios de 7.0.
Lo no listado aquí se consulta en esa página para la versión instalada.

## Requeridas

| Variable | Valor |
| --- | --- |
| `SECRET_KEY` | Cadena aleatoria (por ejemplo `openssl rand -hex 32`). Secreta |
| `DATABASE_URL` | `postgres://usuario:clave@host:5432/base`. Secreta |
| `GLITCHTIP_DOMAIN` | URL pública con esquema: `https://glitchtip.example.com` |
| `DEFAULT_FROM_EMAIL` | Remitente de los emails |
| `EMAIL_URL` | SMTP (`smtp://usuario:clave@host:puerto`, ver django-environ para caracteres especiales) o `consolemail://` para escribir los emails en el log |

## Exposición y acceso

| Variable | Por defecto | Recomendación |
| --- | --- | --- |
| `ENABLE_USER_REGISTRATION` | `True` | `False` después de crear el primer usuario |
| `ENABLE_SOCIAL_APPS_USER_REGISTRATION` | igual que la anterior | `False` si no hay SSO |
| `ENABLE_ORGANIZATION_CREATION` | `False` | Dejar en `False` |
| `ALLOWED_HOSTS` | `*` | Limitar al dominio real |
| `CSRF_TRUSTED_ORIGINS` | — | Requerida si el proxy usa otro dominio |
| `TRUSTED_PROXIES` | `private` (en 7.0; antes `*`) | Rangos del proxy más `private`; `cloudflare,private` detrás de Cloudflare |
| `ENABLE_ADMIN` | `False` | Activar solo para administrar usuarios, y desactivar después |
| `ENABLE_OPENAPI` | `False` | Dejar en `False` |
| `GLITCHTIP_ENABLE_MCP` | `False` | Activar solo con decisión explícita |
| `ENABLE_OBSERVABILITY_API` | `False` | Endpoint de métricas Prometheus |
| `GLITCHTIP_UPTIME_ALLOW_PRIVATE_IPS` | `False` | `True` solo para vigilar servicios internos; el valor por defecto evita SSRF |
| `SECURE_HSTS_SECONDS` | `0` | Distinto de cero solo con TLS estable |

## Funciones opcionales

| Variable | Por defecto | Nota |
| --- | --- | --- |
| `VALKEY_URL` | — | Cadena vacía para usar PostgreSQL como cola y caché |
| `GLITCHTIP_ENABLE_LOGS` | `True` | Ingesta de logs por OTLP |
| `GLITCHTIP_ENABLE_UPTIME` | `True` | Monitores de disponibilidad |
| `GLITCHTIP_ENABLE_DUCKDB` | `False` | Archivo frío en Parquet (S3 o `GLITCHTIP_COLD_STORAGE_DIR`) |
| `LOG_LEVEL` | `WARNING` | `INFO` o `DEBUG` para diagnosticar |
| `GRANIAN_WORKERS` | `1` | Workers web |
| `GRANIAN_WORKERS_LIFETIME` | — | Reinicio periódico de workers (7.0 ya no reinicia por memoria) |
| `VTASKS_CONCURRENCY` / `DATABASE_POOL_MAX_SIZE` | `20` / `20` | Mantener iguales y bajo el límite de conexiones |
| `SKIP_INIT` | `False` | `True` desactiva migraciones automáticas al arrancar |

En 7.0 no hacen nada y dejan un aviso: `SERVER_ROLE`, `GLITCHTIP_EMBED_WORKER`,
`IS_WORKER`, `USE_ASYNC_SERVER`, `DATABASE_CONN_MAX_AGE` y `GLITCHTIP_RUST_INGEST`.

## Retención

| Variable | Por defecto |
| --- | --- |
| `GLITCHTIP_RETENTION_DAYS` | 90 (valor base de todas) |
| `GLITCHTIP_EVENT_RETENTION_DAYS` | `GLITCHTIP_RETENTION_DAYS` |
| `GLITCHTIP_EVENT_HOT_DAYS` | 30 (días en PostgreSQL antes de archivar) |
| `GLITCHTIP_TRANSACTION_RETENTION_DAYS` | `GLITCHTIP_RETENTION_DAYS` |
| `GLITCHTIP_LOG_RETENTION_DAYS` | `GLITCHTIP_RETENTION_DAYS` |
| `GLITCHTIP_LOG_HOT_DAYS` | 7 |
| `GLITCHTIP_UPTIME_RETENTION_DAYS` | `GLITCHTIP_RETENTION_DAYS` |
| `GLITCHTIP_FILE_RETENTION_DAYS` | `GLITCHTIP_RETENTION_DAYS` |
| `GLITCHTIP_RELEASE_RETENTION_DAYS` | 365 |

Menos retención significa menos particiones, menos locks y menos disco.

## PostgreSQL

- Versión 15 o superior para GlitchTip 7.
- `max_locks_per_transaction = 512` (reinicio necesario, unos 24 MB de memoria compartida).
  Subirlo si se baja `max_connections`. Una réplica necesita al menos el mismo valor.
- El resto (`shared_buffers`, `work_mem`, etc.) con un generador como PGTune según RAM y CPU;
  una instancia de poco volumen funciona con los valores por defecto.
- Opcional: un rol de solo lectura y escritura de filas para la web y otro dueño del esquema
  para migraciones y particiones (ver la sección de permisos de la documentación).
