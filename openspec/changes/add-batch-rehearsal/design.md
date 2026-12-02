# Design

## Context

Ver [proposal.md](proposal.md). Lo que ya existe y condiciona el enfoque:

- **API:** `POST /v1/classes` (202) recibe el audio y sus metadatos, con `Idempotency-Key` (misma clave y mismo contenido devuelven la misma clase), y `GET /v1/jobs/{job_id}` da el estado del trabajo ([contrato](../../../docs/CONTRACTS/coteach-ai-api.md)). El emisor de pruebas da tokens de una hora (`AUTH_DEV_TOKEN_TTL_SECONDS`) y, con `make up-prod`, solo funciona con `AUTH_DEV_ISSUER=true` (spec `api-access`).
- **Worker:** un solo proceso, una clase cada vez. Registra en JSON, con marca de tiempo y sin contenido, `job claimed` (con el intento), `job stage` al empezar cada etapa y `job ready for review`, `job will be retried` o `job failed` al terminar (`backend/app/logs.py`, que solo escribe los campos de su lista). La diarización busca como máximo tantas voces como `participant_count` de la clase.
- **Arranque tras una parada:** el worker caduca los trabajos cuyo audio ha vencido antes de devolver a la cola los que quedaron a medias, y `maintenance` hace un ciclo al arrancar: caduca, publica los resultados con el plazo vencido, purga el audio vencido y borra, pasada una hora, los archivos de audio sin fila en la base de datos (spec `audio-retention`). Un trabajo cuyo archivo de audio no existe falla con `processing_failed`.
- **Medición:** `make measure-stages AUDIO=<archivo>` mide normalizar, transcribir y diarizar, cada etapa en su proceso dentro de la imagen del worker, y solo imprime números. No mide el análisis ni conserva la salida de cada etapa.
- **Entornos:** `make up` y `make up-prod` comparten el proyecto de Compose y sus volúmenes (`db-data`, `audio-data` y `models-data`): la base de datos de desarrollo y la de producción local son la misma.
- **Mediciones previas:** en el equipo de referencia de ARCHITECTURE §7 (Ryzen 5 5600, 16 GB, Docker con 8 GB, solo CPU), unos 54 s de cálculo por minuto de audio sin el análisis. La integración de E4 midió el recorrido completo de una clase sintética corta: 90 s de análisis y un pico de 5.967 MiB en el contenedor del worker; en #75, el análisis llegó a 9.305 MiB con una transcripción sintética de 60 segmentos. Un equipo con 4 GB para Docker no tiene memoria para los pesos de Qwen3-8B Q4_K_M, de unos 5 GB.
- **Datos disponibles** (decisión de Glezino al planificar): 5 debates públicos, audio sintético de espeak-ng (`two-voices.sh` y `pedagogical-two-voices.sh`, de uno o dos minutos y siempre el mismo texto) y 3 grabaciones reales autorizadas, que no pasan por la API.

## Goals / Non-Goals

**Goals:**

- Medir con las imágenes y la configuración de la demo un lote con el volumen de un día y deducir la capacidad diaria con un worker, sin que salga contenido de ninguna clase del equipo.
- Poder repetir el ensayo con otro lote u otro equipo con un solo comando.
- Llegar al 15 con la demo procesada, copiada y ensayada, con un plan B que no dependa de procesar en directo.
- Que CoTeach pueda operar, copiar, restaurar y actualizar el servicio con una guía que otra persona ya ha seguido.

**Non-Goals:**

- Acelerar la diarización, usar GPU o cambiar de modelo.
- Paralelizar workers o fijar límites de carga nuevos.
- Copias programadas, cifradas o remotas.
- Medir la calidad de la transcripción o del repaso: la rúbrica es de E4 y los umbrales siguen pendientes (PRD §14).

## Decisions

### Duración de cada etapa en el log del worker

Al terminar cada etapa, bien o con error, el worker registra `job stage finished` con `job_id`, `stage`, `attempt`, `outcome` y `duration_seconds` (reloj monótono), y `error_code` si falla. Hoy se puede deducir restando las marcas de tiempo de eventos seguidos, pero un evento explícito no depende del orden de los eventos ni de cómo se cuenten los reintentos, y sirve también a la operación diaria (ARCHITECTURE §8 pide la latencia por etapa). No se añaden columnas a `jobs`: las duraciones son datos de operación, no de la clase. `app/logs.py` añade los campos nuevos a su lista.

### Ensayo por lotes

`make rehearse AUDIO_DIR=<carpeta> [TIMEOUT_HOURS=…]` trabaja contra lo que esté levantado, sin trabajos en curso. Está pensado para `make up-prod` con `AUTH_DEV_ISSUER=true`, la configuración de la demo. Son tres pasos seguidos, sin procesos en segundo plano:

1. **Enviar y esperar.** `backend/scripts/rehearse.py` se ejecuta en un contenedor del servicio `worker` (como `make measure-stages` y `make e2e`), con el código de `backend/` montado, la carpeta montada en solo lectura y la API por la red de Compose. Pide un token de docente al emisor de pruebas y lo renueva cuando caduca, porque un lote dura horas y el token una. Envía cada audio como una clase sintética: identificador `rehearsal-<hash>` (los 16 primeros caracteres del hash del audio, para que el mismo audio lleve los mismos metadatos en cualquier tanda), participantes sin nombres, una referencia de consentimiento de ensayo y el número de voces de un archivo opcional de la carpeta (2 por defecto), porque es el máximo de voces que busca la diarización. Usa como `Idempotency-Key` el hash del contenido del audio, así que relanzar la misma carpeta no duplica clases. Después consulta cada trabajo hasta un estado final (`ready_for_review`, `published`, `failed` o `expired`) o hasta el tiempo máximo.
2. **Recoger.** El objetivo de Make, en el equipo, se niega a empezar si hay trabajos en cola o en curso, reinicia el worker antes de enviar, para que su pico de memoria sea el del lote, y mide el tamaño de la base de datos antes y después. Al terminar lee el log del worker desde el inicio del ensayo y el pico de memoria de cada contenedor en su cgroup (`memory.peak` en cgroup v2 o `memory.max_usage_in_bytes` en v1). Ese pico incluye llama-server y la caché de páginas del modelo, como el de la evidencia de E4. Alternativa descartada: muestrear `docker stats` durante horas, que necesita un proceso en segundo plano y pierde los picos cortos.
3. **Informar.** El script escribe `rehearsals/<RUN>/report.json` y `report.md` (`RUN`, por defecto la fecha del día) y borra la copia del log. Las tandas del mismo `RUN` se acumulan en un solo informe, con una fila por tanda y los totales recalculados, para repartir un lote largo en noches de dos o tres clases (petición de Glezino al implementar #118); una clase enviada otra vez conserva lo que midió su tanda anterior. Por clase, numerada y nunca con el nombre de su archivo: minutos y megabytes del audio, voces, espera en la cola, duración de cada etapa del último intento, intentos, estado final y código de error. Por lote: inicio, fin y duración total, segundos de cálculo por minuto de audio por etapa y en total, minutos de audio procesados por hora, picos de memoria y crecimiento de la base de datos. Un dato que no se puede leer figura como no disponible, nunca estimado. `rehearsals/` está en `.gitignore`.

Un trabajo fallido no detiene el ensayo. Si vence el tiempo máximo, el informe recoge el último estado de los trabajos pendientes y el comando termina con error. Alternativa descartada: un endpoint de métricas en la API, que expone datos de operación en la interfaz pública y cambia el contrato.

### Copia y restauración de la base de datos

- `make db-backup` ejecuta `pg_dump` en formato personalizado dentro del servicio `db` y deja la copia en `backups/<fecha>.dump`, fuera de Git. El volumen `audio-data` no se copia nunca (ADR-0004).
- `make db-restore FILE=<copia>` pide una confirmación explícita, porque sustituye la base de datos, que es la misma con `make up` y con `make up-prod`. Detiene `backend`, `worker` y `maintenance`, restaura con `pg_restore --clean --if-exists` y los vuelve a arrancar con la configuración que tenían: `backend` primero, que aplica las migraciones pendientes, y después los otros dos.
- No hace falta ningún paso propio para el audio ni para los plazos. Al arrancar, el worker caduca los trabajos cuyo audio ha vencido antes de reclamar ninguno, y `maintenance` publica los resultados con el plazo vencido, purga el audio vencido y borra a la hora el audio que la copia no conoce (RNF-02). En otro equipo, sin el audio, un trabajo sin terminar falla con `processing_failed` y los resultados terminados se consultan igual.
- Consecuencia para la demo: restaurar una copia hecha hace más de `REVIEW_PERIOD_HOURS` publica al arrancar todos los resultados pendientes de revisión. El plazo se guarda con cada resultado al procesarlo, así que las clases de la demo se procesan con un plazo que llegue al día de la presentación.
- Con clases reales, la copia contiene transcripciones y nombres de participantes: la guía la trata como un dato personal. Cifrar, programar y conservar las copias sigue como Objetivo (ARCHITECTURE §6), pendiente de la retención que decida Lay.

### Medición del análisis

`measure-stages.py` guarda la salida de la transcripción y de la diarización en su directorio temporal privado, la combina con `assign_speakers` y añade la etapa `analyzing`, en su propio proceso, con el `PedagogicalAnalyzer` y la configuración del worker. Como en las demás etapas, imprime sus segundos por minuto de audio y su pico de memoria, que incluye el proceso de llama-server, y además el número de fragmentos. La transcripción no se imprime ni sale del directorio temporal, que se borra al terminar, también si una etapa falla. Antes de medir comprueba los modelos, como `make e2e`. `DIARIZATION_MAX_SPEAKERS` fija las voces de la grabación medida.

### Composición del lote y equipo del ensayo

- **Volumen:** el de un día de OBJ-5, diez clases de 30 a 60 minutos (de 5 a 10 horas de audio), con clases de dos voces y de tres a cinco (modalidades 1–1 y 1–4). Los clips sintéticos de uno o dos minutos no cuentan como clases del lote: no se extrapolan diez clases diarias desde clips cortos (#32).
- **Origen:** los 5 debates vienen de sitios públicos como YouTube y no tienen una licencia conocida, así que solo se usan en este ensayo interno: no se versionan, no se publican y no se enseñan en la demo (decisión de Glezino). Si faltan horas, se añaden grabaciones conversacionales con licencia o simuladas con el consentimiento de quien habla, como propuso Lay (pregunta 11). Las clases reales autorizadas no pasan por la API: se miden con `make measure-stages`, que no guarda su transcripción ni sus hablantes. La composición final la confirma Glezino en la historia del ensayo.
- **Equipo:** el de referencia de ARCHITECTURE §7. Antes del lote completo, un piloto con una sola clase larga comprueba que el worker cabe en la memoria de Docker. Si no cabe, se documenta y Glezino decide el ajuste (más memoria para Docker o la configuración del análisis), sin cambiar de modelo (ADR-0006).
- **Independiente de E5:** el lote solo necesita el procesamiento, que está completo en `dev` desde E4, así que se ensaya en cuanto existen `make rehearse` y la medición del análisis, sin esperar a #106. Así los límites se conocen con margen antes del 15.

### Guía de operación en un documento propio

`docs/OPERATIONS.md` es la fuente de verdad de cómo se opera el servicio en el equipo de la demo o de CoTeach: requisitos, puesta en marcha con `make up-prod`, preparación de modelos, purga, copia y restauración, actualización del servicio y de los modelos con evaluación previa, diagnóstico con logs y `/ready`, ensayo por lotes, límites y demo local. Se registra en el mapa de WORKFLOW §2. README conserva la puesta en marcha de desarrollo y enlaza a la guía para la configuración de producción; ARCHITECTURE conserva el diseño y las mediciones, y la guía enlaza a ellas en lugar de copiarlas. Alternativa descartada: repartirla entre README y ARCHITECTURE, que mezcla a quien desarrolla con quien opera.

### Demo y plan B

- Las clases que se enseñan, sintéticas o simuladas con consentimiento, se procesan antes en el equipo de referencia, con un plazo de revisión que llegue al día de la demo, y se copian con `make db-backup`.
- El plan B es restaurar esa copia. También sirve para presentar desde un equipo que no puede procesar, como uno con 4 GB para Docker: ahí la demo enseña lo ya procesado y no sube una clase en directo.
- La web se comprueba en la configuración de producción con `make e2e` contra `make up-prod`, en el ensayo del lote y en la integración. No hay cambios previstos en la web.

## Risks / Trade-offs

- **Memoria del worker con clases largas:** el pico de la transcripción crece con la duración y el del análisis llegó a 9.305 MiB en #75, con 8 GB para Docker en el equipo de referencia → piloto antes del lote, pico de cada contenedor en el informe y límite documentado.
- **Duración del ensayo:** de 5 a 10 horas de audio, a unos 54 s por minuto más el análisis, ocupan el equipo durante horas → lanzarlo de noche, con la suspensión del equipo desactivada y el tiempo máximo por encima de la estimación.
- **Representatividad:** debates y audio simulado no tienen la dinámica de una clase → las clases reales se miden aparte con `make measure-stages`, ARCHITECTURE §7 compara ambas mediciones y la diferencia queda escrita.
- **Calendario:** la integración depende de #106 y de un único equipo de referencia que también se usa en la presentación del 11 → el ensayo del lote no espera a #106, y lo que ocupa el equipo se reparte en noches distintas.
- **Restauración sobre datos vivos:** la base de datos es la misma con `make up` y con `make up-prod` → confirmación explícita, copia previa recomendada y aviso en la guía.
- **Copias sin cifrar:** con clases reales contendrían datos personales → la guía lo advierte; cifrado y conservación quedan como Objetivo.
