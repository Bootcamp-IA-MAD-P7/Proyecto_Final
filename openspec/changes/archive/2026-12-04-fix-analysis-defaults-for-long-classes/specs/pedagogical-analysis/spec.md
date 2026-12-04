# Spec Delta

## ADDED Requirements

### Requirement: Configuración por defecto apta para clases reales
Con la configuración por defecto del servicio, el análisis de una clase real de hasta una hora en el equipo de referencia (solo CPU) SHALL terminar con su repaso sin que haya que ajustar el contexto, los tokens por respuesta ni la espera de cada respuesta del generador (RF-03, RNF-04).

#### Scenario: Clase real larga con la configuración por defecto
- **WHEN** se analiza una clase real de unos 45–60 minutos sin fijar la configuración del análisis
- **THEN** ninguna respuesta del generador queda cortada por el límite de tokens ni supera la espera por defecto, y la clase termina con su repaso.

#### Scenario: Configuración por defecto que cabe en el worker
- **WHEN** el worker arranca el generador con el contexto por defecto
- **THEN** la reserva de la respuesta y del prompt cabe en ese contexto y el pico de memoria del worker queda dentro de la memoria medida del equipo de referencia.
