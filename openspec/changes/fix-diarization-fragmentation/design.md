# Design

## Context

`assign_speakers` (`backend/app/inference/speakers.py`) da a cada palabra la voz del turno de pyannote con el que más se solapa y parte la frase cada vez que cambia la voz. Con audio real, pyannote devuelve muchos turnos de menos de 1 s (respiraciones, solapes breves, muletillas), y cada uno puede partir una frase en segmentos de una o dos palabras. `PyannoteDiarizer.diarize` pasa el número de participantes como `max_speakers`, de modo que en una clase 1–1 pyannote puede resolver una sola voz o mezclar las dos.

## Goals / Non-Goals

**Goals:**

- Que una frase del reconocimiento no se parta por tramos de otra voz de menos de 1 s.
- Que una clase de dos participantes se diarice con dos voces exactas.
- Mantener el invariante del resultado: segmentos ordenados, sin solaparse y sin perder texto.

**Non-Goals:**

- Cambiar el modelo de diarización, su versión o sus parámetros internos (segmentación, clustering).
- Fusionar frases distintas del reconocimiento entre sí, o reasignar frases enteras entre voces.
- Medir el error de diarización (DER) con una referencia anotada; queda fuera de este cambio.

## Decisions

### Absorber dentro de cada frase los tramos de menos de 1 s

- **Decisión:** después de asignar voz a cada palabra y agrupar las palabras seguidas de la misma voz en tramos, cada tramo de menos de `MIN_PIECE_MS = 1000` se une a su vecino más largo (al anterior si empatan) y toma su voz; los tramos seguidos de la misma voz se vuelven a juntar. Van primero los tramos cortos que tienen al lado uno largo, y entre ellos el más corto, para que dos tramos cortos no sumen una voz que parta la frase. Se repite hasta que no queda ningún tramo corto o la frase tiene uno solo.
- **Rationale:** la frase del reconocimiento ya es una unidad de habla coherente; un cambio de voz real dentro de ella dura más que un turno espurio. El umbral de 1 s coincide con `NEAREST_TURN_MS`, que ya trata 1 s como la escala de una voz.
- **Alternativa considerada: filtrar los turnos de menos de 1 s antes de asignar.** Se descarta: quitar un turno corto deja sus palabras al turno más cercano sin mirar la frase, y también borraría intervenciones cortas reales entre frases («yes», «ok») que sí son de otra persona.
- **Alternativa considerada: una sola voz por frase siempre (la mayoritaria).** Se descarta porque rompe el escenario «Cambio de persona dentro de una frase» cuando el reconocimiento une dos intervenciones reales.

### Número exacto de hablantes con dos participantes

- **Decisión:** si la clase tiene dos participantes, `PyannoteDiarizer.diarize` llama al pipeline con `num_speakers=2`; con cualquier otro número, con `max_speakers` como hasta ahora.
- **Rationale:** en una clase 1–1 hablan las dos personas; fijar el número evita que pyannote junte las voces en una o que las reparta mal. En una clase grupal un participante puede no hablar, y fijar el número obligaría a inventar su voz (escenario «Participante en silencio»).

## Risks / Trade-offs

- **[Intervención real de menos de 1 s dentro de una frase]** → Se atribuye a la voz vecina. Es preferible a trocear las frases; las intervenciones cortas entre frases no se tocan.
- **[Clase 1–1 en la que solo habla una persona]** → pyannote reparte el audio entre dos voces. Es un caso raro en una clase y la docente puede reasignar voces al revisar.

## Migration Plan

- Sin migración: el cambio está en el worker. Las clases ya procesadas no cambian.

## Open Questions

- Ninguna.
