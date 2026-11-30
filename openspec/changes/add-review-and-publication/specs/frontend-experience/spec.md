# Spec Delta

## ADDED Requirements

### Requirement: Revisión docente en la web
La interfaz SHALL permitir a la docente de la clase corregir un resultado sin publicar (el resumen, los elementos del repaso con su categoría, el texto de cada intervención y la asignación de cada voz a un participante), guardar cada corrección con la versión que ha leído y aprobarlo, mostrando su estado de revisión y su plazo. La interfaz SHALL dejar a la API la decisión de los permisos y de la versión vigente (RF-05, RF-02, RNF-01).

#### Scenario: Estado y plazo visibles
- **WHEN** la docente abre un resultado sin publicar
- **THEN** ve si está pendiente de revisión o en revisión y la fecha y la hora en que se publicará si no lo aprueba antes.

#### Scenario: Guardar una corrección
- **WHEN** la docente corrige el resumen o un elemento del repaso y guarda
- **THEN** la interfaz muestra la versión que devuelve la API, con su número y su estado de revisión.

#### Scenario: Asignar una voz
- **WHEN** la docente asigna una voz a un participante de la clase y guarda
- **THEN** la transcripción muestra el nombre del participante, o su identificador si no tiene nombre, en lugar de la etiqueta de la voz.

#### Scenario: Conflicto de versión
- **WHEN** la API responde 409 `result_version_conflict` al guardar o al aprobar
- **THEN** la interfaz avisa de que el resultado ha cambiado, no sobrescribe nada y permite cargar la versión vigente.

#### Scenario: Corrección rechazada
- **WHEN** la API rechaza una corrección con 422 `invalid_review_changes`
- **THEN** la interfaz muestra el error y conserva lo que la docente estaba editando.

#### Scenario: Aprobar
- **WHEN** la docente confirma la aprobación de un resultado
- **THEN** la interfaz muestra que está publicado y deja de ofrecer la edición y la aprobación.

#### Scenario: Publicado al vencer el plazo
- **WHEN** la API devuelve un resultado publicado con el modo `automatic`
- **THEN** la interfaz indica que se publicó al vencer el plazo y lo muestra solo para lectura.

#### Scenario: Alumno ante un resultado publicado
- **WHEN** una persona de alumnado abre un resultado publicado
- **THEN** lo ve solo para lectura, sin controles de edición ni de aprobación.

### Requirement: Lista de clases según el rol
La interfaz SHALL mostrar a la docente sus clases con el estado de cada una (en proceso, en espera de reintento, fallida, caducada, pendiente de revisión con su plazo, en revisión o publicada) y al alumnado sus clases publicadas, tal como las devuelve la API, y SHALL abrir desde la lista el progreso o el resultado de cada clase (RF-05, RNF-01).

#### Scenario: Docente con clases en distintos estados
- **WHEN** la docente abre su lista de clases
- **THEN** distingue las pendientes de revisión, con su plazo, de las que están en revisión y de las publicadas, y abre cada una en su progreso o en su resultado.

#### Scenario: Alumno con clases publicadas
- **WHEN** una persona de alumnado abre su espacio
- **THEN** ve sus clases publicadas y abre el resultado de cada una solo para lectura.

#### Scenario: Lista vacía
- **WHEN** la API devuelve una lista sin clases
- **THEN** la interfaz muestra un estado vacío claro, sin datos simulados.
