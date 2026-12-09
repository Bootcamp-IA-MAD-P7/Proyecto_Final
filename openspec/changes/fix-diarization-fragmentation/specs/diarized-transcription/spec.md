# Spec Delta

## MODIFIED Requirements

### Requirement: Intervenciones por persona hablante
El servicio SHALL atribuir cada segmento a una persona hablante detectada en la sesión, con identificadores propios de la sesión que se declaran en el orden en que cada voz interviene por primera vez. SHALL declarar solo las voces que tienen algún segmento, sin buscar más voces que participantes tiene la clase, y SHALL NOT asociar ninguna voz a un participante: todas quedan con `participant_id` nulo hasta que la docente las asigne (RF-02, RD-04).

#### Scenario: Dos personas por turnos
- **WHEN** termina el procesamiento de una clase 1–1 en la que dos personas hablan por turnos
- **THEN** el resultado declara dos personas hablantes y cada segmento lleva la que habla en ese tramo.

#### Scenario: Clase de dos participantes
- **WHEN** se diariza una clase con dos participantes
- **THEN** la diarización busca exactamente dos voces, no hasta dos.

#### Scenario: Cambio de persona dentro de una frase
- **WHEN** una persona deja de hablar y otra empieza dentro de lo que el reconocimiento toma como una sola frase, y la segunda habla al menos 1 s
- **THEN** el texto se divide en segmentos distintos, uno por cada persona.

#### Scenario: Tramo de otra voz de menos de 1 s dentro de una frase
- **WHEN** dentro de una frase del reconocimiento la diarización atribuye a otra voz un tramo de menos de 1 s
- **THEN** ese tramo queda en el segmento de la voz vecina y la frase no se divide por él.

#### Scenario: Participante en silencio
- **WHEN** en una clase grupal un participante no habla en toda la sesión
- **THEN** el resultado no declara ninguna persona hablante por ese participante.

#### Scenario: Nombres de los participantes
- **WHEN** el envío de la clase incluye los participantes con sus nombres
- **THEN** ninguna persona hablante se asocia a un participante por orden, por rol ni por nombre, y todas tienen `participant_id` nulo.

#### Scenario: Voces simultáneas
- **WHEN** dos personas hablan a la vez
- **THEN** cada tramo de texto se atribuye a una sola de las voces detectadas, sin crear una persona hablante nueva para el solapamiento.
