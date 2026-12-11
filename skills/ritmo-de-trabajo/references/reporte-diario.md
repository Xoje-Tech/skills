# Plantilla de reporte diario

Se presenta en el chat y se guarda en `<RITMO_VAULT>/machine/agent-logs/daily/<YYYY-MM-DD>.md`
(fecha del día que se reporta). Cada línea enlaza su issue o PR.

```markdown
# Reporte diario <YYYY-MM-DD>

## Terminado
- <repo>#<pr> <título> — mergeado por <orquestador|humano>, nivel <bajo|medio|alto>

## Esperando revisión (cola: <n>/5)
- <repo>#<pr> <título> — nivel <medio|alto>, listo desde <hora>

## Trabado
- <repo>#<issue> <título> — <motivo>, <qué lo destraba>

## Carril de dudas
- Técnicas decididas: <repo>#<issue> <duda> → <decisión>
- De producto (`duda-producto`) para la sesión de definir: <repo>#<issue> <pregunta>

## Lanzamientos forzados
- <repo>#<issue> o <repo> (mantenimiento, sin issue) — <motivo del --forzar> (o "ninguno")

## Plan de mañana
| Issue | Nivel de merge | Estimación |
| --- | --- | --- |
| <repo>#<issue> <título> | <bajo|medio|alto> | <h> |
```
