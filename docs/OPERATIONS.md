# Guía de operación

Cómo se opera CoTeach-AI en el equipo de la demo o en el de CoTeach con la configuración de producción (`make up-prod` o, sin la web, `make up-server`): ponerlo en marcha, preparar los modelos, purgar el audio, copiar y restaurar la base de datos, actualizarlo, diagnosticarlo, ensayarlo con un lote, preparar una demo y publicarla en Azure. La puesta en marcha para desarrollar está en el [README](../README.md#puesta-en-marcha); el diseño, las mediciones y las decisiones, en [ARCHITECTURE](ARCHITECTURE.md) y los [ADR](ADR/README.md). Esta guía enlaza a ellos en lugar de repetirlos.

Todos los comandos se ejecutan en la raíz del clon, con Bash (en Windows, Git Bash). `make help` los lista todos.

## 1. Requisitos del equipo

- **Herramientas:** Git, Docker con Compose, `make`, `curl` y `openssl`. Cómo instalar `make` en Windows está en el [README](../README.md#herramientas); Git Bash ya trae `curl` y `openssl`. No hacen falta Node.js, Python, GitHub CLI ni OpenSpec: todo se ejecuta en contenedores.
- **Memoria para Docker:** al menos los 8 GB del equipo de referencia. En Docker Desktop se fija en *Settings → Resources* o, con el backend WSL2, en `.wslconfig`. El worker carga un modelo cada vez y su pico es el de la etapa mayor, el análisis con llama-server, que en el ensayo con clases reales de hasta una hora quedó cerca de ese límite ([ARCHITECTURE §7](ARCHITECTURE.md#7-entorno-local-y-operación)). Clases más largas o con más texto no se han medido y pueden superarlo ([fallos del análisis](#fallos-del-análisis)). Un equipo con 4 GB para Docker no puede procesar clases ([límites](#9-límites)).
- **CPU:** basta, el worker no usa GPU. En el equipo de referencia, procesar una clase con el análisis cuesta casi el doble de lo que dura ([ARCHITECTURE §7](ARCHITECTURE.md#7-entorno-local-y-operación)).
- **Disco:** las imágenes, los modelos (el mayor es el GGUF de Qwen3-8B), el audio de 14 días, que depende del formato que envíe CoTeach, y la base de datos, que apenas crece. Las cifras por clase y para 14 días están en [ARCHITECTURE §7](ARCHITECTURE.md#7-entorno-local-y-operación).
- **Red:** solo para construir las imágenes y descargar los modelos. Después, el worker procesa sin red ([ADR-0003](ADR/0003-private-inference.md)).
- **Suspensión:** desactívala mientras haya clases en cola: con el equipo suspendido no se procesa nada.

## 2. Puesta en marcha

1. Clona el repositorio y sitúate en la última versión publicada en [Releases](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/releases):

   ```sh
   git clone https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final.git coteach-ai
   cd coteach-ai
   git switch --detach vX.Y.Z
   ```

2. Crea los archivos `.env` a partir de sus ejemplos. No se versionan:

   ```sh
   make env
   ```

3. Genera el secreto de firma y la contraseña de la base de datos en el `.env` de la raíz, sin mostrarlos. `make up-prod` no arranca sin un `AUTH_SECRET` propio de al menos 32 caracteres, y backend, worker y maintenance rechazan el de desarrollo:

   ```sh
   make secret
   ```

   Lo que ya tenga un valor propio no lo cambia. Tampoco la contraseña de ejemplo si la base de datos ya existe, porque dejaría de abrirse ([cambiarla](#cambiar-la-contraseña-de-la-base-de-datos)). Guarda el mismo secreto mientras el servicio esté en uso: si cambia, los tokens emitidos dejan de valer. No lo copies a ningún archivo versionado.

4. Para una demo local, activa el emisor de tokens de prueba en el `.env` de la raíz (`AUTH_DEV_ISSUER=true`). Firma a una docente y a dos alumnos sintéticos y está apagado por defecto: con CoTeach de verdad, la identidad la da su emisor, cuyo contrato sigue pendiente ([ARCHITECTURE §6](ARCHITECTURE.md#6-datos-configuración-y-secretos)).
5. Prepara los modelos ([§3](#3-modelos-de-inferencia)) y levanta el servicio. La primera vez construye las imágenes y tarda varios minutos:

   ```sh
   make up-prod
   ```

6. Comprueba que está listo: `make ps` muestra `backend` como `healthy` y `curl -fsS http://localhost:8000/ready` devuelve `"status":"ready"` (cambia 8000 si fijaste otro `BACKEND_PORT`). La web queda en `http://localhost:<FRONTEND_PORT>` (el puerto del `.env` de la raíz; 8080 si no está) y la API en el puerto `BACKEND_PORT` (8000), los dos solo en `127.0.0.1`.

Para pararlo, `make down-prod`. Los volúmenes (`db-data`, `audio-data` y `models-data`) se conservan.

La base de datos, el audio y los modelos son los mismos con `make up` y con `make up-prod`, porque comparten el proyecto de Compose. Los contenedores de desarrollo corren como root y los de producción como el usuario `app` (uid 10001); por eso `make up-prod` da antes los volúmenes del audio y de los modelos a ese usuario con el servicio `volume-owner`. En un equipo de operación usa solo `make up-prod` y `make down-prod`: `make up`, `make up-e2e` y los `make <servicio>-up` (como `make worker-up` o `make backend-up`) vuelven a crear los contenedores con la configuración de desarrollo. `make up-prod-e2e` mantiene la de producción, pero con el plazo de revisión de 3 minutos de la prueba, el emisor de pruebas encendido y lo que suba `make e2e PROD=1` en la misma base de datos: ejecútala antes de preparar una demo, o restaura después su copia, y vuelve a `make up-prod` al terminar.

La configuración de cada servicio está en `backend/.env` (plazo de revisión, conservación del audio, intentos, límites de subida y del análisis) y la de Compose, en el `.env` de la raíz (puertos, credenciales de la base y rutas de los volúmenes). Qué significa cada variable está en sus `.env.example` y en [ARCHITECTURE §6](ARCHITECTURE.md#6-datos-configuración-y-secretos). Tras cambiar un `.env`, vuelve a ejecutar `make up-prod`, que recrea los contenedores afectados.

### Sin la web, en un servidor

Para el uso real, CoTeach solo necesita la API: `make up-server` levanta `backend`, `worker`, `maintenance` y `db` con la configuración de producción, sin la web. Los pasos son los de arriba, con estas diferencias:

- **Emisor de pruebas:** está siempre apagado, aunque un `.env` lo active. Los tokens los firma la plataforma ([guía de integración](CONTRACTS/coteach-integration.md)).
- **Contraseña:** no arranca con la de ejemplo de la base de datos. La cambia `make secret`.
- **Dirección:** la API solo responde dentro de la propia máquina. Para abrirla a otra, pon en `API_BIND_ADDRESS`, en el `.env` de la raíz, la dirección de esta máquina en una red privada. Va sin cifrar: no la publiques en internet. Con otra dirección, los `curl` de esta guía a `localhost` no responden: usa esa dirección o `make doctor`.
- **Reinicios:** los cuatro servicios vuelven a arrancar solos con Docker.

```sh
make secret
make models PROD=1
make up-server
make doctor
```

Usa siempre `make up-server` y `make down-server` en lugar de `make up-prod` y `make down-prod`, también donde el resto de la guía nombre estos. Los dos comparten datos, y `make up-server` para la web si estaba levantada.

### Cambiar la contraseña de la base de datos

PostgreSQL solo lee `POSTGRES_PASSWORD` al crear la base. En una que ya existe hay que cambiarla dentro y en el `.env` a la vez. Con el servicio levantado:

```sh
grep -q '^POSTGRES_PASSWORD=' .env || echo 'POSTGRES_PASSWORD=' >> .env
password="$(openssl rand -hex 24)"
echo "ALTER USER CURRENT_USER PASSWORD '$password'" | docker compose exec -T db sh -c 'psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  && sed -i "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$password/" .env
unset password
make up-server   # o make up-prod
```

### Junto a otra instalación

Dos clones en el mismo equipo comparten contenedores, volúmenes (base de datos, audio y modelos) e imágenes si usan el mismo nombre de proyecto de Compose, aunque estén en carpetas distintas: restaurar una copia en uno sustituiría la base del otro. Para instalar uno aparte, por ejemplo para probar una versión sin tocar el que ya funciona, antes del primer `make up-prod` pon en el `.env` de la raíz del clon nuevo:

- `COMPOSE_PROJECT_NAME` con otro nombre (por ejemplo `coteachprueba`): los volúmenes pasan a llamarse `<nombre>_db-data`, `<nombre>_audio-data` y `<nombre>_models-data`, y los comandos de esta guía que nombran `app_…` usan ese prefijo. Al no compartir `models-data`, ese clon necesita sus propios modelos o `INFERENCE_PIPELINE=fake`.
- `BACKEND_PORT` y `FRONTEND_PORT` con puertos libres, porque los de la otra instalación ya están ocupados.

Las variables exportadas en la shell tienen prioridad sobre el `.env`, tanto para Compose como para los puertos que usa el `Makefile`. Antes de levantar, comprueba que no queda ninguna de otra sesión con `env | grep -E 'COMPOSE_PROJECT_NAME|_PORT|AUTH_'` y quítala con `unset`.

## 3. Modelos de inferencia

El worker transcribe con faster-whisper `small`, diariza con pyannote Community-1 y genera el repaso con Qwen3-8B Q4_K_M mediante llama.cpp, en CPU. Lee los modelos del volumen privado `models-data` y nunca los descarga mientras procesa una clase ([ADR-0003](ADR/0003-private-inference.md), [ADR-0006](ADR/0006-select-qwen3-8b-for-pedagogical-analysis.md)). Se preparan una vez por equipo:

1. Crea una cuenta en [Hugging Face](https://huggingface.co), abre [pyannote/speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1) y acepta sus condiciones de uso.
2. Crea un token de lectura en <https://huggingface.co/settings/tokens> y ponlo en `backend/.env` como `HF_TOKEN=...`. Ese archivo no se versiona ni entra en ninguna imagen, y el worker no usa el token al procesar.
3. Ejecuta `make models PROD=1`: descarga y verifica en el volumen las revisiones fijadas en el código. Solo hay que repetirlo si cambia una revisión ([§6](#6-actualización)) o si se borra el volumen.

En un equipo de operación, `make models`, `make models-check` y `make measure-stages` se ejecutan con `PROD=1`: así usan la imagen del worker de `make up-prod`, montando solo `backend/.env` (para el token) o `backend/scripts/` (para la medición), y el mismo volumen `models-data`. Necesitan el `AUTH_SECRET` del `.env` de la raíz, como `make up-prod`. Sin `PROD=1` construyen la imagen de desarrollo del worker y montan `backend/` entero: es lo que usa quien desarrolla, y el resultado en el volumen es el mismo. `make models PROD=1` da antes los volúmenes al usuario de producción, como `make up-prod`.

Con `PROD=1`, en Linux:

- El contenedor corre como el uid 10001 y lee los archivos del equipo con sus permisos: un `backend/.env` con modo 600 o la carpeta de `AUDIO` que mide `measure-stages` con modo 700 no se pueden leer (`make env` crea el `.env` con 644). En Windows y macOS, Docker Desktop no lo exige.
- Tras `make models PROD=1`, el volumen de modelos puede quedar legible solo por ese usuario, así que en ese equipo usa `PROD=1` siempre: `make measure-stages` sin él no podría leerlo.

`make measure-stages PROD=1` usa el código de la imagen del worker que construyó el último `make up-prod`: tras actualizar el repositorio, vuelve a levantar `make up-prod` antes de medir.

Para comprobar que están todos sin procesar nada:

```sh
make models-check PROD=1
```

Si falta un modelo de transcripción o de diarización, cada trabajo falla como `processing_unavailable`, se reintenta (esperas de 60 y 120 s) y termina en `failed`. Si falta o está dañado el GGUF del análisis, el trabajo falla sin reintentos. En ningún caso se sustituye por otro modelo ni por un resultado sintético. `INFERENCE_PIPELINE=fake`, que devuelve un resultado sintético, es solo para desarrollo ([README](../README.md#puesta-en-marcha)).

## 4. Purga del audio

La purga es automática, no tiene comando propio. El servicio `maintenance` hace un ciclo al arrancar y después cada `MAINTENANCE_INTERVAL_SECONDS` (60 por defecto):

- deja en `expired` los trabajos sin terminar cuyo audio ha vencido, que ya no se procesan;
- publica los resultados cuyo plazo de revisión ha vencido;
- borra el audio vencido, que conserva `AUDIO_RETENTION_DAYS` (14) desde su recepción ([RNF-02](PRD.md#10-requisitos-no-funcionales), [ADR-0004](ADR/0004-access-and-retention.md));
- borra los archivos de audio que la base de datos no conoce y que llevan más de una hora sin cambiar.

Un resultado ya terminado se conserva aunque se purgue su audio. Si un borrado falla, se registra (`audio deletion failed` u `orphan deletion failed`) y se reintenta en el ciclo siguiente. Al arrancar, el worker también caduca lo vencido antes de reclamar ningún trabajo, así que un equipo que ha estado apagado no procesa audio fuera de plazo.

Para comprobar la purga sin esperar 14 días, en un equipo de pruebas: pon en `backend/.env` `AUDIO_RETENTION_DAYS=0.001` (unos 86 segundos) y `MAINTENANCE_INTERVAL_SECONDS=5`, vuelve a levantar, sube una clase y para el worker (`make worker-down`) para que el trabajo quede sin terminar. En el siguiente ciclo, `maintenance` lo deja en `expired` y borra el audio. Después, restaura los valores y vuelve a levantar.

Para borrarlo todo, por ejemplo al retirar un equipo de demo, para el servicio con `make down-prod` y borra los volúmenes `app_db-data` y `app_audio-data` con `docker volume rm` (el prefijo es `COMPOSE_PROJECT_NAME`), y también `app_models-data` si el equipo no va a volver a procesar. Borra además las carpetas `backups/`, que con clases reales contiene datos personales, y `rehearsals/`. No se puede deshacer: guarda antes fuera del equipo la copia que vayas a necesitar.

## 5. Copia y restauración

### Qué incluye la copia

`make db-backup` copia la base de datos con `pg_dump` en `backups/coteach-<fecha UTC>.dump`, fuera de Git. Incluye las clases, sus participantes, los trabajos, los resultados con todas sus versiones y el estado de la revisión y la publicación, con su plazo.

No incluye el audio ni los modelos: los volúmenes `audio-data` y `models-data` no se copian nunca ([ADR-0004](ADR/0004-access-and-retention.md)). Tampoco los `.env` ni el `AUTH_SECRET`.

Con clases reales, la copia contiene transcripciones y nombres de participantes: trátala como un dato personal. Guárdala solo en el equipo o en un soporte cifrado, no la subas a ningún servicio y bórrala cuando deje de hacer falta. Las copias cifradas, programadas y con una política de conservación siguen pendientes de la retención que decida CoTeach ([ARCHITECTURE §6](ARCHITECTURE.md#6-datos-configuración-y-secretos)).

```sh
make db-backup
```

Haz una copia antes de cada actualización ([§6](#6-actualización)) y antes de restaurar otra.

### Restaurar

`make db-restore FILE=<copia>` sustituye **toda** la base de datos por la de la copia, también la de desarrollo, que es la misma. Necesita `db` en marcha y los contenedores de `backend`, `worker` y `maintenance` creados, aunque estén parados, y comprueba primero que el archivo es una copia válida. Después pide escribir `RESTORE`; cualquier otra respuesta lo cancela sin cambiar nada. Termina con `Database restored from …`.

```sh
make db-backup                                        # por si hay que volver al estado actual
make db-restore FILE=backups/coteach-20261210T180000Z.dump
```

Detiene `backend`, `worker` y `maintenance`, restaura la base y los vuelve a arrancar con la configuración que tenían: primero `backend`, que aplica las migraciones pendientes, y cuando responde en `/ready`, los otros dos. Si la restauración falla, la base queda como estaba y los servicios vuelven a arrancar.

### Efectos al arrancar

La restauración no tiene pasos propios para el audio ni para los plazos: los aplica el arranque normal ([§4](#4-purga-del-audio)).

- Los resultados cuyo plazo de revisión venció mientras tanto se publican en el primer ciclo de `maintenance`. El plazo se guarda con cada resultado al procesarlo, así que restaurar una copia antigua publica todo lo que estaba pendiente de revisión.
- Los trabajos sin terminar cuyo audio ha vencido quedan en `expired`.
- En otro equipo, sin el audio: los resultados terminados se consultan igual, un trabajo sin terminar falla con `processing_failed` y el audio del volumen que la copia no conoce se borra en cuanto lleva una hora sin cambiar.

## 6. Actualización

### Del servicio

Las versiones estables se publican en [Releases](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/releases); sus notas dicen qué cambia.

1. Espera a que no haya trabajos en cola ni en curso: la actualización reinicia el worker y el trabajo en curso volvería a empezar. Para verlos, cuenta los trabajos por estado; solo puede haber estados finales (`ready_for_review`, `published`, `failed` y `expired`):

   ```sh
   make jobs
   ```

2. Haz una copia: `make db-backup`.
3. Cambia a la nueva versión:

   ```sh
   git fetch --tags
   git switch --detach vX.Y.Z
   ```

4. Si las notas de la versión cambian una revisión de modelo, ejecuta `make models PROD=1` antes de levantar, para que el worker nuevo no reciba clases sin el modelo. Si cambian valores por defecto de algún `.env.example` (el de la raíz, `backend/` o `frontend/`), cópialos a tu `.env`: `make env` no toca un `.env` que ya existe, y el servicio usa lo que diga el tuyo.
5. Vuelve a levantar con `make up-prod`. Reconstruye las imágenes, y `backend` aplica las migraciones al arrancar, antes de que arranquen el worker y `maintenance`. Con modelos nuevos, el evento `stage model` del log del worker confirma la revisión de cada etapa.
6. Comprueba el arranque como en la [puesta en marcha](#2-puesta-en-marcha) y procesa una clase de prueba.

Si la versión nueva falla, vuelve a la anterior con la copia del paso 2. Las migraciones no se deshacen solas: el `backend` anterior no arranca sobre una base migrada por la nueva, y `make db-restore` no borra las tablas que la migración nueva haya creado, que harían fallar la siguiente actualización. Por eso la copia se restaura sobre una base vacía, en este orden. Se pierde lo que haya entrado después de la copia.

1. Para el servicio y borra el volumen de la base (comprueba antes que tienes la copia del paso 2):

   ```sh
   make down-prod
   docker volume rm app_db-data   # el prefijo es COMPOSE_PROJECT_NAME
   ```

2. Vuelve a la versión anterior y crea sus contenedores, pero arranca solo `db` y `backend`, que crea el esquema con las migraciones de esa versión. El worker y `maintenance` no deben arrancar sobre la base vacía: `maintenance` borraría el audio que no encuentra en ella.

   ```sh
   git switch --detach <versión anterior>
   docker compose -f compose.yaml -f compose.production.yaml up --build --no-start
   docker compose -f compose.yaml -f compose.production.yaml up -d backend
   ```

3. Restaura la copia: `make db-restore FILE=<copia del paso 2>`. Al terminar, el propio comando arranca `backend` y después el worker y `maintenance`, ya con la base restaurada.
4. Arranca la web con `make up-prod` y comprueba el arranque como en la [puesta en marcha](#2-puesta-en-marcha).

No restaures sin cambiar antes de versión: el `backend` nuevo volvería a migrar la base al arrancar.

### De los modelos, con evaluación previa

Los modelos y sus revisiones están fijados en el código (`MODEL_REVISION` en `backend/app/inference/transcription.py`, `diarization.py` y `pedagogical_model.py`), no en la configuración, así que cambiarlos es un cambio del servicio que llega en una versión nueva, nunca en el equipo de operación. Antes de cambiar uno:

- **Decisión técnica:** cambiar de modelo, y no solo de revisión, necesita un ADR que reemplace al vigente ([ADR-0003](ADR/0003-private-inference.md), [ADR-0006](ADR/0006-select-qwen3-8b-for-pedagogical-analysis.md)).
- **Evaluación de calidad:** para el análisis, el corpus sintético y la [rúbrica](evaluation/pedagogical-analysis-rubric.md), comparando con la evaluación que eligió el modelo actual ([evaluación en Kaggle](evaluation/kaggle-pedagogical-model-evaluation.md)); para transcripción y diarización, las métricas de [ARCHITECTURE §8](ARCHITECTURE.md#8-calidad-tests-ci-y-observabilidad). Los umbrales de aceptación siguen pendientes ([PRD §14](PRD.md#14-preguntas-abiertas)).
- **Recursos:** `make measure-stages AUDIO=<archivo>` (con `PROD=1` si es un equipo de operación) en el equipo de referencia, comparado con [ARCHITECTURE §7](ARCHITECTURE.md#7-entorno-local-y-operación). Un modelo que no cabe en la memoria de Docker no se adopta.

Con la versión publicada, se actualiza como cualquier otra, con `make models PROD=1` antes de levantar.

## 7. Diagnóstico

`make doctor` lo comprueba casi todo de una vez, sin cambiar nada ni mostrar datos de las clases: la memoria de Docker, los contenedores, si la API está lista y en qué dirección, el emisor de pruebas, los modelos, el disco y los trabajos fallidos. Marca con `ERROR` lo que impide funcionar y con `note` lo que conviene mirar. Para el detalle:

| Comprobación | Comando |
|---|---|
| Estado de los contenedores | `make ps` |
| La API está viva | `curl -fsS http://localhost:8000/health` |
| La API tiene la base de datos | `curl -fsS http://localhost:8000/ready` (503 si no) |
| Clases por estado | `make jobs` |
| Logs de todos los servicios | `make logs` |
| Logs del worker o de `maintenance` | `make worker-logs` / `make maintenance-logs` |
| Modelos preparados | `make models-check PROD=1` |

Los logs del worker y de `maintenance` son JSON, uno por línea, con marca de tiempo y sin audio, nombres, transcripciones ni tokens: esos se pueden compartir para pedir ayuda. `backend` escribe igual sus errores, junto a las líneas de texto de cada petición. Los de `db` y `frontend` son texto, y `make logs` los mezcla todos. Los eventos que sirven para seguir una clase, por su `job_id`, o un error de la API, por su `request_id`:

| Servicio | Evento | Qué indica |
|---|---|---|
| backend | `request failed` | Un error 5xx, con el `request_id` que recibió el cliente: `warning` si la base de datos no está disponible y `error` si es un fallo inesperado, con su tipo (`error_type`) y las líneas del código por las que pasó (`trace`) |
| worker | `stage model` | Al arrancar, el modelo, la revisión y el dispositivo de cada etapa |
| worker | `worker ready` | Ha arrancado; `count` son los trabajos a medias que ha devuelto a la cola |
| worker | `job claimed` | Empieza un trabajo, con su intento |
| worker | `job stage` / `job stage finished` | Empieza o termina una etapa, con su resultado y su duración en segundos |
| worker | `job ready for review` | El resultado está listo para la revisión docente |
| worker | `job will be retried` / `job failed` | Fallo transitorio con reintento, o fallo final, con su código |
| worker | `expired job result discarded` | El audio venció mientras se procesaba: el resultado se descarta |
| worker | `worker loop failed` | Error inesperado del bucle: revisa la base de datos y la memoria |
| maintenance | `maintenance ready` | Ha arrancado |
| maintenance | `maintenance cycle completed` | Un ciclo terminado |
| maintenance | `results published automatically` | Resultados publicados al vencer su plazo |
| maintenance | `audio deletion failed` / `orphan deletion failed` | Un borrado de audio ha fallado y se reintentará |

Problemas habituales:

- **`make up-prod` dice que falta `AUTH_SECRET`:** no está en el `.env` de la raíz ni en la shell ([§2](#2-puesta-en-marcha)).
- **Los trabajos terminan en `failed` con `processing_unavailable`:** faltan los modelos o no cabe uno en memoria. Comprueba los modelos y la memoria de Docker.
- **El worker se reinicia en mitad de una clase** (`docker inspect` da `OOMKilled` o el código 137): se ha quedado sin memoria. El trabajo vuelve a la cola al arrancar, pero solo hasta `MAX_ATTEMPTS` (3): después queda en `failed` con `processing_failed`. Una clase que termina así tras varios reinicios del worker no cabe en la memoria de Docker; dale más memoria o recórtala.
- **`worker` y `maintenance` no arrancan:** esperan a que `backend` esté `healthy`. Mira los logs de `backend` y de `db`.
- **`backend`, `worker` y `maintenance` no arrancan y `volume-owner` ha fallado:** al levantar, `make up-prod` ejecuta antes el servicio `volume-owner`, que da los volúmenes del audio y de los modelos al usuario de producción (uid 10001), también si los creó `make up` ([ARCHITECTURE §7](ARCHITECTURE.md#7-entorno-local-y-operación)). Mira su log con `docker compose -f compose.yaml -f compose.production.yaml logs volume-owner`.
- **La web no carga datos:** la API y la web deben ir en los puertos de `BACKEND_PORT` y `FRONTEND_PORT` con los que se construyó la web; si los cambias, vuelve a ejecutar `make up-prod`.

Los estados de un trabajo y los códigos de error están en el [contrato de la API](CONTRACTS/coteach-ai-api.md).

### Fallos del análisis

El análisis con Qwen3-8B es la etapa más larga y la que más memoria usa, y se ha probado con pocas clases: las tres reales y el debate del ensayo de E6, de hasta una hora ([ARCHITECTURE §7](ARCHITECTURE.md#7-entorno-local-y-operación)). Una clase con más texto por minuto, más larga o con una respuesta de Qwen fuera de lo habitual puede hacerlo fallar por tres valores de `backend/.env`, cuyos valores por defecto y su motivo están en `backend/.env.example`:

| Variable | Qué limita | Si se queda corta |
|---|---|---|
| `ANALYSIS_CONTEXT_TOKENS` | El contexto de llama-server: las instrucciones, el fragmento de transcripción y la respuesta | La clase se parte en más fragmentos, y tarda más |
| `ANALYSIS_MAX_TOKENS` | Los tokens de cada respuesta de Qwen | La respuesta se corta, el JSON queda incompleto y el trabajo falla con `processing_failed` («El análisis pedagógico generado no es válido.»), sin reintentos |
| `ANALYSIS_REQUEST_TIMEOUT_SECONDS` | La espera por cada respuesta | La espera vence y el trabajo falla con `processing_failed` («El análisis pedagógico ha agotado el tiempo disponible.»), sin reintentos |

Los tres están atados: `ANALYSIS_MAX_TOKENS` más `ANALYSIS_CONTEXT_OVERHEAD_TOKENS` (512) tiene que quedar por debajo de `ANALYSIS_CONTEXT_TOKENS`. Si no, ni `backend`, ni el worker, ni `maintenance` arrancan, porque los tres leen `backend/.env`. Y lo que se reserva a la respuesta se le quita al fragmento: subir `ANALYSIS_MAX_TOKENS` sin subir el contexto parte la clase en más fragmentos.

Los valores por defecto son los que terminaron todas las clases del ensayo. Si tu `backend/.env` se creó antes de que cambiaran, conserva los antiguos, que cortaban las clases de una hora: compáralo con `backend/.env.example` ([§6](#del-servicio)).

La memoria es el cuarto límite. El pico del worker es el de llama-server, y crece con el contexto. Si se pasa de la memoria de Docker, el sistema mata llama-server o el worker entero. Si mata llama-server, al arrancar o durante una respuesta, el trabajo se reintenta como `processing_unavailable` (en cambio, si llama-server no arranca porque el GGUF es incompatible o el puerto está ocupado, falla con `processing_failed`); y si mata el worker, el trabajo vuelve a la cola hasta agotar sus intentos ([problemas habituales](#7-diagnóstico)).

Si una clase falla en el análisis:

1. Averigua la causa. El log del worker da el `error_code` de `job failed` y si hubo reintentos con `processing_unavailable`; el mensaje del error, en la API o en la web, distingue la espera vencida de la respuesta cortada; y `docker inspect` dice si el worker murió por memoria (`OOMKilled`).
2. Ajusta en `backend/.env` el valor que corresponda: más `ANALYSIS_REQUEST_TIMEOUT_SECONDS` para la espera; más `ANALYSIS_MAX_TOKENS` para respuestas cortadas, respetando el margen de arriba; para la memoria, más memoria para Docker o, si no puede ser, menos `ANALYSIS_CONTEXT_TOKENS`, también con el margen. Vuelve a levantar con `make up-prod`.
3. Para probar el ajuste sin volver a pasar la clase por el servicio, mídela con `make measure-stages PROD=1 ... OUT=<carpeta>` y repite solo el análisis con `REUSE=1` y los valores nuevos ([§8](#medición-de-una-grabación-sin-la-api)): el informe da, por cada respuesta, sus segundos, por qué terminó y sus tokens.
4. Vuelve a subir la clase. Un trabajo en `failed` no se reintenta solo, y un envío con la misma `Idempotency-Key`, el mismo audio y los mismos metadatos devuelve el trabajo fallido: envíala sin clave o con otra. Desde la web no hace falta nada, porque no envía clave.

Si cambias algún valor, anota el cambio y el motivo: son los datos que faltan para fijar los valores por defecto con más clases.

## 8. Ensayo por lotes

Sirve para medir un equipo con la carga de un día antes de usarlo, o tras cambiar de equipo, de versión o de modelo. Funciona contra lo que esté levantado; está pensado para `make up-prod` y `make up-server`. Si el emisor de pruebas está apagado, firma el token con el `AUTH_SECRET` del servicio.

`make rehearse AUDIO_DIR=<carpeta>` envía por la API cada audio de la carpeta como una clase sintética, igual que lo haría CoTeach: sin nombres, con una referencia de consentimiento de ensayo y con 2 voces, o las que diga un `voices.json` opcional de la carpeta (`{"archivo.mp3": 4}`). Solo cuentan los archivos con extensión de audio admitida (`.mp3`, `.ogg`, `.opus`, `.m4a`, `.mp4`, `.webm`…). Espera a que todos los trabajos lleguen a un estado final o a `TIMEOUT_HOURS` (12 por defecto) y escribe en `rehearsals/<RUN>/` un `report.md` y un `report.json`, fuera de Git:

- por clase, numerada y nunca con el nombre de su archivo: la duración y el tamaño del audio, la espera en la cola, los segundos de cada etapa, los intentos, el estado y el código de error;
- por tanda y en total: los segundos de cálculo por minuto de audio, los minutos de audio por hora, el pico de memoria de cada contenedor y el crecimiento de la base de datos.

```sh
make rehearse AUDIO_DIR=../lote-noche-1 RUN=lote-diciembre
make rehearse AUDIO_DIR=../lote-noche-2 RUN=lote-diciembre   # se suma al mismo informe
```

- Las tandas con el mismo `RUN` (por defecto, la fecha del día en UTC) se acumulan en un solo informe, así que un lote largo se puede repartir en varias noches.
- Volver a enviar un audio no crea otra clase: la clave de idempotencia es el hash de su contenido.
- Una clase fallida no detiene el lote. Si vence el tiempo máximo, el informe guarda el último estado y el comando termina con error.
- Se niega a empezar si hay trabajos en cola o en curso, porque reinicia el worker para medir su pico de memoria. Ese pico se lee del cgroup del contenedor (`memory.peak`, con un kernel 5.19 o posterior, o `memory.max_usage_in_bytes` en cgroup v1); si no existe, el informe lo da como no disponible.
- Las clases del ensayo quedan en la base de datos como cualquier otra y su audio se purga a su plazo. Haz una copia antes si luego quieres volver al estado anterior.
- Usa solo audio que se pueda procesar: sintético, con licencia o con el consentimiento de quien habla. Las grabaciones de clases reales no se envían por la API, porque el servicio guardaría su transcripción y sus participantes; se miden aparte con `make measure-stages` ([abajo](#medición-de-una-grabación-sin-la-api)).

### Medición de una grabación sin la API

`make measure-stages AUDIO=<archivo> PROD=1` procesa una grabación con los modelos reales sin pasar por la API ni por la base de datos, cada etapa en su propio proceso dentro de la imagen del worker, con los modelos de `make models`, y solo imprime números: los segundos por minuto de audio y el pico de memoria de cada etapa, también del análisis. Es la forma de medir clases reales, que no deben pasar por la API. `DIARIZATION_MAX_SPEAKERS=<n>` es el tope de voces que busca la diarización (2 por defecto); el número de voces se sigue detectando.

Sin más, no guarda nada de la grabación. Con `OUT=<carpeta>` deja en `<carpeta>/<nombre del audio sin extensión>/` la transcripción con sus hablantes (`transcript.json`), el análisis (`analysis.json`), los números de cada etapa (`stages.json`) y la salida en bruto de la transcripción y la diarización (`phrases.json` y `turns.json`). Con `REUSE=1` reutiliza esas dos salidas y solo repite el análisis, por ejemplo con otros `ANALYSIS_CONTEXT_TOKENS`, `ANALYSIS_MAX_TOKENS` o `ANALYSIS_REQUEST_TIMEOUT_SECONDS`, que acepta en la línea de comandos; el resto de la configuración la lee de `backend/.env` ([fallos del análisis](#fallos-del-análisis)). Arranca su propio llama-server: con el servicio levantado, mide sin trabajos en curso, porque dos análisis a la vez no caben en 8 GB. Con clases reales esa carpeta contiene datos personales: ponla fuera del repositorio y no la subas a ningún sitio. Con `PROD=1`, el contenedor escribe en ella como el usuario del worker de producción (uid 10001): en Linux, esa carpeta tiene que poder escribirla ese usuario; en Windows y macOS con Docker Desktop no hace falta nada.

La API no acepta vídeo. `make extract-audio IN=<carpeta> OUT=<carpeta>`, que usa siempre la imagen de desarrollo del worker, saca el audio de cada vídeo (`.mp4`, `.mkv`, `.mov`, `.webm`) (también con la extensión en mayúsculas) a Opus mono en Ogg, sin tocar los originales y saltando los que ya están extraídos, así que se puede relanzar tras un fallo. Los dos comandos se niegan a escribir dentro del repositorio.

```sh
make extract-audio IN=../grabaciones OUT=../audio
make measure-stages PROD=1 AUDIO="../audio/clase 1.ogg" OUT=../resultados DIARIZATION_MAX_SPEAKERS=3
make measure-stages PROD=1 AUDIO="../audio/clase 1.ogg" OUT=../resultados REUSE=1 ANALYSIS_REQUEST_TIMEOUT_SECONDS=7200
```

## 9. Límites

- **Capacidad:** un worker procesa una clase cada vez. En el equipo de referencia, una clase cuesta casi el doble de lo que dura, así que diez clases de una hora caben en un día, pero no en una jornada. Las cifras y la capacidad diaria deducida están en [ARCHITECTURE §7](ARCHITECTURE.md#7-entorno-local-y-operación). No hay varios workers ni GPU ([ARCHITECTURE §11](ARCHITECTURE.md#11-preguntas-abiertas)).
- **Memoria:** con 8 GB para Docker, el análisis de una clase de una hora va cerca del límite, y clases más largas no se han medido ([fallos del análisis](#fallos-del-análisis)). Con 4 GB no puede procesar: solo sirve para enseñar lo ya procesado ([§10](#10-demo-local)).
- **Análisis:** probado con pocas clases; sus valores pueden necesitar ajuste ([fallos del análisis](#fallos-del-análisis)).
- **Audio admitido:** formatos, tamaño (150 MB) y duración (de 1 minuto a 2 horas) están en el [contrato de la API](CONTRACTS/coteach-ai-api.md).
- **Voces:** la diarización busca como máximo tantas voces como participantes tiene la clase.
- **Red:** con `make up-prod`, la API y la web solo escuchan en `127.0.0.1`, sin TLS ni dominio. Con `make up-server`, la API escucha en `API_BIND_ADDRESS`, también sin TLS. Solo la [demo pública](#11-demo-pública-en-azure) tiene dirección HTTPS, y no procesa audio de verdad ([ADR-0007](ADR/0007-deployment-targets.md)).
- **Identidad:** el emisor de pruebas es solo para demos; la integración con el de CoTeach sigue pendiente.
- **Copias:** manuales, sin cifrar y sin audio ([§5](#5-copia-y-restauración)).
- **Calidad:** no hay umbrales de calidad acordados para la transcripción ni el repaso ([PRD §14](PRD.md#14-preguntas-abiertas)); la revisión docente es la garantía.

## 10. Demo local

Procesar una clase cuesta casi el doble de lo que dura, así que la demo enseña clases ya procesadas y el plan B es restaurar una copia.

### Preparar

En el equipo que procesa (el de referencia u otro con memoria suficiente), con la versión que se va a enseñar:

1. Fija en `backend/.env` un `REVIEW_PERIOD_HOURS` que llegue más allá del día de la demo, contando desde que se procesan las clases (por ejemplo, 168 para una semana), y vuelve a levantar con `AUTH_DEV_ISSUER=true` y `make up-prod`. El plazo se guarda con cada resultado al procesarlo: cambiarlo después no afecta a las clases ya procesadas.
2. Sube las clases de la demo desde la web con la docente de prueba. Usa solo audio sintético o grabaciones públicas, como un debate publicado; las clases reales nunca entran en la base de datos de la demo ([ARCHITECTURE §6](ARCHITECTURE.md#6-datos-configuración-y-secretos)).
3. Deja cada clase en el estado que quieras enseñar: pendientes de revisión, una corregida y aprobada... Para enseñar una publicada al vencer el plazo, procésala antes con un plazo corto y espera a que `maintenance` la publique.
4. Copia el estado: `make db-backup`. Guarda el archivo de `backups/` fuera del repositorio, y una segunda copia en otro soporte si la demo es en otro equipo.
5. Ensaya el plan B: restaura la copia ([§5](#5-copia-y-restauración)) y comprueba en la web que se ve igual que antes.

### Presentar

- **En el mismo equipo:** el servicio levantado con `AUTH_DEV_ISSUER=true` y `make up-prod`. Si algo se tuerce durante la demo, restaura la copia.
- **En otro equipo:** clona la misma versión, sigue la [puesta en marcha](#2-puesta-en-marcha) sin preparar los modelos si no vas a procesar, y restaura la copia. El audio no viaja con la copia: se ven las transcripciones, los repasos y su estado, pero las clases sin terminar no se pueden procesar. Un equipo con 4 GB para Docker sirve así, sin subir clases en directo.
- **Fechas:** si la copia se restaura después del plazo de revisión de sus clases, se publican al arrancar. Por eso el plazo se alarga en el paso 1.

Al terminar, borra la copia y los datos de demo que no vayas a conservar ([§4](#4-purga-del-audio)).

## 11. Demo pública en Azure

Una máquina virtual con la web, la API y las clases de ejemplo, en una dirección HTTPS que cualquiera puede abrir ([ADR-0007](ADR/0007-deployment-targets.md)). No lleva modelos: cada subida pasa por las etapas en unos segundos y termina con el mismo resultado de ejemplo. Cualquiera puede entrar con los usuarios de prueba y cambiar las clases, así que aquí nunca van clases reales, y la máquina se enciende solo para las presentaciones.

### Probarla antes en local

Usa su propio proyecto de Compose (`coteach-demo`), con sus volúmenes: no toca los datos de `make up-prod` y los dos pueden estar levantados a la vez. Necesita libres los puertos 80 y 443.

```sh
make up-demo
make demo-reset FILE=backups/<copia>.dump
```

La copia se prepara como en la [demo local](#preparar). La web queda en `https://localhost`; el navegador avisa del certificado, que en local lo firma la propia demo. `make down-demo` la para y conserva sus datos.

### Crear la máquina

Los pasos son los de Azure. Vale también cualquier otro proveedor que alquile un servidor con Ubuntu 24.04 y 4 GB de memoria: solo cambian los nombres de las pantallas. Si no da un nombre DNS para la dirección IP, usa un dominio propio que apunte a ella, porque Caddy lo necesita para pedir el certificado.

En el [portal de Azure](https://portal.azure.com), con una suscripción que tenga crédito, como [Azure for Students](https://azure.microsoft.com/free/students):

1. Crea una máquina virtual con **Ubuntu Server 24.04 LTS (x64)** y unos 4 GB de memoria, por ejemplo `Standard_B2s`. Si la suscripción no permite esa región o ese tamaño, elige otros parecidos. Sin modelos, los contenedores usan unos 200 MB; el resto es para construir las imágenes.
2. Entra con **clave SSH**, no con contraseña.
3. En la red, abre los puertos **80** y **443** a todo el mundo, y el **22** solo a tu dirección IP. Ninguno más.
4. Cuando esté creada, ponle un **nombre DNS** a su dirección IP pública. Quedará algo como `coteach-demo.spaincentral.cloudapp.azure.com`.
5. Programa el **apagado automático** diario, por si se te olvida apagarla.

### Desplegar

1. Entra por SSH e instala Git, `make`, `curl`, `openssl` y Docker con Compose, siguiendo la [guía de Docker para Ubuntu](https://docs.docker.com/engine/install/ubuntu/). Añade tu usuario al grupo `docker` y vuelve a entrar.
2. Clona la versión que vas a enseñar y levántala con el nombre DNS de la máquina. La primera vez crea `.env.demo` con sus propios secretos; no lo copies a ningún archivo versionado:

   ```sh
   git clone https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final.git coteach-ai
   cd coteach-ai
   git switch --detach vX.Y.Z
   make up-demo DEMO_DOMAIN=<nombre DNS>
   ```

3. Desde tu equipo, lleva la copia de la base de datos, que no está en Git:

   ```sh
   scp backups/<copia>.dump <usuario>@<nombre DNS>:coteach-ai/
   ```

4. En la máquina, carga la copia: `make demo-reset FILE=<copia>.dump`.
5. Desde otro equipo, abre `https://<nombre DNS>`, entra con los tres usuarios de prueba y sube un audio de al menos un minuto y como mucho 25 MB que no sea de una persona. Si el certificado no es válido, comprueba que los puertos 80 y 443 están abiertos y repite `make up-demo DEMO_DOMAIN=<nombre DNS>`, que corrige el nombre. Conserva `.env.demo`: la base de datos ya creada solo acepta su contraseña.

### Encender, restablecer y apagar

- **Antes de una presentación:** enciende la máquina en el portal. Los servicios arrancan solos.
- **Después:** ejecuta `make demo-reset FILE=<copia>.dump`, que devuelve las clases a su estado inicial y borra los audios que se hayan subido. No pide confirmación y solo afecta a la demo. Hazlo también si alguien llena la lista a base de subidas: no hay límite de cuántas se envían. Si llegan a llenar el disco, el comando no tendrá espacio para restaurar: crea otra máquina, porque en esta no hay nada que conservar.
- **Para dejar de pagar el cálculo:** detén la máquina **desde el portal** hasta que aparezca como *desasignada*. Apagarla desde dentro sigue cobrando. El disco y la dirección IP cuestan aunque esté detenida.
- **Para actualizarla:** `git fetch --tags`, `git switch --detach vX.Y.Z` y `make up-demo`. Si la versión nueva trae migraciones (archivos nuevos en `backend/migrations/versions/`), prepara con ella una copia nueva antes de volver a restablecer: `make demo-reset` no quita las tablas que la copia antigua no conoce, y el backend podría no arrancar ([§6](#6-actualización)).
- **Cuando ya no haga falta:** borra el grupo de recursos entero en el portal, para que no quede nada cobrando.
