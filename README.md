# CoTeach-AI

CoTeach-AI es un servicio de inteligencia artificial para [CoTeach](docs/PRD.md#3-usuarios-y-partes-interesadas) que procesa grabaciones de clases particulares de idiomas. De cada clase produce:

- la **transcripción**, separada por persona hablante y con marcas de tiempo;
- un **repaso pedagógico** por categorías (vocabulario, gramática, errores y correcciones, aciertos, conceptos y dudas) y un resumen general.

El profesorado lo corrige y lo aprueba antes de que lo vea el alumnado. Si nadie lo revisa, se publica solo al vencer un plazo configurable. Los modelos se ejecutan en el propio equipo, sin enviar el audio a terceros, y el audio original se borra a los 14 días.

Qué hace y por qué está en el [PRD](docs/PRD.md); cómo está construido, en [ARCHITECTURE](docs/ARCHITECTURE.md).

## Componentes

| Servicio | Qué hace |
|---|---|
| `backend` | API REST (FastAPI): recibe las clases y entrega los resultados. Es la vía de integración con CoTeach ([contrato](docs/CONTRACTS/coteach-ai-api.md)) |
| `worker` | Transcribe, separa las voces y genera el repaso, una clase cada vez |
| `maintenance` | Publica los resultados vencidos y borra el audio caducado |
| `db` | PostgreSQL |
| `frontend` | Web de demostración (React). Solo sirve para enseñar el servicio: CoTeach usará su propia plataforma |

## Qué quieres hacer

| Objetivo | Dónde |
|---|---|
| Levantarlo en tu equipo para desarrollar | [Puesta en marcha](#puesta-en-marcha) |
| Instalarlo y operarlo con la configuración de producción | [Guía de operación](docs/OPERATIONS.md) |
| Preparar una demo en un equipo | [Guía de operación §10](docs/OPERATIONS.md#10-demo-local) |
| Publicar la demo en internet | [Guía de operación §11](docs/OPERATIONS.md#11-demo-pública-en-azure) |
| Integrarse con la API | [Guía de integración](docs/CONTRACTS/coteach-integration.md) y [contrato](docs/CONTRACTS/coteach-ai-api.md) |
| Contribuir | [CONTRIBUTING](CONTRIBUTING.md) y [WORKFLOW](WORKFLOW.md) |

Las versiones se publican en [Releases](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/releases) y el trabajo se sigue en [Issues](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues).

## Puesta en marcha

Para levantarlo bastan Git, Docker con Compose y `make` ([cómo instalar `make` en Windows](#herramientas)). En Windows, usa Git Bash.

```sh
git clone https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final.git
cd Proyecto_Final
make env   # crea los .env a partir de sus ejemplos
```

Elige cómo se procesan las clases:

- **Sin modelos**, para trabajar en la web o en la API: pon `INFERENCE_PIPELINE=fake` en `backend/.env`. El worker devuelve siempre el mismo resultado de ejemplo en unos segundos.
- **Con los modelos reales:** descárgalos una vez con `make models` (sin `PROD=1`, que es para la configuración de producción). Necesita un token de Hugging Face y al menos 8 GB de memoria para Docker ([requisitos](docs/OPERATIONS.md#1-requisitos-del-equipo) y [modelos](docs/OPERATIONS.md#3-modelos-de-inferencia)).

Y levántalo:

```sh
make up
```

La primera vez construye las imágenes y tarda varios minutos. Después, la web queda en <http://localhost:5173> y la API en <http://localhost:8000>. Entra con la docente de prueba, sube un audio comprimido de al menos un minuto (MP3, M4A u Opus) y sigue su avance hasta el resultado. `make down` lo para y conserva los datos.

`make help` lista todos los comandos, agrupados por tarea.

## Desarrollo

### Herramientas

- **Docker** y **make**. En Linux y macOS, instala `make` con el gestor de paquetes de tu sistema. En Windows 11, instala GNU Make desde PowerShell y abre otra terminal Git Bash:

  ```powershell
  winget install --id ezwinports.make --exact --source winget
  ```

  Si Git Bash no encuentra `make`, localiza `make.exe` dentro de `%LOCALAPPDATA%\Microsoft\WinGet\Packages`, añade a `~/.bashrc` la carpeta que lo contiene y abre otra terminal:

  ```sh
  export PATH="<carpeta-que-contiene-make.exe>:$PATH"
  ```

- **Python 3.11**, con un entorno virtual activo, **FFmpeg** y **Node.js 24**, para ejecutar las pruebas y los linters fuera de Docker. En Windows, el entorno virtual no trae `python3`: añade `PYTHON=python` a los comandos, por ejemplo `make setup PYTHON=python`.
- **GitHub CLI** 2.94 o superior, con la sesión iniciada (`gh auth login`) y permiso de escritura en Issues, etiquetas y PRs.
- **OpenSpec**, en la versión fijada en `.github/workflows/ci.yml` (`OPENSPEC_VERSION`). La primera vez en cada equipo, elige también el perfil con las etapas que usa este flujo:

  ```sh
  npm install -g @fission-ai/openspec@2.1.0
  openspec config set profile custom
  openspec config set workflows '["propose","explore","apply","update","verify","sync","archive"]'
  ```

Con las herramientas instaladas, prepara el clon y pasa las comprobaciones:

```sh
make setup   # hooks de git, archivos .env y dependencias de cada servicio
make test    # pruebas de cada servicio
make lint    # linters y tipos
make ci      # lo mismo que el job Servicios del CI, en Docker
```

Sin FFmpeg o sin una base de datos en `TEST_DATABASE_URL` (`backend/.env`), `make test` salta las pruebas que los necesitan. `make ci` las ejecuta todas.

### Prueba de extremo a extremo

Recorre la web con Playwright contra el servicio levantado y con los modelos descargados. Genera una clase sintética de dos voces, la corrige, la aprueba y comprueba qué ve cada alumno; después comprueba que otra clase sin revisar se publica sola. En CPU tarda unos 15 minutos y no corre en el CI.

```sh
make e2e-install   # una vez por equipo: descarga Chromium
make up-e2e        # como make up, con plazos cortos
make e2e
make up            # recupera los plazos normales
```

Para probar las imágenes de producción, usa `make up-prod-e2e` (necesita `AUTH_SECRET` en el `.env` de la raíz) y `make e2e PROD=1`, y vuelve después a `make up-prod`. La prueba deja sus clases en la misma base de datos: no la ejecutes sobre una demo preparada sin tener una copia.

### Herramientas de IA

Las reglas están en [`AGENTS.md`](AGENTS.md); los procedimientos, en las skills de [`.agents/skills/`](.agents/skills/), y los subagentes, en [`.agents/agents/`](.agents/agents/). Cada herramienta tiene su adaptador, con sus subagentes y sus permisos:

| Herramienta | Instrucciones y skills | Subagentes | Permisos |
|---|---|---|---|
| OpenCode | `AGENTS.md` y `.agents/skills/` | `.opencode/agents/` | `opencode.jsonc` |
| Codex | `AGENTS.md` y `.agents/skills/` | `.codex/agents/` | `.codex/rules/`, si marcas el proyecto como de confianza |
| Claude Code | `CLAUDE.md` y `.claude/skills/` | `.claude/agents/` | `.claude/settings.json` |

Claude Code no lee `AGENTS.md` ni `.agents/skills/`: si lo usas, crea un `CLAUDE.md` con la línea `@AGENTS.md` y ejecuta `make claude-skills`, que copia las skills a `.claude/skills/`. Vuelve a ejecutarlo cuando cambien.

Los permisos impiden que la IA mergee PRs, haga push a `main`, fuerce un push o publique tags y releases, y le hacen pedir confirmación antes de un push a `dev` ([AGENTS §3](AGENTS.md#3-autonomía-y-límites)). Son un freno para la IA, no una barrera: la protección real es la de las ramas en GitHub ([CONTRIBUTING §3](CONTRIBUTING.md#protección-de-ramas)).

## Documentación

Cada dato tiene un solo documento dueño; el mapa completo está en [WORKFLOW §2](WORKFLOW.md#2-mapa-de-documentación).

| Documento | Para qué |
|---|---|
| [PRD](docs/PRD.md) | Qué hace el producto, para quién y con qué reglas |
| [ROADMAP](docs/ROADMAP.md) | En qué orden se construye |
| [ARCHITECTURE](docs/ARCHITECTURE.md) | Componentes, datos, mediciones y despliegue |
| [ADR](docs/ADR/README.md) | Por qué se tomó cada decisión técnica |
| [Contratos](docs/CONTRACTS/README.md) | La API que usan la web y CoTeach |
| [`openspec/specs/`](openspec/specs/) | Comportamiento implementado, con sus escenarios |
| [Guía de operación](docs/OPERATIONS.md) | Instalar, copiar, actualizar y diagnosticar |

## Licencia

Sin licencia definida.
