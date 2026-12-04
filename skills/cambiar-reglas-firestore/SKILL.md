---
name: cambiar-reglas-firestore
description: Cambia reglas de seguridad de Firestore con test que falla primero, regla mínima y auditoría adversarial. Úsala al tocar firestore.rules, roles, acceso por propietario o validación de escrituras, o cuando un flujo de datos depende de una regla que todavía no existe. No sirve para proyectos sin Firestore.
---

# Cambiar reglas de Firestore

Cuando la app habla directo con Firestore, las reglas son el backend: un error es una fuga de
datos o una escalada de permisos.

## Reglas

- Nunca cambiar `firestore.rules` sin un test de reglas que falle primero, contra el emulador.
- Nunca borrar, saltear ni debilitar un test existente.
- Cargar la skill oficial `firestore-rules-creation` antes de escribir la regla y
  `firebase-security-rules-auditor` antes de darla por terminada, si el proyecto las tiene.
- Timestamps de escritura con `serverTimestamp()`; la regla los compara con `request.time`.
- Un cambio que **amplía** autorización no está terminado hasta que alguien distinto del autor
  lo verificó.

## Casos obligatorios

| Cambio | Tests requeridos |
| --- | --- |
| Nuevo `allow`, rol, propietario o ruta | Denegación para cada uno de los otros roles, más verificación independiente |
| Campo nuevo o cambiado | `hasOnly` y tipo, tanto en `create` como en `update` |
| Campo inmutable o de permisos | Rechazo al cambiarlo en `update` |
| Campo timestamp | Rechazo de un `Date` generado en el cliente |

## Pasos

1. Leer las reglas, el modelo de dominio y los tests de reglas que correspondan.
2. Agregar casos de permitir y denegar. Correr los tests de reglas y confirmar que los nuevos
   fallan **por el motivo esperado**.
3. Escribir la regla mínima, con funciones validadoras compartidas por `create` y `update`.
4. Correr los tests hasta que todo pase.
5. Atacar la regla: escalada, bypass de rol, deriva entre `create` y `update`, `hasOnly`,
   tamaño y agotamiento. Cada agujero se convierte en un test que falla y después se corrige.
6. Si cambió el contrato, actualizar `AGENTS.md` o el modelo de dominio.

## Reporte

El cambio de la regla en prosa, la evidencia de rojo y verde (nombres de casos y totales), los
ataques probados y si la verificación independiente sigue pendiente.
