# Design

## Context

<!-- Current state and constraints that shape the approach. See proposal.md for motivation - don't restate it -->

`PedagogicalAnalyzer` (`backend/app/inference/pedagogical.py`) captura `(OSError, TimeoutError, URLError)` en `load()` y `analyze()`. `_is_transient_transport` considera transitorio cualquier error que no sea `HTTPError < 500`, por lo que un `TimeoutError` de petición se mapea a `processing_unavailable`. El timeout por defecto de `post_json` ya es 600 s (`backend/app/inference/llama_runtime.py`). Ver `proposal.md` para la motivación.

## Goals / Non-Goals

**Goals:**

- Distinguir el agotamiento de tiempo de la petición de análisis de la indisponibilidad del modelo/servidor.
- Mantener `processing_unavailable` para fallos de arranque o indisponibilidad real.
- Cubrir el caso con un test de regresión que simule latencia/timeout.

**Non-Goals:**

- Cambiar el contrato ni añadir códigos de `JobErrorCode`.
- Ajustar la política de reintentos del job store.
- Rediseñar la fragmentación o el timeout por defecto más allá de lo necesario para clasificar el error.

## Decisions

### Clasificar timeout de análisis como fallo de procesamiento

- **Decisión:** en `analyze()`, tratar `TimeoutError` (y timeouts de socket envueltos en `URLError`) como fallo de procesamiento distinto de `processing_unavailable`, usando `PROCESSING_FAILED` con un mensaje claro de tiempo agotado y `retryable=False`. En `load()`, mantener el comportamiento actual: un timeout al arrancar el servidor indica indisponibilidad temporal.
- **Rationale:** evita confundir latencia de generación con ausencia del modelo, cumple RF-03 y no requiere cambio de contrato. `retryable=False` evita reintentos costosos sobre el mismo contenido cuando el límite de tiempo ya se agotó.
- **Alternativa considerada: nuevo `JobErrorCode.PROCESSING_TIMEOUT`.** Más expresivo, pero exige cambio de contrato MINOR y actualización de consumidores; el issue pide distinguirlo de no disponible, no obliga a un código nuevo.
- **Alternativa considerada: marcar timeout como `PROCESSING_UNAVAILABLE`.** Se descarta porque es el defecto reportado en #135.

### Detección defensiva de timeout

- **Decisión:** detectar `TimeoutError` directamente y también `URLError` cuyo `reason` sea `TimeoutError`/`socket.timeout`, para cubrir las variantes de `urllib`.
- **Rationale:** la ruta concreta depende de la versión de Python y del tipo de timeout; la clasificación debe ser estable.

## Risks / Trade-offs

- **[Timeout legítimo marcado como no reintentable]** → Evita bucles costosos; si el despliegue necesita más tiempo, el ajuste es de configuración/timeout, no de reintentos automáticos.
- **[Falsos positivos por otros `TimeoutError`]** → Solo se reclasifica en el flujo de análisis; la carga del servidor mantiene la semántica de indisponibilidad.

## Migration Plan

- Sin migración de datos. El cambio solo afecta a la clasificación de error del worker de análisis.

## Open Questions

<!-- Ninguna. -->
