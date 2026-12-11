# Design

## Context

- `make_engine` (`backend/app/db/engine.py`) crea el *pool* de la API, del worker y del mantenimiento, con `pool_pre_ping` y `connect_timeout` de 3 segundos. Ningún límite cubre una conexión ya abierta, tampoco su comprobación previa.
- `is_database_unavailable` ya convierte un `OperationalError` en `503`, así que basta con que la espera termine con ese error.
- Prueba previa con un PostgreSQL 17 propio y `docker pause`, con la versión fijada de psycopg (3.3.9):

| Configuración | Consulta en una conexión abierta con la base en pausa |
|---|---|
| *Keepalives* y `tcp_user_timeout` de 4 s | Sin respuesta a los 25 s |
| Límite de espera de 5 s en el cliente | `OperationalError` a los 5 s; al quitar la pausa, la siguiente consulta funciona |

## Goals / Non-Goals

**Goals:**

- `503` con `retryable: true` en un tiempo acotado en `/v1` y en `/ready` si la base deja de contestar.
- Recuperarse sin reiniciar la API.

**Non-Goals:**

- Limitar las esperas del worker y del mantenimiento: ningún cliente espera su respuesta y sus operaciones pueden durar más.
- Reintentar dentro de la API: repite el cliente.

## Decisions

### Limitar la espera en el cliente

- **Decisión:** la API usa una subclase de `psycopg.Connection` que pasa un `timeout` a `wait`, el método por el que pasan las consultas, el `commit`, el `rollback` y la comprobación previa. Si vence, cierra la conexión y deja salir el `OperationalError`. SQLAlchemy descarta la conexión y el manejo de errores actual responde `503`.
- **Rationale:** cubre cualquier causa, porque mira si llega la respuesta y no el estado de la red. Cerrar la conexión es obligado: una respuesta tardía no debe llegar a otra petición.
- **Alternativa descartada: *keepalives* y `tcp_user_timeout`**, lo que sugería la issue. No detectan un contenedor en pausa ni un proceso colgado, porque el sistema operativo sigue confirmando los paquetes.
- **Alternativa descartada: `statement_timeout`.** Lo aplica el servidor, que es quien no contesta.

### Diez segundos, solo en la API

- **Decisión:** `make_engine` recibe el límite como parámetro opcional y `create_app` lo fija en 10 segundos, como constante y no como variable de entorno. Sin el parámetro, el comportamiento es el actual.
- **Rationale:** las consultas de la API son lecturas por clave y escrituras de una clase; 10 segundos dejan margen con el equipo ocupado por la inferencia. Si la conexión colgada se detecta en la comprobación previa, se suman los 3 segundos del intento de conexión nueva: unos 13 en total.

## Risks / Trade-offs

- **[Una consulta legítima de más de 10 segundos recibe 503]** → No se espera ninguna en la API. El registro del `503` indica el tipo y el lugar, así que se vería.
- **[El límite vence al confirmar]** → La operación pudo guardarse, igual que cuando la conexión se pierde. Al crear una clase, eso puede dejarla sin audio: es el defecto de #195, que se corrige aparte.
- **[Muchas peticiones a la vez con la base colgada]** → Las que esperan una conexión libre del *pool* tienen además su límite actual de 30 segundos, que también acaba en `503`. Al vencer la primera comprobación se descartan las demás conexiones abiertas y una petición suelta falla en unos 3 segundos; en una ráfaga mayor que el *pool*, los `503` llegan escalonados dentro de ese límite.
- **[La consulta puede seguir en el servidor]** → Si vuelve, PostgreSQL la termina al ver la conexión cerrada y deshace lo que no estuviera confirmado.

## Migration Plan

- Sin migración ni variables nuevas. Se aplica al desplegar la versión.

## Open Questions

- Ninguna.
