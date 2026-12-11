# Spec Delta

## ADDED Requirements

### Requirement: Base de datos caída como error transitorio
Cuando la base de datos no esté disponible durante una petición a `/v1`, la API SHALL responder con el error transitorio del contrato [API de CoTeach AI](../../../docs/CONTRACTS/coteach-ai-api.md#errores), que el cliente puede repetir, y SHALL reservar el error interno para los fallos inesperados (RNF-01).

#### Scenario: Base de datos caída con la API en marcha
- **WHEN** la base de datos deja de responder y llega una petición a `/v1` con un token válido
- **THEN** la API responde 503 `service_unavailable` con `retryable` verdadero, sin credenciales ni cadenas de conexión.

#### Scenario: Envío de una clase con la base de datos caída
- **WHEN** se envía una clase con un audio válido y la base de datos no está disponible
- **THEN** la API responde 503 `service_unavailable` con `retryable` verdadero y no conserva el audio recibido.

#### Scenario: Base de datos recuperada
- **WHEN** la base de datos vuelve a responder y el cliente repite la petición
- **THEN** la API la atiende sin reiniciarse.

#### Scenario: Fallo inesperado
- **WHEN** una petición falla por un motivo distinto de la disponibilidad de la base de datos
- **THEN** la API responde 500 `internal_error` con `retryable` falso, sin detalles.

### Requirement: Errores del servicio localizables por su identificador
La API SHALL registrar cada error 5xx de su contrato con el mismo `request_id` que recibe el cliente y con lo necesario para situarlo: la operación, el código de error y el tipo y el lugar del fallo. El registro SHALL excluir tokens, nombres, audio, transcripciones, el mensaje de la excepción y los datos de la petición (RNF-01).

#### Scenario: Error inesperado en los registros
- **WHEN** una petición recibe un 500 y se busca su `request_id` en los registros de la API
- **THEN** aparece el error con la operación, su código y el tipo y el lugar del fallo.

#### Scenario: Error transitorio en los registros
- **WHEN** una petición recibe un 503 por la base de datos y se busca su `request_id` en los registros de la API
- **THEN** aparece el error con su código, distinguible de un fallo inesperado.

#### Scenario: Sin contenido de las clases
- **WHEN** falla una petición y el mensaje del fallo incluye datos de la clase, como los valores que se iban a guardar
- **THEN** ningún registro de la API contiene esos datos.
