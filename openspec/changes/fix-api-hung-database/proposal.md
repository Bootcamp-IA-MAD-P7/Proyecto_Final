# Proposal

## Why

Si PostgreSQL se cuelga sin cerrar la conexión (equipo perdido, red cortada o contenedor en pausa), las peticiones a `/v1` que usan una conexión ya abierta esperan sin límite: no reciben el `503 service_unavailable` ni dejan nada en los registros (issue #194). `connect_timeout` solo limita las conexiones nuevas.

## What Changes

- La API espera como máximo 10 segundos cada respuesta de la base de datos. Si vence, cierra esa conexión y la petición recibe el `503 service_unavailable` con `retryable: true` que ya define el contrato. `GET /ready` responde 503 por el mismo camino.
- El worker y el mantenimiento no cambian.

## Capabilities

### New Capabilities

<!-- Ninguna. -->

### Modified Capabilities

- `service-operation`: la base de datos que no contesta, aunque la conexión siga abierta, también es un error transitorio y llega en un tiempo acotado.

## Impact

- Código: `backend/app/db/engine.py` y `backend/app/main.py`, con sus tests.
- Contrato: [API de CoTeach AI](../../../docs/CONTRACTS/coteach-ai-api.md), solo una aclaración. No cambian rutas, campos ni códigos: sigue en 0.3.0 y `openapi.json` no cambia.
- ADR: no requiere ADR nuevo. Sin dependencias, variables ni migraciones nuevas.
- Requisito: RNF-01. Issue: #194, historia suelta.
