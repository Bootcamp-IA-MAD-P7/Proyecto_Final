# ARCHITECTURE

> Cómo está construido el sistema y hacia dónde va. Mapa de documentación: [WORKFLOW](../WORKFLOW.md#2-mapa-de-documentación).

- **Estado del documento:** Aprobado el 2026-11-24
- **Leyenda de estados:** Actual (existe en el código), Objetivo (decidido, aún sin construir) o Candidata (por decidir: pendiente de medir o de una respuesta, ver [§11](#11-preguntas-abiertas)).

Fuentes: [PRD](PRD.md), [briefing](references/BRIEFING_COTEACH.md), [respuestas de Lay](references/RESPUESTAS_LAY.md) y [WORKFLOW](../WORKFLOW.md). Los requisitos pertenecen al PRD; aquí solo se describe cómo se cumplen.

## 1. Visión general

Backend modular Python, con API y procesos de trabajo separados, compartiendo PostgreSQL y almacenamiento privado. Un cliente web React con TypeScript y Vite consume exclusivamente la API REST de FastAPI. Un único trabajador de inferencia procesa inicialmente una clase cada vez, por etapas, para limitar memoria. Un proceso ligero independiente publica resultados vencidos y elimina audios aunque la GPU esté ocupada.

```mermaid
flowchart LR
    C[CoTeach / cliente web React] --> A[API REST FastAPI]
    A --> D[(PostgreSQL)]
    A --> S[(Audio privado)]
    W[Trabajador de inferencia] --> D
    W --> S
    W --> T[Transcripción y diarización]
    T --> L[Análisis y resumen]
    L --> D
    P[Proceso periódico] --> D
    P --> S
    A --> R[Revisión docente]
    R --> A
    A --> U[Resultados publicados: alumnado autorizado]
```

RF-01 a RF-05 incluyen revisión y publicación. RF-06 (resumen individual grupal) y RF-07 (referencias temporales pedagógicas) quedan fuera del MVP. Las marcas temporales de la transcripción siguen siendo necesarias en RF-02.

## 2. Stack

| Área | Tecnología propuesta y compromiso | Estado | Decisión |
|---|---|---|---|
| API y dominio | Python 3.11, FastAPI, Pydantic 2; validación y OpenAPI, sin inferencia dentro de peticiones HTTP | Actual | [ADR-0001](ADR/0001-modular-backend.md) |
| Persistencia | PostgreSQL 17, SQLAlchemy 2, Alembic; mismo motor en desarrollo y producción | Actual | [ADR-0002](ADR/0002-durable-jobs.md) |
| Interfaz de demostración | React, TypeScript y Vite; cliente web separado, tipos alineados con el contrato y autorización siempre en FastAPI | Actual | ADR-0001 |
| Audio | FFmpeg para normalizar a WAV mono de 16 kHz; faster-whisper 1.2 con Whisper small multilingüe (`Systran/faster-whisper-small`, revisión fijada) en CPU con int8 | Actual en CPU, medido (§7); calidad por evaluar | [ADR-0003](ADR/0003-private-inference.md) |
| Diarización | pyannote.audio 4 con `speaker-diarization-community-1` (revisión fijada, condiciones aceptadas en Hugging Face) en CPU; la voz dominante se queda los solapamientos | Actual en CPU, medido (§7); DER por evaluar | ADR-0003 |
| Análisis | Qwen3-8B Q4_K_M cuantizado mediante llama.cpp, modo sin razonamiento extendido, salida JSON validada | Actual en worker con CPU; recursos del servidor por validar | [ADR-0006](ADR/0006-select-qwen3-8b-for-pedagogical-analysis.md) |
| Operación | Docker Compose y volúmenes privados; proxy Caddy con TLS en la demo pública | Actual: Compose local y configuración de la demo pública. Objetivo: servicio sin la web en el servidor de CoTeach | [ADR-0004](ADR/0004-access-and-retention.md), [ADR-0007](ADR/0007-deployment-targets.md) |
| Calidad | pytest, Ruff, HTTPX y pruebas de contrato; reloj controlable para publicación/purga | Actual | ADR-0001 |

Las revisiones de los pesos de ASR y diarización están fijadas en el código de sus adaptadores, y sus dependencias en `backend/requirements-inference.txt`, sin etiquetas flotantes. Los recursos se han medido en CPU (§7); la calidad (WER, DER y multilingüe) sigue sin evaluarse con audio de referencia, así que no se garantiza.

## 3. Componentes

| Componente | Responsabilidad | Datos que posee | Depende de | Estado |
|---|---|---|---|---|
| api | Recepción, autorización por clase, validación, consulta, edición y aprobación | Clases, permisos, revisiones y resultados publicados | PostgreSQL, almacenamiento | Actual |
| worker | Normalizar, transcribir, diarizar, combinar intervenciones, analizar | Artefactos por etapa y metadatos de ejecución | Cola PostgreSQL, audio, volumen de modelos | Actual |
| maintenance | Publicar vencidos y purgar audio | Vencimientos, publicaciones automáticas y borrados | PostgreSQL, almacenamiento | Actual |
| frontend | Vistas React para docente/alumnado, carga y seguimiento de trabajos | Solo estado de interfaz; nunca copia autoritativa de resultados | API REST FastAPI | Actual |

Los cuatro funcionan de extremo a extremo desde el walking skeleton ([add-walking-skeleton](../openspec/changes/archive/2026-11-25-add-walking-skeleton/design.md)), aún con responsabilidades parciales. El worker procesa con `StagedPipeline` y los modelos reales (`INFERENCE_PIPELINE=models`): normaliza, transcribe, diariza y analiza con Qwen3-8B Q4_K_M; con `INFERENCE_PIPELINE=fake` devuelve el resultado sintético del walking skeleton. Maintenance caduca los trabajos sin terminar y purga el audio vencido (E2) y, desde E5, publica los resultados cuyo plazo de revisión vence sin aprobación.

API, worker y maintenance comparten paquete de dominio y migraciones; no son microservicios independientes. El worker usa su propia imagen (objetivos `worker-dev` y `worker` del `Dockerfile` de `backend`): el mismo código más `requirements-inference.txt`, con PyTorch para CPU, unos 3,4 GB. La API y maintenance siguen con la imagen ligera de `backend`, sin dependencias de inferencia. La IA se encapsula en adaptadores para sustituir modelos sin cambiar la API pública. Ningún modelo decide permisos ni ejecuta instrucciones contenidas en el audio.

Reparto propuesto entre tres personas, sin crear aún historias: persona A, API/persistencia/autorización/maintenance; B, inferencia y evaluación; C, interfaz/revisión y pruebas de extremo a extremo. A y C comparten la validación de RF-05. Primero acordar contratos y ejemplos sintéticos; B y C desarrollan contra ellos con dobles mientras A construye persistencia. La integración y revisión son responsabilidad conjunta. El reparto se formalizará en fase 2, con contrato primero e integración al final.

## 4. Estructura del repositorio

Actual, desde el walking skeleton:

```text
backend/                 # Makefile, Dockerfile dev/prod, .env.example; imagen de api, worker y maintenance
  app/api/               # rutas /v1, /health, /ready y el emisor de pruebas /dev/token
  app/auth/              # tokens firmados y roles
  app/contract/          # modelos del contrato; generan backend/openapi.json
  app/db/                # tablas y migración al arrancar
  app/jobs/              # JobStore en PostgreSQL
  app/inference/         # InferencePipeline, FakePipeline, StagedPipeline, adaptadores y combinación de hablantes
  app/storage/           # AudioStorage y validación con ffprobe
  app/worker/            # python -m app.worker
  app/maintenance/       # python -m app.maintenance
  migrations/
  tests/
frontend/                # React + TypeScript + Vite; Makefile, Dockerfile dev/prod, .env.example
  src/                   # vistas, cliente tipado (src/api/schema.ts generado) y mocks MSW
  e2e/                   # Playwright contra el stack levantado (make e2e)
  package.json
docs/CONTRACTS/
docs/ADR/
openspec/
compose.yaml             # backend, worker, maintenance, frontend y db
compose.override.yaml    # desarrollo (make up)
compose.production.yaml  # producción en local (make up-prod)
compose.ci-cache.yaml    # caché de capas del CI (make ci CI_CACHE=gha)
compose.e2e.yaml         # plazo de revisión corto de la prueba E2E (make up-e2e; make up-prod-e2e)
```

El mismo backend ofrece entradas para API, worker y maintenance. Modelos, audios y secretos se almacenan fuera del árbol versionado. `app/storage/` guarda el audio tras la interfaz `AudioStorage` (en disco, bajo `AUDIO_STORAGE_DIR`, con nombres opacos) y lo valida por su contenido con `ffprobe` ([ADR-0004](ADR/0004-access-and-retention.md)). `app/inference/` declara las interfaces `Normalizer`, `Transcriber`, `Diarizer` y `Analyzer` y ejecuta un adaptador por etapa; `assign_speakers` combina palabras y turnos sin modelo ([add-diarized-transcription](../openspec/changes/archive/2026-11-27-add-diarized-transcription/design.md)). Se conserva un único Makefile raíz y los cinco archivos Compose.

## 5. Flujos principales

### Recepción y procesamiento

1. API autentica al emisor y valida acceso a la clase, referencia del consentimiento, participantes y límites de tamaño/duración configurados. Formatos admitidos y límites por defecto: [contrato](CONTRACTS/coteach-ai-api.md).
2. Escritura temporal con nombre opaco, validación de contenido y movimiento al almacenamiento privado. Transacción crea clase/audio/trabajo; responder 202 solo tras persistencia. Un limpiador elimina huérfanos de cargas fallidas.
3. Worker reclama un trabajo mediante transacción corta; copia el audio a un directorio de trabajo privado y ejecuta `StagedPipeline`: normaliza, transcribe, diariza y analiza, cargando y liberando un modelo por etapa. No mantiene bloqueos de base de datos durante inferencia y borra la copia al terminar el intento.
4. `assign_speakers` declara las voces en orden de primera intervención y produce segmentos temporales no solapados con marcas de la grabación original. Los nombres aportados no identifican voces por sí solos: su asignación manual es trabajo de E5. Con diarización exclusiva, el texto simultáneo se atribuye a la voz dominante y no se marca; no se inventan hablantes ni texto.
5. El analizador fragmenta por el contexto real de la plantilla, consolida categorías y resumen general y valida el resultado completo antes de devolverlo; no asigna calificaciones ni diagnósticos no solicitados. Las instrucciones dentro de la transcripción son datos no confiables.
6. Persistir versión de resultados válida y pasar a revisión. Fallos de IA no producen resultados publicables.

Estados del trabajo (Actual): queued → normalizing → transcribing → diarizing → analyzing → ready_for_review → published. failed y expired son salidas explícitas; retry_wait reintenta desde la primera etapa, sin guardar resultados intermedios. Estados de revisión separados (Actual, desde E5): pending, in_review, approved.

### Revisión y publicación

Actual: el worker guarda el plazo (`review_due_at`, en UTC) al pasar a `ready_for_review`, como el fin del trabajo más `REVIEW_PERIOD_HOURS`. Las 24 horas son provisionales según PRD DEC-05, pendientes de Lay. Cambiar la configuración afecta a los nuevos resultados; no altera los plazos guardados.

Actual: el resultado se guarda como una cabecera por clase y versiones inmutables ([diseño de add-review-and-publication](../openspec/changes/archive/2026-12-02-add-review-and-publication/design.md#cabecera-y-versiones-inmutables)); la versión 1 es la de la IA. La docente que imparte la clase corrige con control de versión: en una transacción corta, la API bloquea la cabecera, comprueba que el resultado no esté publicado y que la versión leída sea la vigente, valida los cambios contra las reglas de la clase y crea la versión siguiente con su autor, con la revisión en `in_review`. Al aprobar, la API publica la versión vigente en la misma transacción que pasa la revisión a `approved` y el trabajo a `published`; aprobar de nuevo la versión publicada devuelve esa publicación. Un resultado publicado queda cerrado a correcciones (regla provisional, PRD DEC-08). La API del alumno solo devuelve la versión publicada de su clase.

Actual: `maintenance` publica con la misma transición, en modo `automatic`, la versión vigente de los resultados sin publicar con el plazo vencido, también los que están en `in_review` (regla provisional, PRD DEC-07); la revisión conserva su estado y el trabajo pasa a `published`. Lo hace en cada ciclo y al arrancar, después de caducar trabajos y antes de purgar el audio, así que tras una parada publica los vencidos una sola vez. Compara el plazo con su propio reloj y publica cada resultado en su propia transacción corta, bloqueando su cabecera con `FOR UPDATE SKIP LOCKED`: si una aprobación la tiene, la salta y en el ciclo siguiente la encuentra publicada; si `maintenance` llega antes, la aprobación espera y devuelve esa publicación. Los logs cuentan las publicaciones, sin contenido ni datos de personas. Publicar significa habilitar consulta; correo y notificaciones externas no se presuponen.

### Fallos y recuperación

Actual: hasta `MAX_ATTEMPTS` intentos (3) para los errores transitorios, con esperas de `RETRY_DELAY_SECONDS × 2^(intento − 1)` (60 s y 120 s) en `retry_wait`; los errores de formato, los inesperados y el último intento fallido terminan en `failed` sin reintento. Se guardan la etapa, el código de error, el intento y la hora del próximo intento. Con un único worker en el MVP, al arrancar devuelve a la cola los trabajos que quedaron en curso con intentos y deja en `failed` los que los agotaron, como uno que tumba el worker ([ADR-0002](ADR/0002-durable-jobs.md)); lease con heartbeat y token de intento son evolución si hay varios workers.

OOM reduce concurrencia y requiere diagnóstico; no se sustituye modelo silenciosamente. Cada intento empieza en `normalizing` y no guarda resultados de etapa: guardarlos con versión y hash de entrada queda como evolución si la medición muestra reprocesados largos. Idempotencia de carga por emisor y clave; misma clave con contenido diferente devuelve conflicto. Purga/cancelación invalida resultados tardíos. Maintenance independiente permite cumplir vencimientos durante inferencias largas.

### Interfaces entre componentes

| Productor → consumidores | Interfaz | Dónde se define |
|---|---|---|
| api → frontend, CoTeach | API REST `/v1` (recepción, lista y detalle de clases, trabajos, resultado, revisión y aprobación) y `/health`, `/ready` | Contrato [API de CoTeach AI](CONTRACTS/coteach-ai-api.md), con `backend/openapi.json` como artefacto ejecutable |
| worker → api (mismo paquete) | `JobStore` e `InferencePipeline` | [Diseño de add-walking-skeleton](../openspec/changes/archive/2026-11-25-add-walking-skeleton/design.md#interfaces-internas); no es un contrato publicado |

Los campos, estados y errores solo se describen en el contrato. La regla de qué clases ve cada persona está en un solo sitio del servidor (`app/jobs/classes.py`); en PostgreSQL la lista la aplica en una sola consulta. Los formatos y los límites de duración y tamaño del audio están en el [contrato](CONTRACTS/coteach-ai-api.md); las referencias internas a segmentos no constituyen navegación temporal (RF-07).

## 6. Datos, configuración y secretos

PostgreSQL independiente de la base de Odoo. Actual: classes, participants, jobs, audio_assets, results y result_versions, con migraciones versionadas de Alembic. `results` es la cabecera del resultado de una clase (versión vigente, revisión con su plazo y publicación), con un índice parcial de las que siguen sin publicar por su plazo; `result_versions` guarda la transcripción y el análisis de cada versión como JSON validado por el contrato, con su origen (`ai` o `teacher`) y su autor, de modo que el original de la IA y las correcciones docentes quedan diferenciados. Identidades externas referenciadas, sin duplicar gestión administrativa. Las tablas `class_access`, `reviews` y `audit_events` quedan como evolución: en el MVP la revisión es un estado de la cabecera y la trazabilidad se reduce al autor y la fecha de cada versión y a los datos de la publicación.

Audio en volumen privado del servidor propio, con abstracción de almacenamiento para evolución; no en PostgreSQL ni en una carpeta servida por web. Cifrado de disco y transporte TLS; permisos mínimos por proceso. Capacidad inicial: diez clases × catorce días × tamaño medio medido, más espacio temporal y modelos. No se infiere tamaño del audio sin bitrate real.

La API exige identidad verificada y pertenencia a clase, también al consultar jobs y descargar audio. Proponer tokens firmados de vida corta con issuer/audience/expiry validados y permisos resueltos en servidor. El contrato del emisor de CoTeach sigue pendiente: no asumir que sus tokens de videollamada sirven. Demo con identidades sintéticas y tokens individuales emitidos por un emisor de pruebas aislado; nunca un selector de rol como autorización. Revisiones solo por docentes asignados. El alumno no obtiene borradores ni acceso a otra clase.

Consentimiento: registrar referencia, finalidad, fecha y responsable de la evidencia aportada por CoTeach; no confundir subir un audio con consentir. Validar con Lay autorización de las tres grabaciones, uso en demo y política antes de datos reales. No usar menores. Audios externos requieren permiso o licencia adecuados; estar publicados no basta.

Retención del original según RNF-02: 14 días desde recepción, guardando expires_at. Bloquear lectura y nuevas tareas al vencer; barrido periódico candidato de un minuto elimina original, normalizados, temporales y copias de inferencia. Registrar deleted_at; reintentar y alertar fallos físicos. La cadencia y tolerancia de borrado deben validarse para no prometer precisión imposible durante una caída. Al reiniciar, purgar vencidos antes de retomar trabajos.

**Copias y restauración. Actual:** `make db-backup` crea manualmente un `pg_dump` en formato personalizado en `backups/`, fuera de Git, y no incluye el volumen `audio-data`; `make db-restore FILE=<copia>` pide confirmación explícita y restaura solo la base. Al arrancar, los mecanismos existentes vuelven a aplicar los vencimientos. Cómo hacerlas y qué efectos tiene restaurar: [guía de operación](OPERATIONS.md#5-copia-y-restauración). Verificar también que snapshots del host no retengan audio. **Objetivo:** copias cifradas y programadas, con política de conservación y borrado acordada con Lay; hasta entonces no se adopta una retención ficticia ni almacenamiento remoto.

Los temporales de inferencia viven en `WORK_DIR/<job_id>/`, fuera de `AUDIO_STORAGE_DIR`, y se borran al finalizar cada intento, acabe bien o mal; al arrancar, el worker vacía `WORK_DIR` antes de reclamar trabajos. Retención de transcripciones, revisiones, auditoría y backups pendiente de Lay: no adoptar conservación indefinida por defecto ni introducir un plazo ficticio.

Configuración: `REVIEW_PERIOD_HOURS` (24 provisional, PRD DEC-05), `MAINTENANCE_INTERVAL_SECONDS` (60), `ANALYSIS_CONTEXT_TOKENS` (8192), `ANALYSIS_MAX_TOKENS` (4096 por respuesta), `ANALYSIS_REQUEST_TIMEOUT_SECONDS` (3600, espera de cada respuesta de llama.cpp; los tres, del ensayo de E6, §7), límites de carga, MAX_ATTEMPTS, rutas/modelos/revisiones, dispositivos y concurrencia. Credenciales DB, firma y descarga de modelos solo en servidor mediante secretos; ejemplos inocuos versionados. Logs excluyen audio, nombres, transcripciones, tokens y prompts.

Los pesos fijados viven en el volumen privado `models-data` (`MODELS_DIR`, `/app/data/models`), que solo monta el worker y que queda fuera de Git, de las imágenes y de las copias de seguridad. `make models` los descarga y verifica una vez; `HF_TOKEN` solo es necesario para Community-1 y se guarda en `backend/.env` (sin versionar ni copiar a ninguna imagen). Compose da al worker `HF_TOKEN` vacío y `HF_HUB_OFFLINE=1`: procesa sin red. La ausencia de ASR o diarización es transitoria; la ausencia, corrupción o incompatibilidad del GGUF pedagógico es una configuración permanente y no activa un fallback. Al arrancar registra el modelo, la revisión, el dispositivo y el tipo de cálculo de cada etapa.

Sin APIs públicas de inferencia por defecto. Descarga de pesos separada de ejecución; revisar licencias, atribución y telemetría de dependencias. GPU remota privada recibe solo lo imprescindible; transferencia, ubicación, acceso del operador, retención y borrado necesitan aprobación y comprobación. Alquiler privado no elimina por sí solo exposición a terceros.

## 7. Entorno local y operación

Windows 11 + Git Bash permanece válido para Make, CLI, API e interfaz. Python 3.11 y FFmpeg sirven al backend; Node.js y npm sirven al frontend React/Vite, con versiones por fijar tras comprobar compatibilidad. PostgreSQL se ejecuta en Docker o instalación equivalente. Dependencias GPU requieren drivers y versiones compatibles de CUDA/cuDNN/PyTorch/CTranslate2, a probar y fijar conjuntamente.

Advertencia técnica concreta: [Docker Desktop ofrece GPU en Windows mediante backend WSL2](https://docs.docker.com/desktop/features/gpu/). Esto no obliga a mover el checkout ni usar una terminal WSL, pero sí requiere ese backend para GPU en contenedores. Si se evita WSL2 totalmente, evaluar worker GPU nativo Windows o servidor Linux privado; CPU permanece como alternativa de pruebas. No se ha verificado compatibilidad del equipo real.

Puertos en local, publicados solo en 127.0.0.1: API 8000 (`BACKEND_PORT`) y web 5173 (`FRONTEND_PORT`), con Vite en desarrollo y nginx con el artefacto estático en `make up-prod` (8080 si no se fija `FRONTEND_PORT`). PostgreSQL usa el 5432 solo dentro de la red de Compose; worker y maintenance no publican puertos. En un despliegue real, producción expone únicamente TLS por proxy. Web y API tienen orígenes distintos, así que CORS admite solo `FRONTEND_ORIGIN`, que Compose fija al puerto de la web.

`make up` levanta los cinco servicios; el worker y `maintenance` esperan a que `backend` esté sano (`/ready`), porque es la API la que aplica las migraciones al arrancar. `make up-prod` exige un `AUTH_SECRET` propio de al menos 32 caracteres para backend, worker y maintenance; Compose lo suministra explícitamente y esos procesos rechazan también el secreto de desarrollo. El emisor de pruebas está apagado salvo con `AUTH_DEV_ISSUER=true` para una demo local; firma a una docente, un alumno que participa en las clases de la demo y otro que no participa en ninguna (`demo-other-student`). `make up-e2e` levanta lo mismo que `make up` con `compose.e2e.yaml`, que fija esos usuarios, un plazo de revisión de 3 minutos y un ciclo de `maintenance` de 5 segundos; `make e2e` ejecuta Playwright en el equipo contra lo levantado y no corre en el CI. Todos los comandos están en `make help`. Cómo se opera el servicio con `make up-prod` (puesta en marcha, modelos, purga, copias, actualización, diagnóstico, ensayo por lotes y demo) está en la [guía de operación](OPERATIONS.md).

El audio original vive en el volumen con nombre `audio-data`, montado en `/app/data/audio` en `backend`, `worker` y `maintenance` tanto con `make up` como con `make up-prod`. `AUDIO_STORAGE_DIR`, en el `.env` de la raíz y como ruta absoluta dentro del contenedor, fija a la vez la ruta del montaje y la variable de los tres servicios; el plazo de conservación se configura con `AUDIO_RETENTION_DAYS` en `backend/.env`. Las copias de trabajo de cada intento van en `WORK_DIR` (por defecto `data/work`, configurado en `backend/.env`), fuera del volumen del audio y de Git. El volumen y sus archivos quedan fuera de Git y de copias de seguridad ([ADR-0004](ADR/0004-access-and-retention.md)): sin el volumen compartido, cada contenedor tendría su propia capa y la purga no podría borrar lo que otro servicio escribió.

Los volúmenes `audio-data` y `models-data` son los mismos con `make up` y con `make up-prod`, pero desarrollo corre como root y las imágenes de producción como `app` (uid 10001), y Docker solo copia el dueño de la imagen a un volumen al crearlo vacío. Por eso, en `make up-prod`, el servicio de arranque `volume-owner` da antes a `app` los dos volúmenes y lo que contienen: `backend`, `worker` y `maintenance` esperan a que termine bien. Reutiliza la imagen de producción del backend, corre sin red y solo cambia lo que aún no es del uid 10001, así que en un arranque normal no cambia nada (#153). Desarrollo no lo usa: como root, sigue leyendo y escribiendo lo que deja producción.

| Modalidad | Ventajas | Límites y costes | Uso propuesto |
|---|---|---|---|
| CPU local | Sin alquiler; control de datos | Latencia alta, carga prolongada y consumo a medir | Desarrollo y audios cortos |
| GPU local | Evita transferencias; coste marginal eléctrico | Disponibilidad compartida, VRAM y drivers desconocidos | Primera evaluación preferida |
| GPU privada remota | Capacidad reservable, equipo reproducible | Alquiler, almacenamiento, transferencias, operación y exposición al operador | Solo si el equipo local no alcanza la demostración y se aprueba presupuesto |
| API comercial de inferencia | Menor operación | Transferencias y dependencia; condiciones de privacidad/licencia por validar | No recomendada como base del MVP |

Hipótesis de dimensionamiento para E4, aún sin comprobar: host de 32 GB RAM y GPU de 12–16 GB VRAM para ensayar el LLM cuantizado, sin mantener ASR, diarizador y LLM a la vez. En la CPU de 16 GB ya están medidas las cuatro etapas, también con clases grupales (abajo).

**Medición actual.** `make measure-stages AUDIO=<archivo>` ejecuta cada etapa (normalizar, transcribir, diarizar y analizar) en su propio proceso dentro de la imagen del worker e imprime solo números: segundos por minuto de audio y pico de memoria por etapa. El del análisis incluye el proceso hijo de llama-server y se informa también del número de fragmentos. Requiere los modelos preparados (`make models`). La diarización usa un máximo de dos voces por defecto; para grabaciones con más se pasa `DIARIZATION_MAX_SPEAKERS=<n>` al comando, que es solo un tope: el número de voces se sigue detectando. Con 2, como en una clase de dos participantes, la diarización busca exactamente dos voces (#174). Con `OUT=<carpeta fuera del repositorio>` guarda además en local las frases, los turnos, la transcripción, el análisis y los tiempos de cada etapa, y `REUSE=1` repite solo el análisis sobre lo ya guardado. Los vídeos se convierten antes con `make extract-audio IN=<carpeta> OUT=<carpeta>`.

**Recursos medidos (E3, 2026-11-27).** Equipo de referencia: el de desarrollo, Ryzen 5 5600 (6 núcleos, 12 hilos), 16 GB de RAM y Docker Desktop con 8 GB, solo CPU (su gráfica es AMD y Docker en Windows solo expone GPU NVIDIA). Dos grabaciones de debates públicos, de 31,6 y 57,6 minutos (antes figuraban por error como clases autorizadas), con `make measure-stages AUDIO=<archivo>`: cada etapa en su propio proceso dentro de la imagen del worker, y la diarización con un máximo de dos voces (`DIARIZATION_MAX_SPEAKERS`, por defecto 2). Los debates tienen más de dos voces, así que la diarización con tope de dos no es representativa de su reparto de hablantes, aunque sí de su coste. Solo se guardan los números; ni el audio ni su contenido salen del equipo (RNF-04).

| Etapa | Modelo | 31,6 min: s por min de audio | 31,6 min: pico de memoria | 57,6 min: s por min de audio | 57,6 min: pico de memoria |
|---|---|---|---|---|---|
| Normalizar | FFmpeg | 0,08 | 58 MiB | 0,08 | 57 MiB |
| Transcribir | Whisper small, int8 | 11,6 | 2,1 GiB | 11,8 | 3,6 GiB |
| Diarizar | Community-1, float32 | 42,0 | 2,4 GiB | 42,1 | 2,4 GiB |
| **Total** | | **≈ 54** (28 min) | | **≈ 54** (52 min) | |

Sin el análisis, el tiempo crece de forma lineal con la duración, a unos 54 segundos de cálculo por minuto de audio. La diarización se lleva el 78 % de ese tiempo. Las etapas cargan su modelo una a una, así que el pico del worker es el de la etapa mayor. El de la transcripción crece con la duración y el de la diarización no: extrapolando, una clase de dos horas rondaría los 7 GiB al transcribir, cerca del límite de 8 GB de Docker. No está medido. La demo enseñará clases ya procesadas, así que esta latencia no la bloquea; acelerar la diarización (ajustes de CPU, otro diarizador o GPU NVIDIA) queda como pregunta abierta (§11).

**Ensayo con clases reales (E6, 2026-12-03).** Mismo equipo, con las cuatro etapas y Qwen3-8B Q4_K_M en llama-server (contexto de 8192 tokens, hasta 4096 por respuesta y 3600 s de espera por respuesta). Tres clases reales autorizadas, pasadas seguidas desde cero con `make measure-stages OUT=…`, sin pausas entre ellas: 147 minutos de audio en 4 h 11 min. Los resultados se quedan en el equipo de la persona que mide; aquí solo constan los números (RNF-04).

| Clase | Audio | Voces detectadas (tope) | Transcribir | Diarizar | Analizar (fragmentos) | Total | s por min de audio |
|---|---|---|---|---|---|---|---|
| Individual | 45,1 min | 2 (2) | 9,8 s/min, 2,7 GiB | 43,4 s/min, 2,4 GiB | 50,5 s/min, 6,8 GiB (9) | 78 min | 104 |
| Grupal | 45,6 min | 3 (3) | 8,3 s/min, 2,4 GiB | 42,5 s/min, 2,4 GiB | 47,4 s/min, 6,8 GiB (9) | 75 min | 98 |
| Individual | 56,5 min | 2 (2) | 12,1 s/min, 3,3 GiB | 42,6 s/min, 2,4 GiB | 49,6 s/min, 6,8 GiB (11) | 98 min | 104 |
| Debate público | 57,6 min | 6 (8) | 11,9 s/min, 3,6 GiB | 40,7 s/min, 2,4 GiB | 66,0 s/min, 6,9 GiB (15) | 114 min | 119 |

Normalizar tarda unos 0,1 s por minuto en todas. Con el análisis, una clase cuesta unos **100 segundos de cálculo por minuto de audio**: casi el doble de lo que dura. Cada fragmento del análisis tarda de 2 a 5 minutos, con respuestas de 500 a 900 tokens, y el pico del worker pasa a ser el de llama-server (6,8 GiB de los 8 GB de Docker). Con un solo worker, diez clases de una hora al día suponen unas **17 horas de cálculo**: caben en 24 horas, pero no en una jornada. Tres o seis voces en lugar de dos no cambian el coste de la diarización. El debate, pasado aparte con un tope de ocho voces, sí encarece el análisis: tiene más texto por minuto, que se reparte en más fragmentos (15 frente a 9–11), y su análisis tarda un tercio más por minuto de audio. Ese mismo debate, enviado por la API con `make up-prod` y `make rehearse`, terminó en `ready_for_review` en 1 h 54 min, a 118 s por minuto de audio, con un pico del worker de 6,5 GiB: la API, la cola y la base de datos no añaden coste apreciable a las etapas.

El ensayo destapó tres fallos del análisis. Dos están corregidos en el worker: llama-server crecía en memoria con su caché de prompts en RAM (8 GiB por defecto) hasta caerse, por lo que arranca con `--cache-ram 0`; y algunas respuestas entraban en bucle hasta agotar los tokens y dejaban el JSON cortado, por lo que el esquema acota el número de puntos y la longitud de cada texto (perfil `pedagogical-analysis-v3`). El tercero dependía de la configuración: con los valores por defecto de entonces (contexto de 4096 tokens, 1024 por respuesta y 600 s de espera), una respuesta acotada podía seguir cortándose o superar la espera. Los valores de todas las cifras de esta tabla, también la pasada por la API, son contexto de 8192 tokens, 4096 por respuesta y 3600 s de espera, y desde #154 son los valores por defecto, así que no hay que fijarlos en `backend/.env`. Con esos arreglos, las tres clases seguidas no se degradan: los tiempos coinciden con los de cada clase por separado, y ni las clases ni el debate necesitaron reintentos (un intento por clase en la pasada por la API).

**Capacidad diaria frente a OBJ-5 (deducida, no medida como lote de un día).** A unos 100 s de cálculo por minuto de audio, la carga de OBJ-5, diez clases diarias de 30 a 60 minutos, son de 8 a 17 horas de cálculo con un solo worker: cabe en 24 horas, pero una tanda de diez clases de una hora no termina en una jornada laboral. El almacenamiento no limita: cada clase deja en PostgreSQL unos 0,1 MiB y su audio original, que se conserva 14 días (`AUDIO_RETENTION_DAYS`); en Opus, como las clases medidas, son unos 13 MB por hora, y en MP3 a 128 kbit/s, unos 66. Con diez clases de una hora al día, los 14 días de audio ocupan de 1,8 a 9,2 GB, según el formato que envíe CoTeach, y la base de datos unos 14 MiB.

En cada nueva medición (otro equipo, GPU o modelo), medir segundos de cómputo por minuto de audio, pico RAM/VRAM, tamaño de artefactos y energía si se dispone de contador. Coste diario estimado = horas GPU × tarifa + almacenamiento + transferencia; no hay presupuesto ni tarifa aprobados. Escoger el modelo más pequeño que alcance calidad acordada, cachear pesos y apagar GPU remota ociosa. Diez clases/día equivalen a 5–10 horas de audio; dimensionar desde esa carga y concurrencia real, no desde benchmarks publicados.

## 8. Calidad: tests, CI y observabilidad

- Unitarias: permisos, estados, validación, asignación manual de hablantes, edición y vencimientos con reloj controlado.
- Integración sobre PostgreSQL real: recuperación al reiniciar el worker, idempotencia, carreras aprobación/publicación, errores de almacenamiento, purga incluso con trabajos activos y reinicio tras vencimiento.
- Contratos: API y adaptadores con payloads sintéticos; respuestas malformadas de IA se rechazan. Tratar texto transcrito como datos, con pruebas de instrucciones maliciosas dentro del audio.
- Frontend: comprobación de tipos, pruebas de componentes y del cliente REST, construcción Vite de producción y aislamiento del estado entre identidades.
- E2E (`make e2e` contra `make up-e2e`, con los modelos): la docente sube una clase sintética, consulta el progreso, corrige el resumen, asigna una voz y aprueba antes del plazo; el alumno participante ve exactamente la versión aprobada y el ajeno ni la ve ni la abre. Otra clase sin revisión se publica sola al vencer el plazo corto de la prueba, con el reloj real; la regla de vencimiento se cubre además con reloj controlado. La publicación automática de un resultado en `in_review` (PRD DEC-07) sigue siendo provisional.
- Evaluación IA separada del CI habitual: corpus autorizado y simulado, sin audio real en repositorio ni artefactos públicos. Cubrir silencio, ruido, solapamientos, nombres, idiomas y cambios de idioma. Anotar transcripción/hablantes de referencia y contenidos pedagógicos esperados con Lay.
- Medir WER/CER según idioma, DER para diarización, atribución de hablante y revisión humana de errores, omisiones y afirmaciones inventadas. Umbrales y lenguas de aceptación pendientes; un JSON válido no prueba calidad pedagógica.
- CI existente conserva Convenciones/OpenSpec/Servicios. Los futuros servicios aportan lint/tests y construcción Docker a make ci; CI CPU usa dobles, evaluación GPU privada es una validación adicional antes de demo.
- Logs estructurados por job_id, etapa y error; métricas de cola, latencia por etapa, reintentos, memoria, vencimientos pendientes y fallos de purga. Health y readiness distinguen API viva de DB/modelos disponibles.

## 9. Despliegue

| Entorno | Rama | Cuándo se despliega | Estado |
|---|---|---|---|
| Local | cualquiera | En el equipo de cada persona: `make up` (desarrollo) o `make up-prod` (configuración de producción). Las demos se hacen así | Actual |
| Demo pública | una versión publicada | A mano, para cada presentación, en una máquina virtual de Azure con `make up-demo` ([guía](OPERATIONS.md#11-demo-pública-en-azure)) | Configuración lista |
| Servidor de CoTeach | `main` | A mano, sin la web | Pendiente de E9 y de los datos del servidor ([§11](#11-preguntas-abiertas)) |

Los dos destinos y sus motivos están en el [ADR-0007](ADR/0007-deployment-targets.md). No hay un entorno de pruebas para `dev`: se prueba en local y en el CI. La demo pública usa el procesamiento simulado y sirve la web y la API desde una sola dirección, detrás de Caddy, con su propio proyecto de Compose. Usar datos sintéticos hasta resolver consentimiento y acceso. Compose por entorno, bases/volúmenes/secretos separados. El frontend se construye como artefacto estático y accede únicamente a la API REST publicada; no contiene secretos ni decide permisos. Servidor de CoTeach pendiente de acuerdo; no asumir GPU en el servidor actual de Odoo. Inferencia inicialmente junto al almacenamiento; mover worker a GPU privada solo con conectividad privada y limpieza de copias definida. Sin Kubernetes, broker adicional, vector DB ni entrenamiento propio para diciembre.

**Actual:** conservar imágenes y migraciones compatibles; antes de migrar, crear una copia manual de la base sin audio y ensayar su restauración. **Objetivo:** automatizar y cifrar las copias, con programación y política de retención aprobadas. Las instrucciones de operación, purga, copia y restauración y actualización de modelos con evaluación previa están en la [guía de operación](OPERATIONS.md).

## 10. Decisiones y contratos

- Decisiones técnicas: [índice de ADR](ADR/README.md).
- Interfaces estables: [índice de contratos](CONTRACTS/README.md). El primero es la [API de CoTeach AI](CONTRACTS/coteach-ai-api.md).

Fuentes técnicas consultadas: [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [pyannote Community-1](https://huggingface.co/pyannote/speaker-diarization-community-1), [Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B), [llama.cpp](https://github.com/ggml-org/llama.cpp), [FastAPI y trabajos pesados](https://fastapi.tiangolo.com/tutorial/background-tasks/), [PostgreSQL SELECT y SKIP LOCKED](https://www.postgresql.org/docs/current/sql-select.html). Capacidades upstream no equivalen a pruebas realizadas en CoTeach.

## 11. Preguntas abiertas

Las preguntas de producto (plazo de revisión, retención de derivados, idiomas, identidad de los usuarios, límites de calidad) están en el [PRD §14](PRD.md#14-preguntas-abiertas). Aquí solo las técnicas:

- **Servidor de CoTeach** (equipo y Lay): sistema, memoria libre y arquitectura, dónde corre su plataforma, y si hay presupuesto para GPU remota privada. **Bloquea:** la instalación en ese servidor ([ADR-0007](ADR/0007-deployment-targets.md)).
- **Hardware del equipo** (equipo): el equipo de referencia está medido en CPU (§7) y su gráfica AMD no sirve con Docker en Windows; falta saber si habrá una GPU NVIDIA en algún equipo o servidor. **Bloquea:** una imagen del worker con GPU, que hoy no existe.
- **Detección de idioma** (equipo): falta comparar con una muestra multilingüe de referencia la detección por frase de faster-whisper (`multilingual`) con la del archivo completo, que es la actual (`ASR_LANGUAGE` vacía). **Bloquea:** fijar el valor por defecto para clases que mezclan lengua vehicular y lengua meta.
- **Velocidad del procesamiento** (equipo): en CPU, una clase cuesta unos 100 s por minuto de audio (§7): la diarización unos 42 y el análisis con Qwen unos 49. Diez clases de una hora al día caben en 24 horas con un worker, pero no en una jornada. Opciones por medir: ajustar lotes e hilos de PyTorch, un diarizador ONNX más ligero (por ejemplo, sherpa-onnx), un segundo worker si la memoria lo permite o GPU NVIDIA, que aceleraría sobre todo el análisis. **Bloquea:** procesar el día dentro de la jornada en un solo equipo.
- **Recursos del servidor de E4** (equipo y cliente): Qwen3-8B Q4_K_M está seleccionado e integrado en el worker tras evaluación sintética local, pero faltan CPU, RAM, GPU, VRAM, almacenamiento y sistema operativo del servidor del cliente. **Bloquea:** la configuración y validación del despliegue; no la selección ni las pruebas unitarias de #75.
- **Emisor de identidad** (CoTeach): quién emite los tokens y cómo se resuelve la pertenencia a una clase. Mientras, la demo usa un emisor de pruebas aislado ([ADR-0004](ADR/0004-access-and-retention.md)). **Bloquea:** producción con usuarios reales.
- **Licencias** (equipo y CoTeach): licencia del código y revisión de licencias de pesos y dependencias. **Bloquea:** el primer código publicado y aceptar los modelos.
