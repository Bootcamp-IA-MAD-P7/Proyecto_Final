# Design

## Context

<!-- Current state and constraints that shape the approach. See proposal.md for motivation - don't restate it -->

`assign_speakers` (`backend/app/inference/speakers.py`) combina frases ASR (`Phrase`) y turnos de diarización (`Turn`) en un `Transcript` del contrato. Hoy ordena las piezas por tiempo y rechaza cualquier solape con `ValueError`, lo que `StagedPipeline` convierte en fallo de procesamiento. El contrato y la spec de `diarized-transcription` exigen segmentos ordenados y no solapados en el resultado; la entrada ASR real puede violar esa premisa. Ver `proposal.md` para la motivación.

## Goals / Non-Goals

**Goals:**

- Reconciliar solapes temporales entre frases/piezas en la combinación, preservando todo el texto.
- Mantener el invariante de salida: segmentos ordenados, sin solape y con `end_ms > start_ms`.
- Mantener el comportamiento actual cuando no hay solapes.

**Non-Goals:**

- Cambiar el contrato ni la versión de `docs/CONTRACTS/coteach-ai-api.md`.
- Modificar los adaptadores ASR/diarización ni su formato de salida más allá de lo necesario; la protección queda en la combinación compartida.
- Marcar solapamientos en el modelo (descartado para el MVP, ver contrato).
- Reintentar desde una etapa intermedia ni cambiar la política de errores del pipeline.

## Decisions

### Reconciliación por barrido lineal en `assign_speakers`

- **Decisión:** tras construir y ordenar las piezas por `(start_ms, end_ms)`, aplicar un barrido lineal que garantice que ninguna pieza empiece antes de que termine la anterior. Si el solape deja tiempo válido (`prev.end_ms < piece.end_ms`), se ajusta el inicio de la pieza a `prev.end_ms`. Si la pieza queda totalmente cubierta en tiempo, se fusiona su texto en la pieza anterior y se conserva el fin máximo para no perder contenido; la comparación siguiente se hace contra la pieza fusionada, evitando solapes en cascada.
- **Rationale:** corrige el problema en el punto compartido por E3/E4, independientemente del transcriptor. Preserva texto y mantiene el invariante del contrato con un ajuste temporal mínimo.
- **Alternativa considerada: clamplear en el adaptador ASR.** Se descarta como única defensa porque solo protege faster-whisper; otros productores de `Phrase` podrían volver a disparar el fallo. Puede seguir haciéndose como endurecimiento local, pero no sustituye la reconciliación en la combinación.
- **Alternativa considerada: rechazar y limpiar en transcripción antes de `Phrase`.** No evita el problema si el solape aparece por otra vía y obliga a duplicar lógica de normalización fuera del punto donde ya se valida el invariante de salida.

### Fusión de texto al colapsar el intervalo

- **Decisión:** cuando una pieza solapada no tiene intervalo temporal restante tras el ajuste, su texto se concatena a la pieza anterior. La atribución de voz se mantiene la de la pieza anterior, que es la que ocupa ese intervalo en el resultado.
- **Rationale:** el contrato prioriza segmentos no solapados y no perder texto; no hay intervalo libre donde ubicar un segmento separado. Es un caso raro provocado por solape completo de ASR.
- **Trade-off:** el tiempo original de la pieza fusionada se pierde como segmento independiente, pero el texto se conserva.

## Risks / Trade-offs

- **[Ajuste de tiempos en solapes parciales]** → El inicio de la pieza posterior se desplaza al fin de la anterior; se mantiene el texto y el orden. Es preferible a fallar el trabajo completo.
- **[Fusión con voz distinta en solape total]** → El texto se atribuye a la voz de la pieza que ya cubre el intervalo. Mitigación: cubrir con test el caso de solape completo y documentar que el solape viene de ASR, no de diarización simultánea.
- **[Regresión en casos no solapados]** → La reconciliación solo actúa cuando `start_ms < prev.end_ms`; los tests existentes de asignación deben seguir pasando sin cambios de comportamiento.

## Migration Plan

- Sin migración de datos ni despliegue especial: el cambio está en el worker de inferencia. Los trabajos afectados antes fallaban con `processing_failed`; tras el cambio podrán completar el procesamiento.

## Open Questions

<!-- Ninguna: la estrategia de reconciliación queda fijada en este diseño. -->
