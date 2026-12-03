# Spec Delta

## MODIFIED Requirements

### Requirement: Fallo seguro del análisis
El servicio SHALL tratar como fallo del procesamiento una generación o validación de análisis que no pueda producir un resultado conforme al contrato; no SHALL dejar un resultado nuevo consultable o publicable de ese intento (RF-03, RF-04, RNF-01).

#### Scenario: Salida no válida del generador
- **WHEN** la salida generada no puede validarse como análisis del contrato
- **THEN** el trabajo termina según la política de errores del procesamiento sin persistir un resultado de análisis parcial.

#### Scenario: Modelo de análisis no disponible
- **WHEN** la etapa de análisis no puede ejecutarse porque su modelo o dependencia no está disponible
- **THEN** el trabajo informa un error de procesamiento conforme al contrato y no sustituye silenciosamente el modelo ni crea un análisis sintético.

#### Scenario: Agotamiento de tiempo en la generación
- **WHEN** la generación del análisis agota el tiempo de espera de una petición de inferencia
- **THEN** el trabajo informa un error de procesamiento que representa el agotamiento de tiempo, distinto de `processing_unavailable`, y no persiste un resultado de análisis parcial.
