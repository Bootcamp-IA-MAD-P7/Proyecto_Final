# Spec Delta

## MODIFIED Requirements

### Requirement: Base de datos caída como error transitorio
Cuando la base de datos no esté disponible durante una petición a `/v1`, la API SHALL responder con el error transitorio del contrato [API de CoTeach AI](../../../docs/CONTRACTS/coteach-ai-api.md#errores), que el cliente puede repetir, y SHALL reservar el error interno para los fallos inesperados (RNF-01).

#### Scenario: Base de datos caída con la API en marcha
- **WHEN** la base de datos deja de responder y llega una petición a `/v1` con un token válido
- **THEN** la API responde 503 `service_unavailable` con `retryable` verdadero, sin credenciales ni cadenas de conexión.

#### Scenario: Envío de una clase con la base de datos caída
- **WHEN** se envía una clase con un audio válido y la base de datos deja de estar disponible antes de confirmar el envío
- **THEN** la API responde 503 `service_unavailable` con `retryable` verdadero y no conserva el audio recibido.

#### Scenario: Base de datos recuperada
- **WHEN** la base de datos vuelve a responder y el cliente repite la petición
- **THEN** la API la atiende sin reiniciarse.

#### Scenario: Fallo inesperado
- **WHEN** una petición falla por un motivo distinto de la disponibilidad de la base de datos
- **THEN** la API responde 500 `internal_error` con `retryable` falso, sin detalles.
