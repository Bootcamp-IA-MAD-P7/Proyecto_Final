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

`make up` levanta `backend`, `worker`, `maintenance`, `frontend` y `db` en modo desarrollo. La web queda en <http://localhost:5173> y la API en <http://localhost:8000>. Entra con un usuario de prueba (el docente puede subir clases), sube un audio admitido por el [contrato](docs/CONTRACTS/coteach-ai-api.md) y sigue su avance hasta la transcripción por persona hablante y el análisis pedagógico pendiente de revisión docente. Antes de la primera clase hay que preparar los modelos (abajo).

La configuración de producción (`make up-prod`), con la que se hacen las demos y opera el servicio, está en la [guía de operación](docs/OPERATIONS.md#2-puesta-en-marcha), junto con la purga del audio, las copias de la base de datos, la actualización, el diagnóstico, el ensayo por lotes y cómo preparar una demo.

#### Modelos de inferencia

El worker transcribe, diariza y genera el repaso con modelos que se descargan una vez por equipo con `make models` en un volumen privado; los pasos, con el token de Hugging Face que necesita la diarización, están en la [guía de operación](docs/OPERATIONS.md#3-modelos-de-inferencia). La imagen del worker lleva PyTorch para CPU y llama.cpp, así que el primer `make up` tarda varios minutos más.

Para trabajar sin modelos, por ejemplo en el frontend, pon `INFERENCE_PIPELINE=fake` en `backend/.env` y vuelve a levantar con `make up`: el worker devuelve el resultado sintético del walking skeleton. La configuración, límites y evidencias técnicas del análisis están en [la guía del worker](docs/evaluation/pedagogical-analysis-worker.md).

#### Prueba de extremo a extremo

La prueba E2E recorre la demo con Playwright en tu equipo, contra lo que esté levantado con `make up-e2e` y con los modelos descargados. `make up-e2e` es `make up` con `compose.e2e.yaml`: un plazo de revisión de 3 minutos, un ciclo de `maintenance` de 5 segundos y los usuarios sintéticos de la prueba, incluido un alumno que no participa en ninguna clase (`demo-other-student`, «Estudiante de otra clase» en la web). Antes de abrir el navegador, `make e2e` comprueba que los modelos están en el volumen y genera con espeak-ng una lección sintética de dos voces que se turnan (`backend/scripts/pedagogical-two-voices.sh`, en la imagen de desarrollo del worker). Ese audio no se versiona ni contiene datos reales.

La prueba sube esa lección dos veces. En la primera, la docente revisa el repaso, corrige el resumen, asigna una voz al alumno y aprueba; el alumno participante ve exactamente la versión aprobada, y el de otra clase ni la ve ni la abre. La segunda nadie la revisa: `maintenance` la publica al vencer el plazo y el alumno la ve como publicada. Sube también un tono sin voz y un archivo que no es audio. En CPU, cada clase tarda unos minutos y la prueba entera, unos 15.

```sh
make e2e-install   # una vez por equipo: descarga Chromium
make up-e2e        # plazo de revisión corto; vuelve a make up al terminar
make e2e           # con los puertos del .env de la raíz
```

Para probar las imágenes de producción, como en el equipo de la demo, levanta `make up-prod-e2e` (`make up-prod` con `compose.e2e.yaml`; necesita `AUTH_SECRET` en el `.env` de la raíz) y ejecuta `make e2e PROD=1`, que busca la web en el puerto 8080 salvo que `FRONTEND_PORT` diga otro (el `.env.example` trae 5173, y entonces la web de producción también escucha ahí). La prueba sube sus clases a la misma base de datos que la demo: ejecútala antes de preparar las clases de una demo, o restaura después su copia. Al terminar, vuelve a `make up-prod`, que recupera los plazos normales y reconstruye las imágenes de producción.

#### Ensayo por lotes, audio y copias

`make rehearse` (ensayo por lotes con informe numérico), `make measure-stages` y `make extract-audio` (medición de una grabación sin la API), la purga del audio y cómo comprobarla, y `make db-backup` y `make db-restore` están en la [guía de operación](docs/OPERATIONS.md). Con `make up` e `INFERENCE_PIPELINE=fake`, el ensayo sirve para probarlo en cualquier equipo. Dónde vive el audio y cómo se configura su volumen está en [ARCHITECTURE §7](docs/ARCHITECTURE.md#7-entorno-local-y-operación); para ejecutar el servicio sin Compose, `backend/.env` usa `data/audio`.

## Contribuir

- [`WORKFLOW.md`](WORKFLOW.md): el flujo de trabajo de principio a fin y el mapa de documentación.
- [`CONTRIBUTING.md`](CONTRIBUTING.md): ramas, commits, Issues, PRs y versiones.
- [`AGENTS.md`](AGENTS.md): instrucciones para agentes de IA.

## Licencia

Sin licencia definida.
