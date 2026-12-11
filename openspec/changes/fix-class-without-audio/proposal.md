# Proposal

## Why

Si la conexión con PostgreSQL se pierde justo al confirmar el envío de una clase, la base puede haberla guardado aunque la API reciba un error. La API borra entonces el audio y la clase queda guardada sin él: repetir el envío con la misma `Idempotency-Key` devuelve esa clase, cuyo trabajo falla al procesarse (issue #195). Se ha reproducido sobre PostgreSQL simulando la pérdida tras la confirmación.

## What Changes

- Si la conexión se pierde al confirmar, la API no sabe si la clase se guardó: conserva el audio y responde el error transitorio que ya existe (`503 service_unavailable`, `retryable: true`).
- Repetir el envío con la misma `Idempotency-Key` termina en una única clase con su audio, se hubiera guardado o no la primera vez.
- Si la clase no llegó a guardarse, el mantenimiento elimina ese audio como el de cualquier carga fallida.
- Los demás fallos siguen borrando el audio en el momento.

## Capabilities

### New Capabilities

<!-- Ninguna. -->

### Modified Capabilities

- `class-processing`: una clase guardada conserva su audio aunque se pierda la conexión al confirmarla.
- `audio-retention`: el audio de un envío sin confirmar que no llegó a guardarse se elimina como huérfano.
- `service-operation`: el envío con la base de datos caída distingue si se perdió antes de confirmar o al confirmar.

## Impact

- Código: `backend/app/jobs/store.py`, `backend/app/jobs/postgres.py`, `backend/app/api/routes.py` y `backend/app/api/errors.py` (causa en los registros), con sus tests.
- Contrato: no cambian rutas, campos ni códigos. Sigue en 0.3.0 y `openapi.json` no cambia.
- Documentación: `docs/ARCHITECTURE.md` (recepción de una clase).
- ADR: no requiere ADR nuevo.
- Requisitos: RF-01 y RNF-02. Issue: #195, historia suelta.
