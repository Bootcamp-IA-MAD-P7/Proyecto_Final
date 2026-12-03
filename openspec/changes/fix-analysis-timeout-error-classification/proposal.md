# Proposal

## Why

Cuando la generación del análisis pedagógico agota el tiempo de espera de una petición a llama.cpp, `PedagogicalAnalyzer` clasifica el `TimeoutError` como `processing_unavailable`, confundiendo un agotamiento de tiempo con un modelo no disponible (issue #135, RF-03).

## What Changes

- Distinguir el agotamiento de tiempo de la petición de análisis de la indisponibilidad real del modelo o del servidor de inferencia.
- Cuando la generación agota el tiempo, el trabajo falla con un error de procesamiento que represente el agotamiento de tiempo/recursos y un mensaje claro, sin usar `processing_unavailable`.
- Mantener `processing_unavailable` para los casos en que el modelo o la dependencia no está disponible o el servidor no llega a estar listo.
- Añadir cobertura de regresión con un doble que simule latencia/timeout en la petición de análisis.

## Capabilities

### New Capabilities

<!-- Ninguna: el cambio ajusta el comportamiento de una capacidad existente. -->

### Modified Capabilities

- `pedagogical-analysis`: el fallo seguro del análisis distingue el agotamiento de tiempo de generación de la indisponibilidad del modelo.

## Impact

- Código: `backend/app/inference/pedagogical.py` (clasificación de errores en `analyze()`/carga), y posible ajuste menor en `backend/app/inference/llama_runtime.py` solo si hace falta exponer el timeout; el timeout por defecto ya es 600 s.
- Tests: `backend/tests/test_pedagogical_analyzer.py`.
- Contrato: sin cambios en `docs/CONTRACTS/coteach-ai-api.md` ni en la versión del contrato; se usa un código de error de procesamiento ya existente, distinto de `processing_unavailable`.
- ADR: no requiere ADR nuevo.
- Requisito: RF-03.
- Issue: #135.
