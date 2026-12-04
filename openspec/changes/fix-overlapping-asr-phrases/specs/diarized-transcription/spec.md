# Spec Delta

## MODIFIED Requirements

### Requirement: Transcripción con marcas temporales
Al procesar una clase, el servicio SHALL transcribir su audio guardado y SHALL incluir en el resultado los segmentos de texto en orden temporal, cada uno con su inicio y su fin en milisegundos desde el principio de la grabación original (RF-02, RF-04).

#### Scenario: Clase con voz
- **WHEN** termina el procesamiento de una clase en la que se habla
- **THEN** su resultado contiene la transcripción en segmentos ordenados por tiempo, cada uno con su texto, su inicio y su fin.

#### Scenario: Audio sin voz
- **WHEN** el audio de una clase no contiene voz
- **THEN** el trabajo termina en `ready_for_review` con una transcripción sin personas hablantes ni segmentos, sin texto inventado.

#### Scenario: Marcas solapadas del reconocimiento
- **WHEN** el reconocimiento devuelve una palabra que empieza antes de que acabe la anterior, en la misma frase o en la siguiente
- **THEN** la palabra empieza donde acaba la anterior, su texto no cambia y el procesamiento sigue sin error.

#### Scenario: Frases ASR con solape temporal
- **WHEN** la transcripción produce frases cuyos intervalos se solapan en el tiempo
- **THEN** el resultado contiene segmentos ordenados y sin solaparse, sin perder el texto de esas frases.
