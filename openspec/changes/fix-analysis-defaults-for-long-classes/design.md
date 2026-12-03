# Design

## Context

`Settings` (`backend/app/settings.py`) fija por defecto `analysis_context_tokens=4096`, `analysis_max_tokens=1024` y `analysis_request_timeout_seconds=600`. El worker (`backend/app/inference/build.py`) y `make measure-stages` leen esos valores. En el ensayo de #121 (ARCHITECTURE §7), con 8192 / 4096 / 3600 s fijados en `backend/.env`, las tres clases reales y el debate terminaron sin fallos ni reintentos, con respuestas de hasta unos 900 tokens, de 2 a 5 minutos cada una, y un pico del worker de 6,9 GiB de los 8 GB de Docker. Ver `proposal.md` para la motivación.

## Goals / Non-Goals

**Goals:**

- Que la configuración por defecto sea la medida en el ensayo.
- Que la documentación deje de pedir esos valores como ajuste manual.

**Non-Goals:**

- Cambiar la fragmentación, el esquema `pedagogical-analysis-v3` o la clasificación de errores (#135).
- Cambiar la configuración de la evaluación de candidatos (`backend/app/evaluation/`), que tiene la suya.
- Escribir la guía de operación (#122).

## Decisions

### Adoptar los valores del ensayo como valores por defecto

- **Decisión:** `ANALYSIS_CONTEXT_TOKENS=8192`, `ANALYSIS_MAX_TOKENS=4096`, `ANALYSIS_REQUEST_TIMEOUT_SECONDS=3600`; `ANALYSIS_CONTEXT_OVERHEAD_TOKENS` sigue en 512.
- **Rationale:** son los únicos valores probados con clases reales en el equipo de referencia; dejan margen de más de cuatro veces sobre la respuesta más larga medida (unos 900 tokens) y de seis veces sobre la más lenta (unos 5 min). Con 8192 de contexto quedan 3584 tokens para cada fragmento de transcripción.
- **Alternativa considerada: valores intermedios (p. ej. 2048 tokens y 1200 s).** No están medidos y el margen frente a respuestas en bucle sería menor; se descartan.
- **Alternativa considerada: dejar los valores y documentar el ajuste.** Es el estado actual y el motivo del bug: una instalación nueva falla con clases reales.

## Risks / Trade-offs

- **[Más memoria con 8192 de contexto]** → Medido: pico de 6,9 GiB de 8 GB. Una máquina con menos memoria para Docker puede bajar el contexto en `backend/.env`; la guía de operación (#122) lo explica.
- **[Una respuesta atascada tarda hasta una hora en fallar]** → Aceptado: el esquema acotado evita los bucles que agotaban tokens, y un fallo tardío es preferible a cortar clases válidas.
- **[Solo 4 grabaciones largas probadas]** → Se registra en la guía de operación (#122), fuera de este cambio.

## Migration Plan

- Sin migración de datos. Las instalaciones que ya fijan estos valores en `backend/.env` no cambian; las que fijaban los antiguos deben quitarlos o actualizarlos.

## Open Questions

<!-- Ninguna. -->
