# Proposal

## Why

Con la configuración por defecto del análisis (`ANALYSIS_CONTEXT_TOKENS=4096`, `ANALYSIS_MAX_TOKENS=1024`, `ANALYSIS_REQUEST_TIMEOUT_SECONDS=600`), el análisis de una clase real de 45–60 minutos puede fallar: una respuesta de Qwen llega al límite de tokens y deja el JSON cortado, o tarda más de 600 s en el equipo de referencia (solo CPU). Fue la causa de buena parte de los análisis fallidos del ensayo de #121 (issue #154, RF-03, RNF-04).

## What Changes

- Subir los valores por defecto del análisis a los del ensayo: contexto de 8192 tokens, hasta 4096 por respuesta y 3600 s de espera por respuesta.
- Reflejarlos en `backend/.env.example`, en ARCHITECTURE (§6 y §7) y en la evaluación del worker de análisis, sin pedir ya que se fijen a mano en `backend/.env`.
- Mantener la validación actual de la reserva de contexto; los nuevos valores la cumplen (4096 + 512 < 8192).

## Capabilities

### New Capabilities

<!-- Ninguna: el cambio ajusta una capacidad existente. -->

### Modified Capabilities

- `pedagogical-analysis`: el análisis de una clase real termina con su repaso con la configuración por defecto del equipo de referencia.

## Impact

- Código: `backend/app/settings.py` (valores por defecto).
- Tests: `backend/tests/test_settings.py`.
- Documentación: `backend/.env.example`, `docs/ARCHITECTURE.md` (§6 y §7), `docs/evaluation/pedagogical-analysis-worker.md`.
- Memoria: el contexto de 8192 cabe en el worker; el ensayo midió un pico de 6,9 GiB de los 8 GB de Docker.
- Contrato y ADR: sin cambios.
- Fuera del alcance: la guía de operación (#122) explica qué ajustar si el análisis falla por estos valores o por picos de memoria.
- Issue: #154.
