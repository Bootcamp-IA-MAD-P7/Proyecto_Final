# Design

## Context

- `submit_class` (`backend/app/api/routes.py`) mueve el audio al almacenamiento privado y después llama a `create_class`, que guarda clase, audio y trabajo en una transacción. Ante cualquier excepción borra el audio.
- Casi siempre es correcto: un fallo anterior a la confirmación deshace la transacción. La excepción es la propia confirmación: si la conexión se pierde mientras se espera su respuesta, PostgreSQL puede haberla aplicado.
- El mantenimiento ya borra los archivos sin clase con más de una hora (`ORPHAN_GRACE`).

## Goals / Non-Goals

**Goals:**

- Que ninguna clase guardada pierda su audio por un error al confirmar.
- Que repetir el envío con la misma clave termine en una clase que se puede procesar.

**Non-Goals:**

- Reparar clases que ya hubieran quedado sin audio. No consta ninguna; se envían de nuevo con otra clave.
- Evitar una clase duplicada al repetir un envío sin `Idempotency-Key`. Para eso existe la clave.
- Los límites de tiempo de una base que se cuelga (#194). Si uno salta al confirmar, este cambio también lo cubre.

## Decisions

### Señalar solo la confirmación dudosa

- **Decisión:** `PostgresJobStore.create_class` confirma de forma explícita y, si falla la confirmación, lanza `ClassNotConfirmedError`, declarado en la interfaz `JobStore`. La ruta conserva entonces el audio y responde `503 service_unavailable`, con esa excepción como causa en los registros. Cualquier otra excepción sigue borrando el audio. La conexión que falló se descarta: si siguiera abierta, conservaría la transacción y el bloqueo de la clave.
- **Rationale:** solo el almacén sabe en qué punto falló. Ante la duda se conserva el archivo: sobrar un archivo se corrige solo y que falte no.
- **Alternativa descartada:** conservar el audio ante cualquier error de conexión. Dejaría audios de clases que seguro no existen cada vez que la base esté caída.
- **Alternativa descartada:** consultar la base tras el fallo para decidir. Lo normal es que siga caída, y una confirmación aún en curso daría una respuesta equivocada.

### Reutilizar la repetición y la limpieza que ya existen

- Si la clase se guardó, la repetición con la misma clave la encuentra, con su audio. Si no se guardó, la repetición crea una nueva con su propio audio, y el mantenimiento borra el primero.
- Si la primera transacción sigue confirmándose, la clave única hace esperar a la segunda y la resuelve como repetición.

## Risks / Trade-offs

- **[Audio sin clase durante un tiempo]** → Hasta el primer ciclo de mantenimiento pasada una hora, como en cualquier carga interrumpida. La demo pública no tiene mantenimiento (ADR-0007): allí lo borra `make demo-reset`.
- **[Difícil de provocar de verdad]** → Los tests simulan la pérdida después de que PostgreSQL confirme y antes de que llegue su respuesta, y también antes de confirmar.

## Migration Plan

- Sin migración ni variables nuevas. Se aplica al desplegar la versión.

## Open Questions

- Ninguna.
