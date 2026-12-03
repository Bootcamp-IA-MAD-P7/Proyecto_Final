# Proposal

## Why

Al procesar audio real, faster-whisper puede devolver frases con intervalos solapados; `assign_speakers` las rechaza con `ValueError` y el trabajo falla con `processing_failed` antes del análisis, impidiendo completar el pipeline de RF-02 (issue #131).

## What Changes

- Hacer que la combinación de frases ASR y turnos de diarización reconcilie solapes temporales entre frases, produciendo segmentos ordenados y no solapados sin perder texto.
- Ajustar la validación actual que rechaza frases solapadas, manteniendo el invariante del resultado: segmentos en orden temporal, sin solaparse y con `end_ms > start_ms`.
- Añadir cobertura de regresión con frases solapadas realistas en la combinación de hablantes.

## Capabilities

### New Capabilities

<!-- Ninguna: el cambio ajusta el comportamiento de una capacidad existente. -->

### Modified Capabilities

- `diarized-transcription`: la combinación de transcripción y diarización tolera frases ASR con solape temporal y sigue produciendo una transcripción con segmentos ordenados, no solapados y sin pérdida de texto.

## Impact

- Código: `backend/app/inference/speakers.py` (reconciliación de solapes), y posiblemente ajustes menores en pruebas relacionadas; el pipeline `backend/app/inference/staged.py` se beneficia sin cambio de contrato.
- Tests: `backend/tests/test_assign_speakers.py` (regresión y actualización del caso que hoy rechaza solapes).
- Documentación/contratos: sin cambios en `docs/CONTRACTS/coteach-ai-api.md` ni en la versión del contrato; el resultado sigue cumpliendo el mismo invariante. Revisar `docs/ARCHITECTURE.md` §4 solo si la descripción de la combinación queda imprecisa.
- ADR: no requiere ADR nuevo.
- Requisito: RF-02.
- Issue: #131.
