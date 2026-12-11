# service-operation Specification

## Purpose
Que se pueda saber si el servicio está vivo y si sus procesos trabajan, sin exponer datos de clases.

## Requirements

### Requirement: Salud y disponibilidad de la API
La API SHALL exponer un punto de salud que responde mientras el proceso está vivo y un punto de disponibilidad que indica si sus dependencias, como la base de datos, están accesibles, sin incluir credenciales, cadenas de conexión ni datos de clases (RNF-01).

#### Scenario: API viva
- **WHEN** se consulta `GET /health` con la API arrancada
- **THEN** responde 200, aunque la base de datos no esté disponible.

#### Scenario: Dependencia caída
- **WHEN** se consulta `GET /ready` y la base de datos no responde
- **THEN** responde 503 e indica qué dependencia no está disponible, sin credenciales ni cadenas de conexión.

#### Scenario: Todo disponible
- **WHEN** se consulta `GET /ready` con la base de datos accesible
- **THEN** responde 200.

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

### Requirement: Actividad observable de los procesos de fondo
El worker y el proceso de mantenimiento SHALL registrar su arranque y su actividad en logs estructurados que no incluyan audio, transcripciones, nombres ni tokens (RNF-01).

#### Scenario: Arranque del worker
- **WHEN** el worker arranca
- **THEN** registra que está listo y cuántos trabajos en curso ha devuelto a la cola.

#### Scenario: Ciclo de mantenimiento
- **WHEN** se cumple el intervalo configurado de mantenimiento
- **THEN** el proceso registra que ha ejecutado su ciclo.

### Requirement: Secreto de autenticación obligatorio en producción local
La configuración de producción local SHALL exigir un `AUTH_SECRET` no vacío y propio antes de iniciar backend, worker o maintenance. Los tres procesos SHALL recibir la misma configuración de autenticación de producción, que prevalecerá sobre valores de desarrollo cargados desde archivos de entorno del backend (RNF-01, ADR-0004, ADR-0005).

#### Scenario: Secreto ausente al iniciar producción
- **WHEN** se ejecuta `make up-prod` sin definir `AUTH_SECRET`
- **THEN** la configuración rechaza el arranque antes de crear los procesos afectados e informa de la variable necesaria sin mostrar ningún secreto.

#### Scenario: Secreto vacío al iniciar producción
- **WHEN** se ejecuta `make up-prod` con `AUTH_SECRET` vacío
- **THEN** la configuración rechaza el arranque antes de crear los procesos afectados e informa del requisito sin mostrar ningún secreto.

### Requirement: Secreto válido y no reutilizado en producción
En modo producción, cada proceso SHALL rechazar un secreto ausente, vacío, demasiado corto o igual al secreto de desarrollo documentado. Los errores y logs de configuración SHALL identificar el requisito incumplido sin incluir el valor del secreto ni tokens derivados (RNF-01, ADR-0004).

#### Scenario: Secreto demasiado corto
- **WHEN** backend, worker o maintenance se inicia en modo producción con un `AUTH_SECRET` demasiado corto
- **THEN** el proceso rechaza su configuración antes de atender trabajo y comunica un error seguro.

#### Scenario: Secreto de desarrollo en producción
- **WHEN** backend, worker o maintenance se inicia en modo producción con el secreto documentado para desarrollo
- **THEN** el proceso rechaza su configuración antes de atender trabajo y no registra el valor recibido.

#### Scenario: Secreto propio válido en producción
- **WHEN** backend, worker y maintenance se inician en modo producción con un secreto propio de longitud válida
- **THEN** aceptan la configuración sin exponer el secreto en su salida de arranque.

### Requirement: Desarrollo sin requisito adicional de secreto de producción
La protección de producción SHALL aplicarse solo cuando se declara el modo de producción. El arranque de desarrollo SHALL conservar su configuración y comportamiento actuales, sin requerir una variable adicional en el entorno raíz (RNF-01).

#### Scenario: Arranque de desarrollo
- **WHEN** se ejecuta `make up` con la configuración de desarrollo existente
- **THEN** los servicios conservan su comportamiento actual y no se les exige un secreto de producción en el entorno raíz.

### Requirement: Volúmenes compartidos entre desarrollo y producción local
La producción local SHALL poder leer y escribir los volúmenes del audio y de los modelos aunque los haya creado antes la configuración de desarrollo, sin pasos manuales, y SHALL seguir compartiéndolos con ella (RF-01, RNF-01).

#### Scenario: Audio recibido en producción tras usar desarrollo
- **WHEN** el volumen del audio se creó con `make up` y después se levanta el servicio con `make up-prod`
- **THEN** la API recibe y guarda una clase nueva sin error interno, y el worker y el mantenimiento pueden leer y borrar su audio.

#### Scenario: Volumen ya preparado
- **WHEN** se levanta `make up-prod` con volúmenes que ya pertenecen al usuario de producción
- **THEN** el servicio arranca sin cambiar nada en ellos.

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
El comando de medición SHALL ejecutar cada etapa de inferencia en su propio proceso y emitir solo métricas numéricas, sin contenido de la clase (RNF-01, RNF-04).

#### Scenario: Medición de todas las etapas
- **WHEN** se mide un audio con los modelos preparados
- **THEN** se informa de normalizar, transcribir, diarizar y analizar con sus segundos por minuto, su pico de memoria y el número de fragmentos del análisis.

#### Scenario: Pico del análisis
- **WHEN** se mide la etapa de análisis
- **THEN** el pico de memoria incluye el proceso hijo del modelo local y el informe no incluye texto de la transcripción.

#### Scenario: Fallo durante la medición
- **WHEN** falla una etapa de la medición
- **THEN** se borra el directorio temporal con la transcripción intermedia.

#### Scenario: Medición sin carpeta de salida
- **WHEN** termina una medición sin indicar una carpeta de salida
- **THEN** la transcripción intermedia permanece en un directorio temporal privado y se borra al terminar.

#### Scenario: Modelos no preparados
- **WHEN** se pide medir sin los modelos preparados
- **THEN** el comando termina antes de ejecutar ninguna etapa e indica el comando para prepararlos.
