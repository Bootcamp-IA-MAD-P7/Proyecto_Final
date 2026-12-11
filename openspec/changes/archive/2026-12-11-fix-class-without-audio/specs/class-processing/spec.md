# Spec Delta

## ADDED Requirements

### Requirement: Clase guardada siempre con su audio
Cuando falle la confirmación de un envío en la base de datos, como al perderse la conexión, y no se sepa si la clase quedó guardada, la API SHALL conservar el audio recibido y responder con el error transitorio del contrato [API de CoTeach AI](../../../docs/CONTRACTS/coteach-ai-api.md#errores). Repetir el envío con la misma `Idempotency-Key` SHALL terminar en una única clase con su audio (RF-01).

#### Scenario: La clase quedó guardada
- **WHEN** la conexión se pierde después de guardarse la clase y quien la envió repite el envío con la misma `Idempotency-Key`
- **THEN** el primer envío recibe 503 `service_unavailable` con `retryable` verdadero, la repetición devuelve la clase ya guardada y su trabajo se puede procesar con su audio.

#### Scenario: La clase no quedó guardada
- **WHEN** la conexión se pierde al confirmar sin que la clase se guarde y quien la envió repite el envío con la misma `Idempotency-Key`
- **THEN** el primer envío recibe 503 `service_unavailable` con `retryable` verdadero y la repetición crea una única clase con su audio.
