# Spec Delta

## MODIFIED Requirements

### Requirement: Sin archivos huérfanos
El servicio SHALL eliminar los archivos de audio que una carga fallida haya dejado sin clase asociada (RNF-02).

#### Scenario: Carga interrumpida
- **WHEN** una carga se interrumpe después de escribir el archivo y antes de crear la clase
- **THEN** el archivo se elimina en un ciclo de mantenimiento posterior y nunca se procesa.

#### Scenario: Envío sin confirmar
- **WHEN** la API conserva el audio de un envío porque no supo si la clase se guardó
- **THEN** un ciclo de mantenimiento posterior lo elimina si la clase no existe y lo respeta si existe.
