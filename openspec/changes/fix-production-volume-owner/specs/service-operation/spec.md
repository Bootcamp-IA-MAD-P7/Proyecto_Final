# Spec Delta

## ADDED Requirements

### Requirement: Volúmenes compartidos entre desarrollo y producción local
La producción local SHALL poder leer y escribir los volúmenes del audio y de los modelos aunque los haya creado antes la configuración de desarrollo, sin pasos manuales, y SHALL seguir compartiéndolos con ella (RF-01, RNF-01).

#### Scenario: Audio recibido en producción tras usar desarrollo
- **WHEN** el volumen del audio se creó con `make up` y después se levanta el servicio con `make up-prod`
- **THEN** la API recibe y guarda una clase nueva sin error interno, y el worker y el mantenimiento pueden leer y borrar su audio.

#### Scenario: Volumen ya preparado
- **WHEN** se levanta `make up-prod` con volúmenes que ya pertenecen al usuario de producción
- **THEN** el servicio arranca sin cambiar nada en ellos.
