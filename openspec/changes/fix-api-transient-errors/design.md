# Design

## Context

- `install_error_handling` (`backend/app/api/errors.py`) convierte toda excepción no prevista en `500 internal_error`. El `503` solo sale cuando la API arrancó sin `DATABASE_URL` (`get_store`). `GET /ready` ya distingue la caída con `database_available`.
- Una excepción no prevista se vuelve a lanzar tras responder y uvicorn escribe su traza, con el mensaje. Esa traza no lleva el `request_id`, y el mensaje de un error de SQLAlchemy incluye los parámetros de la consulta, que pueden ser nombres o texto de la clase.
- El worker y el mantenimiento escriben JSON con una lista cerrada de campos (`backend/app/logs.py`). La API no configura sus registros.

## Goals / Non-Goals

**Goals:**

- `503` con `retryable: true` en todas las rutas de `/v1` si la base de datos no está disponible.
- Encontrar cualquier error 5xx por su `request_id`, sin datos de las clases.

**Non-Goals:**

- Reintentar dentro de la API: repite el cliente.
- Añadir la cabecera `Retry-After`. No está en el contrato y la API no sabe cuánto durará la caída; la guía ya pide esperas cada vez mayores.
- Registrar los 4xx: su código ya dice al cliente qué corregir.
- Pasar a JSON los registros de acceso de uvicorn.

## Decisions

### Clasificar la caída en un único sitio

- **Decisión:** `app/db/engine.py` ofrece una función que dice si una excepción significa que la base de datos no está disponible: `OperationalError` e `InterfaceError` de SQLAlchemy, una conexión invalidada (`connection_invalidated`) y el tiempo agotado al esperar una conexión libre. El middleware que asigna el `request_id` captura lo que ninguna ruta trató y responde `503` o `500` según esa función.
- **Rationale:** cubre todas las rutas, presentes y futuras, sin tocar el `JobStore` ni cada ruta. Un error de integridad o de programación sigue siendo `500`.
- **Alternativa descartada:** comprobar la base antes de cada petición. Añade una consulta a todas y no cubre una caída a mitad.

### Registrar los 5xx con una lista cerrada de campos

- **Decisión:** cada respuesta 5xx escribe una línea JSON con el formato del worker: `request_id`, método, plantilla de la ruta (`/v1/jobs/{job_id}`, no la URL recibida), estado, código, tipo de la excepción y las líneas de código por las que pasó, sin su mensaje. El `500` va con nivel `error` y el `503` con `warning`.
- La excepción capturada ya no llega a uvicorn, así que su traza con el mensaje deja de escribirse.
- La API configura estos registros al arrancar el servidor, no al importar la aplicación, para no cambiar los de los tests ni los de `openapi_export`.
- **Alternativa descartada:** añadir solo el `request_id` a la traza actual. Mantendría los datos de la clase en los registros.

### El cliente de ejemplo sigue el contrato

- **Decisión:** `integration-client.py` repite solo las conexiones perdidas y los errores con `retryable: true`. Se quita la excepción del `500`, que solo compensaba este defecto.

## Risks / Trade-offs

- **[`OperationalError` abarca más que una caída]** → También incluye bloqueos, falta de espacio o una contraseña incorrecta. Son fallos de la base que `/ready` también da por no disponible o que pueden resolverse repitiendo; el tipo queda en el registro.
- **[La conexión se pierde justo al confirmar]** → La operación pudo guardarse. Repetir es seguro con `Idempotency-Key`, y una corrección repetida recibe 409 `result_version_conflict`, como ya explica la guía. Si ocurre al crear la clase, hoy se borra el audio aunque la clase quedara guardada y su trabajo falla: es un defecto previo y poco probable, fuera de este cambio.
- **[La base se cuelga sin cerrar la conexión]** → Si el equipo de la base se pierde o se pausa, la petición en curso espera en lugar de recibir 503, como antes de este cambio. Necesita límites de tiempo en las conexiones abiertas y queda fuera de este cambio.
- **[Menos detalle para depurar]** → El mensaje de la excepción ya no sale en los registros. Quedan el tipo y las líneas de código; en desarrollo, los tests muestran la excepción completa.

## Migration Plan

- Sin migración ni variables nuevas. Se aplica al desplegar la versión.

## Open Questions

- Ninguna.
