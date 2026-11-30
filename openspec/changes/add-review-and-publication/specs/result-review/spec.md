# Spec Delta

## Purpose

Que la docente de una clase pueda corregir el resultado antes de compartirlo, en versiones que no se pisan entre sí, y asociar cada voz de la transcripción a un participante de la clase, sabiendo en todo momento en qué punto está la revisión. El contrato está en [CONTRACTS](../../../../../docs/CONTRACTS/README.md).

## ADDED Requirements

### Requirement: Corrección versionada del resultado
La docente de una clase SHALL poder corregir su resultado mientras no esté publicado, enviando las secciones que cambia según el [contrato](../../../../../docs/CONTRACTS/coteach-ai-api.md) y la versión que ha leído. Cada corrección aceptada SHALL crear la versión siguiente del resultado, con las secciones enviadas reemplazadas completas, las demás sin cambios y la revisión en `in_review`. Una corrección sobre una versión que ya no es la vigente, o con cambios que no son válidos para la clase, SHALL rechazarse sin crear ninguna versión (RF-05, RD-05).

#### Scenario: Corrección de una sección
- **WHEN** la docente de la clase envía el análisis corregido de un resultado sin publicar indicando la versión vigente
- **THEN** recibe la versión siguiente del resultado, con el análisis corregido, la transcripción sin cambios y la revisión `in_review`.

#### Scenario: Versión desactualizada
- **WHEN** dos docentes de la clase corrigen a partir de la misma versión y la segunda guarda después de la primera
- **THEN** la segunda recibe 409 `result_version_conflict` y se conserva la versión que guardó la primera.

#### Scenario: Cambios no válidos
- **WHEN** la docente envía una transcripción con más voces que participantes tiene la clase, con segmentos desordenados o solapados, o sin ninguna sección
- **THEN** recibe 422 `invalid_review_changes` y no se crea ninguna versión.

#### Scenario: Alumno participante
- **WHEN** un alumno participante intenta corregir el resultado de su clase
- **THEN** recibe 403 `forbidden` y el resultado no cambia.

#### Scenario: Resultado todavía no listo
- **WHEN** la docente intenta corregir una clase cuyo trabajo no ha terminado
- **THEN** recibe 409 `result_not_ready`.

### Requirement: Asignación de voces a participantes
Como parte de una corrección, la docente SHALL poder asignar cada voz de la transcripción a un participante de la clase o quitarle la asignación, y SHALL poder asignar varias voces a la misma persona. Una asignación de una voz que no está en la transcripción, o a alguien que no participa en la clase, SHALL rechazarse sin crear ninguna versión (RF-02, RD-04).

#### Scenario: Asignar una voz
- **WHEN** la docente asigna la voz `speaker-1` a un participante de la clase y guarda
- **THEN** la versión nueva lleva ese `participant_id` en `speaker-1` y las demás voces no cambian.

#### Scenario: Dos voces de la misma persona
- **WHEN** la docente asigna dos voces al mismo participante de la clase
- **THEN** la versión nueva lleva ese `participant_id` en las dos voces.

#### Scenario: Quitar una asignación
- **WHEN** la docente deja sin participante una voz que tenía uno asignado
- **THEN** la versión nueva lleva esa voz con `participant_id` nulo.

#### Scenario: Voz o participante ajenos
- **WHEN** la docente asigna una voz que no está en la transcripción, o asigna una voz a alguien que no participa en la clase
- **THEN** recibe 422 `invalid_review_changes` y no se crea ninguna versión.

### Requirement: Estado de la revisión visible para la docente
El resultado que consulta la docente de la clase SHALL indicar si está pendiente de revisión, en revisión o aprobado, su plazo de revisión y si está publicado, cuándo y de qué modo, para que distinga un resultado pendiente de revisión de uno revisado (RF-05).

#### Scenario: Resultado sin corregir
- **WHEN** la docente consulta un resultado que nadie ha corregido
- **THEN** recibe la versión 1 con la revisión `pending`, su plazo y la publicación `unpublished`.

#### Scenario: Resultado corregido sin aprobar
- **WHEN** la docente consulta un resultado que ha corregido sin aprobarlo
- **THEN** recibe la última versión guardada, con la revisión `in_review` y la publicación `unpublished`.
