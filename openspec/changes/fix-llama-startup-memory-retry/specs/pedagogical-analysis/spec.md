# Spec Delta

## MODIFIED Requirements

### Requirement: Fallo seguro del análisis
El servicio SHALL tratar como fallo del procesamiento una generación o validación de análisis que no pueda producir un resultado conforme al contrato; no SHALL dejar un resultado nuevo consultable o publicable de ese intento (RF-03, RF-04, RNF-01). Un fallo transitorio del entorno de inferencia SHALL tratarse como indisponibilidad reintentable (RNF-05).

#### Scenario: Salida no válida del generador
- **WHEN** la salida generada no puede validarse como análisis del contrato
- **THEN** el trabajo termina según la política de errores del procesamiento sin persistir un resultado de análisis parcial.

#### Scenario: Modelo de análisis no disponible
- **WHEN** la etapa de análisis no puede ejecutarse porque su modelo o dependencia no está disponible
- **THEN** el trabajo informa un error de procesamiento conforme al contrato y no sustituye silenciosamente el modelo ni crea un análisis sintético.

#### Scenario: Agotamiento de tiempo en la generación
- **WHEN** la generación del análisis agota el tiempo de espera de una petición de inferencia
- **THEN** el trabajo informa un error de procesamiento que representa el agotamiento de tiempo, distinto de `processing_unavailable`, y no persiste un resultado de análisis parcial.

#### Scenario: Servidor de inferencia sin memoria al arrancar
- **WHEN** el servidor de inferencia del análisis se detiene antes de estar listo porque el sistema lo mata o porque no puede reservar memoria
- **THEN** el trabajo informa `processing_unavailable` reintentable y pasa a `retry_wait` mientras le queden intentos, sin persistir un resultado de análisis.

#### Scenario: Modelo de análisis incompatible
- **WHEN** el servidor de inferencia se detiene antes de estar listo por un error propio que no es de memoria, como un GGUF incompatible
- **THEN** el trabajo falla con un error de procesamiento no reintentable.
