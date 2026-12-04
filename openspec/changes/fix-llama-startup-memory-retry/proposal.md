# Proposal

## Why

Si el sistema mata llama-server por falta de memoria mientras carga Qwen3-8B, `LlamaCppServer` lanza `RuntimeError("llama.cpp server stopped before becoming ready")` y `PedagogicalAnalyzer.load()` lo convierte en `processing_failed` sin reintento. Es un fallo transitorio del entorno que debería reintentarse como cuando llama-server cae durante una respuesta (issue #156, épica E6 #8, RF-03, RNF-05).

## What Changes

- `LlamaCppServer` distingue, cuando llama-server termina antes de estar listo, una parada por señal del sistema (por ejemplo, el `SIGKILL` del OOM killer) o un fallo al reservar memoria de una salida por error propio de llama.cpp.
- `PedagogicalAnalyzer.load()` trata esa parada como `processing_unavailable` reintentable, de modo que el trabajo pasa a `retry_wait`.
- Un GGUF ausente o incompatible, o un puerto ocupado, siguen siendo fallos permanentes (`processing_failed`).
- Tests de regresión con un proceso simulado.

## Capabilities

### New Capabilities

<!-- Ninguna. -->

### Modified Capabilities

- `pedagogical-analysis`: el fallo seguro del análisis trata la caída de llama-server por memoria al arrancar como indisponibilidad transitoria.

## Impact

- Código: `backend/app/inference/llama_runtime.py` (`_startup_error`) y `backend/app/inference/pedagogical.py` (`load`).
- Documentación: la política de errores de `docs/evaluation/pedagogical-analysis-worker.md`.
- Tests: `backend/tests/test_llama_runtime.py` y `backend/tests/test_pedagogical_analyzer.py`.
- Contrato: sin cambios; se usa `processing_unavailable`, ya reintentable en `docs/CONTRACTS/coteach-ai-api.md`.
- ADR: ninguno nuevo; sigue ADR-0002 (trabajos durables con reintentos).
- Requisitos: RF-03, RNF-05.
- Issue: #156 (épica E6 #8).
