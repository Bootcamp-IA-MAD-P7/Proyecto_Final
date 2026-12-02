# result-publication Specification

## Purpose
Que el resultado de una clase llegue al alumnado autorizado cuando la docente lo aprueba o, si no lo aprueba, cuando vence el plazo de revisión, en una única publicación que ya no cambia. El contrato está en [CONTRACTS](../../../docs/CONTRACTS/README.md).

## Requirements

### Requirement: Aprobación y publicación por la docente
La docente de la clase SHALL poder aprobar la versión vigente de un resultado sin publicar. Al aprobarla, el servicio SHALL publicarla para el alumnado autorizado en una sola transición: la publicación lleva esa versión, su fecha y el modo `teacher_approved`, la revisión pasa a `approved` y el trabajo, a `published`. Aprobar una versión que ya no es la vigente SHALL rechazarse sin publicar nada, y aprobar de nuevo la versión publicada SHALL devolver la misma publicación (RF-05, RD-06).

#### Scenario: Aprobación antes del plazo
- **WHEN** la docente de la clase aprueba la versión vigente de un resultado sin publicar antes de que venza su plazo
- **THEN** esa versión queda publicada con el modo `teacher_approved`, la revisión pasa a `approved` y el trabajo, a `published`.

#### Scenario: Aprobación de una versión desactualizada
- **WHEN** la docente aprueba indicando una versión que ya no es la vigente
- **THEN** recibe 409 `result_version_conflict` y no se publica nada.

#### Scenario: Aprobación repetida
- **WHEN** la docente aprueba la versión que ya está publicada
- **THEN** recibe la misma publicación, sin cambios en su versión, su fecha ni su modo.

#### Scenario: Alumno participante
- **WHEN** un alumno participante intenta aprobar el resultado de su clase
- **THEN** recibe 403 `forbidden` y no se publica nada.

### Requirement: Publicación automática al vencer el plazo
Cuando vence el plazo de revisión de un resultado sin publicar, el servicio SHALL publicar su versión vigente con el modo `automatic` y dejar el trabajo en `published`, tanto si nadie lo ha corregido como si la docente lo corrigió sin aprobarlo. Cada resultado SHALL publicarse una sola vez, aunque el proceso que publica estuviera parado al vencer el plazo o la publicación coincida con una aprobación (RF-05, RD-06, DEC-05).

#### Scenario: Resultado sin revisar
- **WHEN** vence el plazo de un resultado que nadie ha corregido
- **THEN** se publica su versión vigente con el modo `automatic` y el trabajo pasa a `published`.

#### Scenario: Revisión empezada sin aprobar
- **WHEN** vence el plazo de un resultado que la docente corrigió sin aprobarlo
- **THEN** se publica la última versión que guardó, con el modo `automatic`.

#### Scenario: Antes del plazo
- **WHEN** todavía no ha vencido el plazo de un resultado sin aprobar
- **THEN** el resultado sigue sin publicar y el alumnado no lo ve.

#### Scenario: Proceso parado al vencer el plazo
- **WHEN** el proceso que publica estaba parado cuando venció el plazo y vuelve a arrancar
- **THEN** publica el resultado una sola vez, con su versión vigente y el modo `automatic`.

#### Scenario: Aprobación y vencimiento a la vez
- **WHEN** la docente aprueba un resultado justo cuando el proceso que publica lo publica por vencimiento
- **THEN** queda una única publicación, con una sola versión, una sola fecha y un solo modo, y la aprobación recibe esa publicación.

### Requirement: Plazo de revisión configurable
El plazo de revisión de un resultado SHALL contarse desde que su trabajo termina, con la duración configurada en ese momento, que no SHALL estar fijada en el código (24 horas por defecto, provisional según DEC-05). Cambiar la configuración SHALL afectar solo a los resultados nuevos (RF-05, DEC-05).

#### Scenario: Plazo de un resultado nuevo
- **WHEN** un trabajo termina con una duración de revisión configurada de N horas
- **THEN** su resultado lleva como plazo el momento en que terminó más N horas.

#### Scenario: Cambio de la configuración
- **WHEN** cambia la duración de revisión configurada
- **THEN** los resultados que ya tenían plazo lo conservan.

### Requirement: Resultado publicado cerrado a correcciones
Un resultado publicado SHALL quedar cerrado: la API SHALL rechazar sus correcciones sin crear versiones, y el alumnado autorizado SHALL recibir exactamente la versión publicada (RF-05).

#### Scenario: Corrección tras publicar
- **WHEN** la docente intenta corregir un resultado ya publicado
- **THEN** recibe 409 `result_already_published` y el resultado no cambia.

#### Scenario: Alumno ante un resultado corregido y aprobado
- **WHEN** un alumno participante consulta un resultado que la docente corrigió y aprobó
- **THEN** recibe la versión publicada, con las correcciones de la docente.
