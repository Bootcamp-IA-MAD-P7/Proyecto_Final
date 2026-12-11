# Proposal

## Why

Dos defectos de la API afectan a quien la integra, como la plataforma de CoTeach en Odoo (issue #189):

1. Si PostgreSQL deja de responder con la API en marcha, `/v1` devuelve `500 internal_error` con `retryable: false`. Un cliente que siga el contrato abandona por un reinicio pasajero de la base de datos.
2. Todo error lleva un `request_id` para soporte, pero el servicio no lo escribe en sus registros, así que no sirve para buscar qué pasó.

## What Changes

- Con la base de datos caída, las rutas de `/v1` responden `503 service_unavailable` con `retryable: true`, el error transitorio que ya define el contrato.
- La API registra cada error 5xx con su `request_id`, la ruta, el código y el tipo y lugar del fallo, sin el mensaje de la excepción, que puede llevar nombres o contenido de las clases.
- La guía de integración deja de pedir que se repita un `500` y explica cómo buscar un error por su `request_id`. El cliente de ejemplo ya no repite los `500`.

## Capabilities

### New Capabilities

<!-- Ninguna. -->

### Modified Capabilities

- `service-operation`: la API distingue la caída de la base de datos de un fallo inesperado y sus errores 5xx se encuentran en los registros por el `request_id`.

## Impact

- Código: `backend/app/api/errors.py`, `backend/app/db/engine.py`, `backend/app/logs.py`, `backend/app/main.py` y `backend/scripts/integration-client.py`, con sus tests.
- Contrato: [API de CoTeach AI](../../../docs/CONTRACTS/coteach-ai-api.md) y [guía de integración](../../../docs/CONTRACTS/coteach-integration.md), solo aclaraciones. No cambian rutas, campos ni códigos: sigue en 0.3.0 y `openapi.json` no cambia.
- Documentación: `docs/OPERATIONS.md` y `docs/ARCHITECTURE.md` (registros de la API).
- ADR: no requiere ADR nuevo.
- Requisito: RNF-01. Issue: #189, historia suelta.
