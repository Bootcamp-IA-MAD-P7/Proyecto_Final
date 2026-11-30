# Spec Delta

## ADDED Requirements

### Requirement: Lista y detalle de las clases visibles
La lista de clases y el detalle de una clase SHALL mostrar a cada persona solo las clases que puede ver: a quien la envió y a la docente que la imparte, en cualquier estado; al alumnado participante, solo cuando su resultado está publicado. Ante una clase que no puede ver, el detalle SHALL responder 404 `resource_not_available`, sin revelar si existe (RNF-01, RF-05).

#### Scenario: Lista de la docente
- **WHEN** una docente consulta su lista de clases
- **THEN** recibe las clases que envió o imparte, de la más reciente a la más antigua, con el estado de su trabajo, de su revisión y de su publicación, y ninguna clase ajena.

#### Scenario: Lista del alumno
- **WHEN** un alumno consulta su lista de clases
- **THEN** recibe solo las clases en las que participa que tienen el resultado publicado.

#### Scenario: Detalle para la docente
- **WHEN** la docente consulta el detalle de una clase que imparte
- **THEN** recibe sus participantes y el estado de su trabajo, de su revisión y de su publicación.

#### Scenario: Alumno ante una clase sin publicar
- **WHEN** un alumno participante consulta el detalle de su clase antes de que se publique
- **THEN** recibe 404 `resource_not_available`.

#### Scenario: Persona ajena a la clase
- **WHEN** una persona autenticada que no participa en una clase consulta su detalle
- **THEN** recibe 404 `resource_not_available`, sin datos de la clase.
