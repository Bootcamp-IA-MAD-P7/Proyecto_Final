# class-processing Specification

## Purpose
Que una clase enviada a la API se procese de forma diferida, por etapas, y su resultado estructurado se pueda consultar al terminar. Desde E3, el procesamiento transcribe y diariza el audio con modelos locales; el análisis pedagógico llega en E4. El contrato está en [CONTRACTS](../../../docs/CONTRACTS/README.md).

## Requirements

### Requirement: Envío de una clase
La API SHALL aceptar el envío de una clase con audio y metadatos válidos según el [contrato](../../../docs/CONTRACTS/coteach-ai-api.md), de una docente o de la credencial de servicio. Antes de responder SHALL validar el audio por su contenido —formato, tamaño y duración— y guardarlo de forma privada con la clase y el trabajo. SHALL responder 202 con los identificadores de clase y trabajo sin esperar al procesamiento. Un envío rechazado no deja clase, trabajo ni audio (RF-01, RNF-05).

#### Scenario: Envío válido
- **WHEN** una docente autenticada envía un audio admitido dentro de los límites y metadatos válidos
- **THEN** recibe 202 con `class_id`, `job_id` y estado `queued`, el audio queda guardado de forma privada y el trabajo queda pendiente de procesar.

#### Scenario: Participantes incoherentes
- **WHEN** los metadatos repiten un `participant_id` o el número de participantes no coincide con la lista
- **THEN** recibe 422 `invalid_participants` y no se crea ningún trabajo.

#### Scenario: Sin referencia de consentimiento
- **WHEN** los metadatos no incluyen `consent_reference`
- **THEN** recibe 422 `invalid_consent_reference` y no se crea ningún trabajo.

#### Scenario: Sin audio
- **WHEN** el envío no incluye el archivo de audio
- **THEN** recibe 422 y no se crea ningún trabajo.

#### Scenario: Audio demasiado grande
- **WHEN** el audio supera el tamaño máximo configurado
- **THEN** recibe 413 `audio_too_large`, no se crea ningún trabajo y no queda ningún archivo guardado.

#### Scenario: Cuerpo multipart demasiado grande
- **WHEN** una persona autorizada declara o transmite en `POST /v1/classes` un cuerpo multipart mayor que el límite de audio más el margen de metadatos
- **THEN** recibe 413 `audio_too_large` antes de analizar el formulario, el servidor deja de recibir el cuerpo y no quedan temporales, clases ni trabajos.

#### Scenario: Formato no admitido
- **WHEN** el contenido del archivo no es audio en uno de los formatos admitidos, aunque su nombre o su tipo declarado lo sean
- **THEN** recibe 415 `unsupported_audio`, no se crea ningún trabajo y no queda ningún archivo guardado.

#### Scenario: Duración fuera de los límites
- **WHEN** el audio dura menos que la duración mínima o más que la máxima configuradas
- **THEN** recibe 422 `invalid_audio_duration`, no se crea ningún trabajo y no queda ningún archivo guardado.

### Requirement: Seguimiento del trabajo por etapas
El servicio SHALL procesar cada trabajo de forma diferida, recorriendo las etapas del contrato hasta `ready_for_review` o `failed`, y SHALL permitir consultar en cualquier momento su estado, su etapa y su intento. Un fallo transitorio SHALL dejar el trabajo en `retry_wait` y SHALL reintentarse solo, tras una espera que crece con cada intento, hasta el número máximo de intentos configurado; un fallo que no es transitorio, o el último intento fallido, SHALL dejarlo en `failed` (RNF-05, ADR-0002).

#### Scenario: Trabajo en curso
- **WHEN** una persona autorizada consulta un trabajo que se está procesando
- **THEN** recibe su estado, su etapa y su intento actuales.

#### Scenario: Trabajo terminado
- **WHEN** el procesamiento termina sin errores
- **THEN** el trabajo pasa a `ready_for_review`.

#### Scenario: Fallo transitorio
- **WHEN** una etapa falla por un error transitorio, como un modelo que no está disponible, y al trabajo le quedan intentos
- **THEN** el trabajo pasa a `retry_wait` con la etapa que falló y un error del contrato marcado como reintentable, y vuelve a procesarse cuando pasa la espera.

#### Scenario: Intentos agotados
- **WHEN** falla por un error transitorio el último intento permitido de un trabajo
- **THEN** el trabajo pasa a `failed` con un código de error del contrato que ya no es reintentable, y no queda ningún resultado consultable.

#### Scenario: Fallo de una etapa
- **WHEN** una etapa falla por un error que no se arregla reintentando, como un audio que no se puede decodificar
- **THEN** el trabajo pasa a `failed` sin reintentarse, con un código de error del contrato, y no queda ningún resultado consultable.

#### Scenario: Reinicio del worker
- **WHEN** el worker se reinicia con un trabajo a medias al que le quedan intentos
- **THEN** el trabajo vuelve a la cola y termina de procesarse, sin quedarse bloqueado (ADR-0002).

#### Scenario: Trabajo que tumba el worker
- **WHEN** el worker se reinicia con un trabajo a medias que ya ha agotado los intentos permitidos
- **THEN** el trabajo pasa a `failed` en lugar de volver a la cola.

### Requirement: Resultado estructurado al terminar
Cuando el trabajo está en `ready_for_review`, la API SHALL devolver a la docente de la clase un resultado que cumple el contrato, con la transcripción y el análisis separados; antes de ese momento SHALL indicar que el resultado aún no está listo (RF-04).

#### Scenario: Resultado listo
- **WHEN** la docente consulta el resultado de un trabajo en `ready_for_review`
- **THEN** recibe 200 con `schema_version`, `result_version` 1, la transcripción y el análisis en secciones separadas.

#### Scenario: Resultado todavía no listo
- **WHEN** la docente consulta el resultado de un trabajo que no ha terminado
- **THEN** recibe 409 `result_not_ready`.

### Requirement: Recepción acotada antes del análisis multipart
La API SHALL limitar la recepción de `POST /v1/classes` antes de que el analizador multipart consuma todo el cuerpo. SHALL autenticar y autorizar primero, SHALL rechazar con 413 `audio_too_large` un `Content-Length` mayor que `UPLOAD_MAX_BYTES` más un margen fijo para la envolvente multipart y SHALL contar los fragmentos cuando la cabecera falte o sea menor que los bytes reales. El margen no SHALL alterar la validación exacta del archivo ni permitir bytes adicionales de audio (RF-01, RNF-05).

#### Scenario: Archivo en el límite exacto
- **WHEN** el archivo de audio mide exactamente `UPLOAD_MAX_BYTES` y la envolvente multipart cabe en su margen
- **THEN** se conserva para la validación normal del contenido, formato y duración.

#### Scenario: Autorización antes del límite temprano
- **WHEN** una petición sin credencial válida o sin rol para enviar clases declara un cuerpo mayor que el límite de recepción
- **THEN** responde 401 o 403 respectivamente sin consumir el cuerpo.

### Requirement: Recepción idempotente
Cuando un envío lleva `Idempotency-Key`, la API SHALL tratar como el mismo envío los que repiten la clave de quien envía con el mismo audio y los mismos metadatos, y SHALL rechazar la misma clave con otro contenido. Sin la cabecera, cada envío crea una clase nueva (RF-01).

#### Scenario: Reenvío idéntico
- **WHEN** una docente repite un envío con la misma `Idempotency-Key`, el mismo audio y los mismos metadatos
- **THEN** recibe 202 con los mismos `class_id` y `job_id` y no se crea otra clase, otro trabajo ni otra copia del audio.

#### Scenario: Misma clave con otro contenido
- **WHEN** una docente reutiliza una `Idempotency-Key` con otro audio u otros metadatos
- **THEN** recibe 409 `idempotency_conflict` y no se crea ningún trabajo.

#### Scenario: Misma clave de otra persona
- **WHEN** otra persona que envía clases usa una `Idempotency-Key` que ya usó una docente distinta
- **THEN** su envío se trata como nuevo y no recibe los identificadores de la clase de la otra docente.

### Requirement: Clase guardada siempre con su audio
Cuando falle la confirmación de un envío en la base de datos, como al perderse la conexión, y no se sepa si la clase quedó guardada, la API SHALL conservar el audio recibido y responder con el error transitorio del contrato [API de CoTeach AI](../../../docs/CONTRACTS/coteach-ai-api.md#errores). Repetir el envío con la misma `Idempotency-Key` SHALL terminar en una única clase con su audio (RF-01).

#### Scenario: La clase quedó guardada
- **WHEN** la conexión se pierde después de guardarse la clase y quien la envió repite el envío con la misma `Idempotency-Key`
- **THEN** el primer envío recibe 503 `service_unavailable` con `retryable` verdadero, la repetición devuelve la clase ya guardada y su trabajo se puede procesar con su audio.

#### Scenario: La clase no quedó guardada
- **WHEN** la conexión se pierde al confirmar sin que la clase se guarde y quien la envió repite el envío con la misma `Idempotency-Key`
- **THEN** el primer envío recibe 503 `service_unavailable` con `retryable` verdadero y la repetición crea una única clase con su audio.
