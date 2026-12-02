# Proposal

## Why

Bug [#147](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/147), encontrado en el piloto del ensayo de E6 (#121): con una clase real de 56 minutos, el procesamiento falla al unir las frases con los hablantes (`phrases must not overlap in time`). faster-whisper a veces empieza un segmento antes de que acabe el anterior, y el transcriptor solo corregía el solape entre palabras de un mismo segmento. En el worker, cualquier clase real con ese solape acabaría en `failed`, lo que incumple el requisito «Transcripción con marcas temporales» de `diarized-transcription`.

## What Changes

- El transcriptor (`FasterWhisperTranscriber`) ajusta el inicio de cada palabra al final de la anterior también entre segmentos, como ya hacía dentro de uno. Las marcas solo se mueven lo necesario y el texto no cambia.
- La spec añade el escenario de las marcas solapadas del reconocimiento.

## Capabilities

### New Capabilities

- Ninguna.

### Modified Capabilities

- `diarized-transcription`: el requisito «Transcripción con marcas temporales» añade el escenario de las marcas solapadas entre segmentos.

## Impact

- **Requisitos:** RF-02 y RF-04 (transcripción con marcas temporales).
- **Código:** `backend/app/inference/transcription.py` y su test en `backend/tests/test_asr_adapters.py`.
- **Contratos, ADR y web:** sin cambios.
- **Bloquea:** el ensayo de #121, que se repite al mergear.
