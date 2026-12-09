# Proposal

## Why

En una clase real 1–1, la atribución de hablantes sale muy troceada: casi la mitad de los turnos de pyannote duran menos de 1 s y la transcripción acaba con cientos de segmentos de menos de 1 s, muchos de una sola palabra, y frases partidas entre dos voces que no corresponden a la conversación real (issue #174). Eso empeora la lectura de la transcripción y el análisis pedagógico que se apoya en ella (RF-02).

## What Changes

- Al combinar frases y turnos, un tramo de otra voz de menos de 1 s dentro de una frase del reconocimiento se absorbe en la voz vecina; la frase solo se divide si la otra persona habla al menos 1 s.
- En una clase de dos participantes, el diarizador recibe el número exacto de hablantes (2) en lugar de un máximo. Con más participantes se mantiene el máximo, para no inventar la voz de un participante en silencio.
- Tests de regresión de ambos comportamientos.

## Capabilities

### New Capabilities

<!-- Ninguna: el cambio ajusta el comportamiento de una capacidad existente. -->

### Modified Capabilities

- `diarized-transcription`: la división de una frase entre voces exige que la otra voz hable al menos 1 s, y una clase de dos participantes se diariza con dos voces exactas.

## Impact

- Código: `backend/app/inference/speakers.py` (absorción de tramos cortos) y `backend/app/inference/diarization.py` (número exacto de hablantes con dos participantes).
- Tests: `backend/tests/test_assign_speakers.py` y `backend/tests/test_diarization.py`.
- Contrato: sin cambios en `docs/CONTRACTS/coteach-ai-api.md`; la transcripción mantiene su forma.
- ADR: no requiere ADR nuevo.
- Requisito: RF-02.
- Issue: #174.
