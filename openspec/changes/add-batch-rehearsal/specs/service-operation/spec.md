# Spec Delta

## ADDED Requirements

### Requirement: Duración observable de cada etapa
El worker SHALL registrar, al terminar cada etapa de un trabajo, con éxito o con error, su duración y su resultado, identificados por el trabajo y la etapa, sin audio, transcripciones, nombres ni tokens (RNF-01, RNF-04).

#### Scenario: Etapa terminada
- **WHEN** el worker termina una etapa de un trabajo
- **THEN** registra el trabajo, la etapa, el resultado y su duración en segundos, sin contenido de la clase.

#### Scenario: Etapa fallida
- **WHEN** una etapa de un trabajo termina con error
- **THEN** registra su duración hasta el fallo y el código del error, sin contenido de la clase.

### Requirement: Ensayo por lotes con informe numérico
El servicio SHALL ofrecer un ensayo que envía por la API un lote de audios como clases, espera a que todos lleguen a un estado final o a un tiempo máximo y escribe un informe fuera del repositorio con la duración de cada audio y de cada etapa, el estado final, los intentos, el pico de memoria de cada servicio y los totales del lote. El informe SHALL contener solo números, estados y códigos, nunca audio, nombres de archivo, texto ni nombres de personas (RNF-01, RNF-04, OBJ-5).

#### Scenario: Lote completo
- **WHEN** se ensaya un lote con el servicio levantado y todos los trabajos terminan
- **THEN** el informe recoge cada clase con sus duraciones y su estado final, y los segundos de cálculo por minuto de audio y los picos de memoria del lote.

#### Scenario: Clase fallida dentro del lote
- **WHEN** un trabajo del lote termina en `failed`
- **THEN** el ensayo sigue con el resto y el informe registra ese trabajo con su código de error.

#### Scenario: Tiempo máximo agotado
- **WHEN** vence el tiempo máximo del ensayo con trabajos sin terminar
- **THEN** el informe registra esos trabajos con su último estado y el ensayo termina indicando que el lote no se completó.

#### Scenario: Ensayo relanzado
- **WHEN** se vuelve a ensayar la misma carpeta sobre el mismo servicio
- **THEN** no se crean clases duplicadas de los audios ya enviados.

### Requirement: Copia y restauración de la base de datos sin audio
El servicio SHALL permitir copiar la base de datos a un archivo fuera del repositorio y restaurarla desde él. La copia SHALL excluir el audio. Tras restaurar, los trabajos cuyo audio haya vencido SHALL quedar caducados y los resultados con el plazo vencido publicados antes de que el worker retome ningún trabajo (RNF-02, ADR-0004).

#### Scenario: Copia
- **WHEN** se copia la base de datos con el servicio levantado
- **THEN** se crea un archivo de copia fuera del repositorio que no contiene ningún audio.

#### Scenario: Restauración
- **WHEN** se restaura una copia
- **THEN** las clases, trabajos y resultados vuelven al estado de la copia y la API responde con ellos.

#### Scenario: Audio vencido tras restaurar
- **WHEN** se restaura una copia que contiene un trabajo sin terminar cuyo audio ha vencido desde entonces
- **THEN** ese trabajo queda en `expired` antes de que el worker reclame ninguno, y no se procesa.

#### Scenario: Audio ausente tras restaurar
- **WHEN** el worker retoma un trabajo restaurado cuyo audio ya no existe
- **THEN** el trabajo falla con un error seguro, sin resultado parcial.
