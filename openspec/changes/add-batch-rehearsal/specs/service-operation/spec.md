# Spec Delta

## ADDED Requirements

### Requirement: Duración observable de cada etapa
El worker SHALL registrar, al terminar cada etapa de un trabajo, con éxito o con error, su duración, su resultado y el intento, identificados por el trabajo y la etapa, sin audio, transcripciones, nombres ni tokens (RNF-01, RNF-04).

#### Scenario: Etapa terminada
- **WHEN** el worker termina una etapa de un trabajo
- **THEN** registra el trabajo, la etapa, el intento, el resultado y su duración en segundos, sin contenido de la clase.

#### Scenario: Etapa fallida
- **WHEN** una etapa de un trabajo termina con error
- **THEN** registra su duración hasta el fallo y el código del error, sin contenido de la clase.

### Requirement: Ensayo por lotes por la API
El servicio SHALL ofrecer un ensayo que envía por la API un lote de audios como clases sintéticas y espera a que todos los trabajos lleguen a un estado final o a un tiempo máximo, sin detenerse por una clase fallida ni duplicar clases al relanzarlo (OBJ-5, RNF-04).

#### Scenario: Lote completo
- **WHEN** se ensaya un lote con el servicio levantado y todos los trabajos llegan a un estado final
- **THEN** el ensayo termina y escribe su informe.

#### Scenario: Clase fallida dentro del lote
- **WHEN** un trabajo del lote termina en `failed`
- **THEN** el ensayo sigue con el resto y el informe registra ese trabajo con su código de error.

#### Scenario: Tiempo máximo agotado
- **WHEN** vence el tiempo máximo del ensayo con trabajos sin terminar
- **THEN** el informe registra esos trabajos con su último estado y el ensayo termina indicando que el lote no se completó.

#### Scenario: Ensayo relanzado
- **WHEN** se vuelve a ensayar la misma carpeta sobre el mismo servicio
- **THEN** no se crean clases duplicadas de los audios ya enviados.

#### Scenario: Lote más largo que la vigencia de un token
- **WHEN** el lote tarda más que la vigencia del token del emisor de pruebas
- **THEN** el ensayo sigue hasta el final sin intervención.

### Requirement: Informe numérico del ensayo
El ensayo SHALL escribir fuera del repositorio un informe con la duración y el tamaño del audio, la espera en la cola, la duración de cada etapa, los intentos y el estado final de cada clase, y con los segundos de cálculo por minuto de audio, el pico de memoria de cada servicio y el crecimiento de la base de datos del lote. El informe SHALL contener solo números, estados y códigos (RNF-01, RNF-04).

#### Scenario: Informe del lote
- **WHEN** termina un ensayo
- **THEN** el informe recoge cada clase con sus duraciones, sus intentos y su estado final, y los totales del lote.

#### Scenario: Sin contenido de las clases
- **WHEN** se escribe el informe de un lote
- **THEN** no contiene audio, nombres de archivo, texto transcrito ni nombres de personas: cada clase figura con un número.

#### Scenario: Dato no disponible
- **WHEN** el ensayo no puede leer un dato del informe, como el pico de memoria de un servicio
- **THEN** el informe lo indica como no disponible en lugar de estimarlo.

### Requirement: Medición de clases reales con resultados locales
La medición de etapas SHALL procesar una grabación sin pasar por la API ni por la base de datos e imprimir solo números, estados y códigos, nunca su contenido. Solo cuando se le indique una carpeta de salida, SHALL guardar en ella, para su revisión, la transcripción con sus hablantes, el análisis pedagógico y los números de cada etapa; sin esa carpeta SHALL no conservar nada de la grabación (RNF-01, RNF-04).

#### Scenario: Medición sin carpeta de salida
- **WHEN** se mide una grabación sin indicar una carpeta de salida
- **THEN** solo se imprimen números y no queda ningún archivo con su transcripción, sus hablantes ni su análisis.

#### Scenario: Medición con carpeta de salida
- **WHEN** se mide una grabación indicando una carpeta de salida
- **THEN** la carpeta recibe la transcripción con sus hablantes, el análisis y los números de cada etapa, y la base de datos no cambia.

#### Scenario: Etapa fallida con carpeta de salida
- **WHEN** una etapa falla durante una medición con carpeta de salida
- **THEN** la medición termina con error, no deja archivos temporales y la carpeta solo contiene lo ya terminado.

### Requirement: Copia y restauración de la base de datos sin audio
El servicio SHALL permitir copiar la base de datos a un archivo fuera del repositorio y restaurarla desde él. La copia SHALL excluir el audio de las clases y la restauración SHALL pedir una confirmación explícita. Tras restaurar, el servicio SHALL aplicar los plazos de conservación del audio y de revisión ya vencidos antes de retomar trabajos (RNF-02, ADR-0004).

#### Scenario: Copia
- **WHEN** se copia la base de datos con el servicio levantado
- **THEN** se crea un archivo de copia fuera del repositorio que no contiene ningún audio.

#### Scenario: Restauración sin confirmar
- **WHEN** se pide restaurar una copia sin confirmarlo
- **THEN** la base de datos y los servicios no cambian.

#### Scenario: Restauración
- **WHEN** se restaura una copia con confirmación
- **THEN** las clases, trabajos y resultados vuelven al estado de la copia y la API responde con ellos.

#### Scenario: Audio vencido tras restaurar
- **WHEN** se restaura una copia con un trabajo sin terminar cuyo audio ha vencido desde entonces
- **THEN** ese trabajo queda en `expired` antes de que el worker reclame ninguno, y no se procesa.

#### Scenario: Plazo de revisión vencido tras restaurar
- **WHEN** se restaura una copia con un resultado sin publicar cuyo plazo de revisión ha vencido desde entonces
- **THEN** el resultado se publica automáticamente al arrancar el servicio.

#### Scenario: Restauración en otro equipo
- **WHEN** el worker retoma un trabajo restaurado cuyo audio no está en el equipo
- **THEN** el trabajo falla con `processing_failed`, sin resultado parcial, y los resultados ya terminados se consultan igual.

### Requirement: Medición observable de la etapa de análisis
El comando de medición SHALL ejecutar cada etapa de inferencia en su propio proceso e informar solo con números de los segundos por minuto de audio, del pico de memoria de cada etapa —incluido el proceso hijo del analizador— y del número de fragmentos del análisis. Salvo que se indique una carpeta de salida, la transcripción SHALL permanecer en un directorio temporal privado que se borra al terminar, también si falla una etapa. Sin los modelos preparados, SHALL detenerse antes de medir e indicar cómo prepararlos (RNF-01, RNF-04).

#### Scenario: Medición de todas las etapas
- **WHEN** se mide un audio con los modelos preparados
- **THEN** se informa de normalizar, transcribir, diarizar y analizar con sus segundos por minuto, su pico de memoria y el número de fragmentos del análisis.

#### Scenario: Pico del análisis
- **WHEN** se mide la etapa de análisis
- **THEN** el pico de memoria incluye el proceso hijo del modelo local y el informe no incluye texto de la transcripción.

#### Scenario: Fallo durante la medición
- **WHEN** falla una etapa de la medición
- **THEN** se borra el directorio temporal con la transcripción intermedia.

#### Scenario: Modelos no preparados
- **WHEN** se pide medir sin los modelos preparados
- **THEN** el comando termina antes de ejecutar ninguna etapa e indica el comando para prepararlos.
