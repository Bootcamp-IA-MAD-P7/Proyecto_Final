# CoTeach-AI

CoTeach-AI es un servicio de inteligencia artificial para CoTeach que procesa grabaciones de clases de idiomas y genera transcripciones, identificación de participantes y análisis pedagógicos para profesores y alumnos. Más contexto en [`docs/PRD.md`](docs/PRD.md).

## Estado

El trabajo se sigue en [GitHub Issues](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues) y las versiones se publican en [Releases](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/releases).

## Puesta en marcha

### Herramientas

- **Docker** y **make**. En Linux y macOS, instala `make` con el gestor de paquetes de tu sistema. En Windows 11 puedes trabajar directamente con Git Bash; instala GNU Make 4.4.1 desde PowerShell o Símbolo del sistema:

  ```powershell
  winget install --id ezwinports.make --exact --source winget
  ```

  Abre una nueva terminal Git Bash y comprueba la instalación:

  ```sh
  make --version
  ```

  Si Git Bash no encuentra `make`, localiza `make.exe` dentro de `%LOCALAPPDATA%\Microsoft\WinGet\Packages`, añade a `~/.bashrc` la carpeta que lo contiene y abre otra terminal:

  ```sh
  export PATH="<carpeta-que-contiene-make.exe>:$PATH"
  ```

  WSL2 es una alternativa si el equipo ya la utiliza: permite trabajar con `make`, Bash y Docker desde un entorno Linux, pero no es obligatoria para usar esta plantilla en Windows.
- **GitHub CLI** 2.94 o superior (las anteriores no tienen `--parent` ni `--blocked-by`), autenticado con permiso de escritura en Issues, etiquetas y PRs. Inicia sesión con `gh auth login` y compruébala con:

  ```sh
  gh auth status
  ```
- **Node.js** 22.20 o superior y **OpenSpec**, en la versión fijada en `.github/workflows/ci.yml` (`OPENSPEC_VERSION`). La primera vez en cada máquina, elige también el perfil con las etapas que usa este flujo, `verify` incluida:

  ```sh
  npm install -g @fission-ai/openspec@2.1.0
  openspec config set profile custom
  openspec config set workflows '["propose","explore","apply","update","verify","sync","archive"]'
  ```

Al adoptar la plantilla, genera las skills de OpenSpec para OpenCode y Codex:

```sh
openspec init --tools opencode,codex --scope project
```

Las skills quedan en `.agents/skills/` y se versionan con el proyecto. En clones posteriores, si ya están presentes y actualizadas, no hace falta volver a inicializarlas. Lo que necesita cada servicio en local está en [docs/ARCHITECTURE.md §7](docs/ARCHITECTURE.md#7-entorno-local-y-operación).

Comprueba las herramientas antes de continuar:

```sh
git --version
make --version
docker --version
gh auth status
node --version
npm --version
openspec --version
```

### Herramientas de IA

Las reglas están en [`AGENTS.md`](AGENTS.md); los procedimientos, en las skills de [`.agents/skills/`](.agents/skills/), y los subagentes, en [`.agents/agents/`](.agents/agents/). Cada herramienta tiene su adaptador, con sus subagentes y sus permisos:

| Herramienta | Instrucciones y skills | Subagentes | Permisos |
|---|---|---|---|
| OpenCode | `AGENTS.md` y `.agents/skills/` | `.opencode/agents/` | `opencode.jsonc` |
| Codex | `AGENTS.md` y `.agents/skills/` | `.codex/agents/` | `.codex/rules/`, si marcas el proyecto como de confianza |
| Claude Code | `CLAUDE.md` y `.claude/skills/` | `.claude/agents/` | `.claude/settings.json` |

Claude Code no lee `AGENTS.md` ni `.agents/skills/`: si lo usas, crea un `CLAUDE.md` con la línea `@AGENTS.md` y ejecuta `make claude-skills`, que copia las skills a `.claude/skills/`. Vuelve a ejecutarlo cuando cambien.

Los permisos impiden que la IA mergee PRs, haga push a `main`, fuerce un push o publique tags y releases, y le hacen pedir confirmación antes de un push a `dev` ([AGENTS §3](AGENTS.md#3-autonomía-y-límites)). Son archivos del repositorio: solo aplican al trabajar en él y no cambian tu configuración global. Son un freno para la IA, no una barrera; la protección real es la de las ramas en GitHub ([CONTRIBUTING §3](CONTRIBUTING.md#protección-de-ramas)).

### Arranque

Tras instalar las herramientas, configurar OpenSpec e inicializar sus skills, prepara el clon:

```sh
make setup   # prepara el clon: hooks de git, archivos .env e instalación
make up      # levanta todo con Docker
make help    # todos los comandos
```

### Demo en local

`make up` levanta `backend`, `worker`, `maintenance`, `frontend` y `db` en modo desarrollo. La web queda en <http://localhost:5173> y la API en <http://localhost:8000>. Entra con un usuario de prueba (el docente puede subir clases), sube un audio admitido por el [contrato](docs/CONTRACTS/coteach-ai-api.md) y sigue su avance hasta la transcripción por persona hablante y el análisis pedagógico pendiente de revisión docente. Antes de la primera clase hay que descargar los modelos (abajo).

Con la configuración de producción, backend, worker y maintenance requieren un `AUTH_SECRET` propio de al menos 32 caracteres; no aceptan el secreto documentado para desarrollo. Guárdalo solo en el `.env` sin versionar de este clon o pásalo desde la shell. Puedes generar uno localmente sin mostrarlo con `openssl rand -hex 32`. El emisor de tokens de prueba está apagado; para una demo local, actívalo de forma explícita al levantarla. La web queda en el puerto `FRONTEND_PORT` del `.env` de la raíz (5173 en el de ejemplo; 8080 si no está):

```sh
AUTH_SECRET="$(openssl rand -hex 32)" AUTH_DEV_ISSUER=true make up-prod
make down-prod
```

#### Modelos de inferencia

El worker transcribe con faster-whisper `small`, diariza con pyannote Community-1 y genera el repaso con Qwen3-8B Q4_K_M mediante llama.cpp, en CPU y sin red: lee los modelos del volumen privado `models-data` (`MODELS_DIR`, `/app/data/models`) y nunca los descarga mientras procesa una clase ([ADR-0003](docs/ADR/0003-private-inference.md), [ADR-0006](docs/ADR/0006-select-qwen3-8b-for-pedagogical-analysis.md)). Su imagen (objetivo `worker` del `Dockerfile` de `backend`) lleva PyTorch para CPU y llama.cpp, así que el primer `make up` tarda varios minutos más. Para preparar los modelos, una vez por equipo:

1. Crea una cuenta en [Hugging Face](https://huggingface.co), abre [pyannote/speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1) y acepta sus condiciones de uso.
2. Crea un token de lectura en <https://huggingface.co/settings/tokens> y ponlo en `backend/.env` como `HF_TOKEN=...`. Ese archivo no se versiona ni entra en ninguna imagen. Compose pasa al worker `HF_TOKEN` vacío; en desarrollo `backend/` está montado en el contenedor, y de ahí lo lee `make models`, pero el worker no lo usa al procesar. Con `make up-prod`, el worker no tiene el archivo.
3. Ejecuta `make models`: descarga y verifica las revisiones fijadas de los modelos al volumen, incluido el GGUF de Qwen3-8B. Solo hace falta repetirlo si cambia una revisión o borras el volumen.

Si falta un modelo de ASR o diarización, el trabajo falla temporalmente como `processing_unavailable`, agota sus intentos (esperas de 60 y 120 s) y termina en `failed`. Un GGUF pedagógico ausente, corrupto o incompatible es una configuración permanente y falla sin reintento inútil; no se sustituye por otro modelo ni contenido sintético. Para trabajar sin modelos, por ejemplo en el frontend, pon `INFERENCE_PIPELINE=fake` en `backend/.env` y vuelve a levantar con `make up`: el worker devuelve el resultado sintético del walking skeleton. La configuración, límites y evidencias técnicas del análisis están en [la guía del worker](docs/evaluation/pedagogical-analysis-worker.md).

#### Prueba de extremo a extremo

La prueba E2E recorre la demo con Playwright en tu equipo, contra lo que esté levantado con `make up-e2e` y con los modelos descargados. `make up-e2e` es `make up` con `compose.e2e.yaml`: un plazo de revisión de 3 minutos, un ciclo de `maintenance` de 5 segundos y los usuarios sintéticos de la prueba, incluido un alumno que no participa en ninguna clase (`demo-other-student`, «Estudiante de otra clase» en la web). Antes de abrir el navegador, `make e2e` comprueba que los modelos están en el volumen y genera con espeak-ng una lección sintética de dos voces que se turnan (`backend/scripts/pedagogical-two-voices.sh`, en la imagen de desarrollo del worker). Ese audio no se versiona ni contiene datos reales.

La prueba sube esa lección dos veces. En la primera, la docente revisa el repaso, corrige el resumen, asigna una voz al alumno y aprueba; el alumno participante ve exactamente la versión aprobada, y el de otra clase ni la ve ni la abre. La segunda nadie la revisa: `maintenance` la publica al vencer el plazo y el alumno la ve como publicada. Sube también un tono sin voz y un archivo que no es audio. En CPU, cada clase tarda unos minutos y la prueba entera, unos 15.

```sh
make e2e-install   # una vez por equipo: descarga Chromium
make up-e2e        # plazo de revisión corto; vuelve a make up al terminar
make e2e           # con los puertos del .env de la raíz
```

#### Ensayo por lotes

`make rehearse AUDIO_DIR=<carpeta>` envía por la API cada audio de una carpeta como una clase sintética, igual que lo haría CoTeach: sin nombres, con una referencia de consentimiento de ensayo y con 2 voces, o las que diga un `voices.json` opcional de la carpeta (`{"archivo.mp3": 4}`). Espera a que todos los trabajos lleguen a un estado final o a `TIMEOUT_HOURS` (12 por defecto) y escribe en `rehearsals/<RUN>/` un `report.md` y un `report.json` solo con números, estados y códigos: por clase, la duración y el tamaño del audio, la espera en la cola, los segundos de cada etapa, los intentos y el estado; por tanda y en total, los segundos de cálculo por minuto de audio, los minutos de audio por hora, el pico de memoria de cada contenedor y el crecimiento de la base de datos. Las clases figuran con un número, nunca con el nombre de su archivo, y `rehearsals/` no se versiona.

Las tandas con el mismo `RUN` (por defecto, la fecha del día en UTC) se acumulan en un solo informe, así que un lote largo se puede repartir, por ejemplo, en noches de dos o tres clases. Volver a enviar un audio no crea otra clase: la clave de idempotencia es el hash de su contenido. Una clase fallida no detiene el lote, y si vence el tiempo máximo el informe guarda el último estado y el comando termina con error. Se niega a empezar si hay trabajos en cola o en curso (por ejemplo, el de una tanda que agotó su tiempo), porque reinicia el worker para medir su pico de memoria. Ese pico se lee del cgroup del contenedor (`memory.peak`, que necesita un kernel 5.19 o posterior, o `memory.max_usage_in_bytes` en cgroup v1); si no existe, el informe lo da como no disponible. Solo cuentan los archivos con extensión de audio admitida (`.mp3`, `.ogg`, `.opus`, `.m4a`, `.mp4`, `.webm`…). Está pensado para `make up-prod` con `AUTH_DEV_ISSUER=true` (el emisor de pruebas da el token, que el ensayo renueva solo); con `make up` e `INFERENCE_PIPELINE=fake` sirve para probarlo en cualquier equipo.

```sh
make rehearse AUDIO_DIR=../lote-noche-1 RUN=lote-diciembre
make rehearse AUDIO_DIR=../lote-noche-2 RUN=lote-diciembre   # se suma al mismo informe
```

#### Medición de una grabación sin la API

`make measure-stages AUDIO=<archivo>` procesa una grabación con los modelos reales (`make models`) sin pasar por la API ni por la base de datos, y solo imprime números: segundos por minuto de audio y pico de memoria de cada etapa, también del análisis. `DIARIZATION_MAX_SPEAKERS` es el tope de voces que busca la diarización (2 por defecto). Sin más, no guarda nada de la grabación. Con `OUT=<carpeta>`, deja en `<carpeta>/<nombre del audio>/` la transcripción con sus hablantes (`transcript.json`), el análisis (`analysis.json`) y los números de cada etapa (`stages.json`), para revisar el resultado, además de la salida en bruto de la transcripción y la diarización (`phrases.json` y `turns.json`). Con `REUSE=1` se reutilizan esas dos salidas de una ejecución anterior y solo se repite el análisis, por ejemplo con otro `ANALYSIS_MAX_TOKENS`, `ANALYSIS_CONTEXT_TOKENS` o `ANALYSIS_REQUEST_TIMEOUT_SECONDS` (el tiempo máximo de cada respuesta de Qwen, como en el worker). Los números del análisis incluyen, por cada respuesta de Qwen, sus segundos, por qué terminó y sus tokens, también si el análisis falla. Con clases reales esa carpeta contiene datos personales: ponla fuera del repositorio y no la subas a ningún sitio.

La API no acepta vídeo. `make extract-audio IN=<carpeta> OUT=<carpeta>` saca el audio de cada vídeo (`.mp4`, `.mkv`, `.mov`, `.webm`, también en mayúsculas) a Opus mono en Ogg, sin tocar los originales y saltando los que ya están extraídos. Los dos comandos se niegan a escribir dentro del repositorio.

```sh
make extract-audio IN=../grabaciones OUT=../audio
make measure-stages AUDIO="../audio/clase 1.ogg" OUT=../resultados DIARIZATION_MAX_SPEAKERS=3
```

El audio original se guarda en el volumen con nombre `audio-data`, montado en `/app/data/audio` en `backend`, `worker` y `maintenance`. No está dentro de Git ni se incluye en copias de seguridad. Con `make up` o `make up-prod`, la ruta del montaje la fija `AUDIO_STORAGE_DIR` en el `.env` de la raíz, como ruta absoluta dentro del contenedor; el mismo valor se pasa a los tres servicios. La imagen de producción solo prepara permisos para la ruta por defecto `/app/data/audio`: si se cambia, hay que asegurar que el nuevo punto de montaje sea escribible por el usuario `app` (uid 10001). `backend/.env` sigue usando `data/audio` para ejecutar el servicio sin Compose. El plazo de conservación se configura con `AUDIO_RETENTION_DAYS` en `backend/.env`.

Para comprobar la purga sin esperar 14 días, edita `backend/.env` con `AUDIO_RETENTION_DAYS=0.001` (unas 86 segundos) y `MAINTENANCE_INTERVAL_SECONDS=5`, y levanta de nuevo con `make up`. Sube una clase y detén el worker (`docker compose stop worker`) para que el trabajo quede sin terminar: en el siguiente ciclo, `maintenance` lo deja en `expired` y borra el audio del volumen. Recuerda restaurar los valores después. La web y la API no fijan ese plazo: el servicio es quien decide.

## Contribuir

- [`WORKFLOW.md`](WORKFLOW.md): el flujo de trabajo de principio a fin y el mapa de documentación.
- [`CONTRIBUTING.md`](CONTRIBUTING.md): ramas, commits, Issues, PRs y versiones.
- [`AGENTS.md`](AGENTS.md): instrucciones para agentes de IA.

## Licencia

Sin licencia definida.
