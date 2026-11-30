# Ejecutar la evaluación pedagógica sintética en Kaggle

Esta guía prepara evidencia real de la tarea 1.3 de la Issue #74, fuera del worker y únicamente con el corpus sintético. Ejecuta una repetición exploratoria y, solo tras revisión humana, tres repeticiones comparables. No descarga ni versiona pesos en el repositorio.

Cada bloque es una celda independiente de Kaggle con `%%bash`: una celda no conserva variables de *shell*. Todas cargan `/kaggle/working/coteach-evaluation/config.sh`, que persiste en el disco de la sesión.

## Seguridad y condiciones comunes

- Usa un Notebook y un Dataset **privados**, GPU en **Settings → Accelerator**, e Internet solo para clonar/descargar los recursos indicados. Nunca subas `.env`, credenciales, datos reales, modelos ni `.git`.
- Los informes se escriben fuera del código, en `/kaggle/working`; `responses.json` contiene respuestas sintéticas completas y no se publica ni versiona.
- Los dos candidatos usan exactamente el mismo ZIP de código, sesión/GPU, versión de llama.cpp, corpus, contexto, semilla, temperatura, salida máxima, capas GPU y `--disable-thinking`. Solo varían peso, revisión y SHA-256.
- llama.cpp queda fijado al commit del tag `b9879`, y se comprueba que admite `--reasoning off`, el mecanismo nativo que desactiva thinking de Qwen3. No se sustituye por una instrucción de prompt.

Kaggle documenta GPU gratuita limitada, 12 horas de sesión y 20 GB persistentes en `/kaggle/working`. La compilación usa `GGML_CUDA=ON` y `GGML_NATIVE=OFF`. [Kaggle Notebooks](https://www.kaggle.com/docs/notebooks) y [build de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md).

## 1. Crear el paquete privado desde Git Bash

Ejecuta este bloque desde la raíz de esta rama cuando una persona vaya a ejecutar la evaluación. Copia el árbol de trabajo y, por tanto, incluye los cambios locales sin commit. No ejecuta `git add` ni modifica Git. La lista permitida es cerrada: excluye implícitamente credenciales, `.env`, datos, modelos, `.git` y todo archivo ajeno al evaluador.

```bash
set -euo pipefail
package_dir="$(mktemp -d)"
stage_dir="$package_dir/coteach-evaluation-source"
zip_path="$PWD/coteach-evaluation-prompt-v2-source.zip"
sha_path="$PWD/coteach-evaluation-prompt-v2-source.sha256"
manifest_path="$PWD/coteach-evaluation-prompt-v2-source.manifest.txt"
allowed_paths=(
  backend/requirements.txt backend/requirements-dev.txt backend/app/__init__.py
  backend/app/contract/__init__.py backend/app/contract/errors.py backend/app/contract/models.py
  backend/app/evaluation/__init__.py backend/app/evaluation/corpus.py
  backend/app/evaluation/llama_cpp.py backend/app/evaluation/report.py backend/app/evaluation/runner.py
  backend/scripts/evaluate-pedagogical-model.py docs/evaluation/pedagogical-analysis-rubric.md
)
command -v zip zipinfo sha256sum >/dev/null
mkdir -p "$stage_dir"
for path in "${allowed_paths[@]}"; do
  test -f "$path"; mkdir -p "$stage_dir/$(dirname "$path")"; cp "$path" "$stage_dir/$path"
done
{
  printf 'source_commit=%s\n' "$(git rev-parse HEAD)"
  printf 'source_branch=%s\nsource_status_begin\n' "$(git branch --show-current)"
  git status --short -- "${allowed_paths[@]}"
  printf 'source_status_end\nallowed_paths_begin\n'; printf '%s\n' "${allowed_paths[@]}"; printf 'allowed_paths_end\n'
} > "$stage_dir/source-manifest.txt"
( cd "$package_dir" && zip -X -q -r "$zip_path" coteach-evaluation-source )
( cd "$(dirname "$zip_path")" && sha256sum "$(basename "$zip_path")" ) | tee "$sha_path"
cp "$stage_dir/source-manifest.txt" "$manifest_path"
zipinfo -1 "$zip_path"
```

Revisa `zipinfo -1`: solo deben figurar los permitidos bajo `coteach-evaluation-source/` y `source-manifest.txt`. Sube al Dataset privado únicamente el ZIP v2, su `.sha256` y su `.manifest.txt`, sin sustituir el baseline. Registra el SHA-256 y la versión privada del Dataset, sin secretos en metadatos ni en celdas.

## 2. Inicializar la sesión y verificar el código

Adjunta ese Dataset al Notebook. Sustituye `<slug-del-dataset-privado>` por su nombre y ejecuta esta primera celda:

```bash
%%bash
set -euo pipefail
export EVALUATION_ROOT='/kaggle/working/coteach-evaluation'
export DATASET_ROOT='/kaggle/input/<slug-del-dataset-privado>'
mkdir -p "$EVALUATION_ROOT"
cat > "$EVALUATION_ROOT/config.sh" <<'EOF'
export EVALUATION_ROOT='/kaggle/working/coteach-evaluation'
export DATASET_ROOT='/kaggle/input/<slug-del-dataset-privado>'
export SOURCE_ROOT="$EVALUATION_ROOT/coteach-evaluation-source"
export MODELS="$EVALUATION_ROOT/models"
export LLAMA_CPP_TAG='b9879'
export LLAMA_CPP_COMMIT='72874f559c598b8f89fbb24864868337cf5afb4c'
export LLAMA_SOURCE="$EVALUATION_ROOT/llama.cpp"
export LLAMA_SERVER="$LLAMA_SOURCE/build/bin/llama-server"
export SERVER_PORT='8089'
export CONTEXT_TOKENS='4096'; export CONTEXT_OVERHEAD_TOKENS='512'; export MAX_TOKENS='1024'
export SEED='42'; export TEMPERATURE='0.2'; export GPU_LAYERS='99'
export QWEN4_REPOSITORY='Qwen/Qwen3-4B-GGUF'
export QWEN4_REVISION='a9a60d009fa7ff9606305047c2bf77ac25dbec49'
export QWEN4_FILE='Qwen3-4B-Q4_K_M.gguf'
export QWEN4_SHA256='7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5'
export QWEN8_REPOSITORY='Qwen/Qwen3-8B-GGUF'
export QWEN8_REVISION='7c41481f57cb95916b40956ab2f0b139b296d974'
export QWEN8_FILE='Qwen3-8B-Q4_K_M.gguf'
export QWEN8_SHA256='d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785'
EOF
source "$EVALUATION_ROOT/config.sh"
mkdir -p "$SOURCE_ROOT" "$MODELS"
( cd "$DATASET_ROOT" && sha256sum --check coteach-evaluation-source.sha256 )
unzip -q "$DATASET_ROOT/coteach-evaluation-source.zip" -d "$EVALUATION_ROOT"
cmp "$SOURCE_ROOT/source-manifest.txt" "$DATASET_ROOT/coteach-evaluation-source.manifest.txt"
nvidia-smi
nvcc --version
```

Si el SHA-256 o el `cmp` falla, no ejecutes la evaluación.

## 3. Instalar dependencias y compilar llama.cpp

La siguiente celda fija el commit completo firmado correspondiente al tag `b9879`, no solo su nombre. [Release b9879](https://github.com/ggml-org/llama.cpp/releases/tag/b9879).

```bash
%%bash
set -euo pipefail
source /kaggle/working/coteach-evaluation/config.sh
python -m pip install --upgrade pip
python -m pip install -r "$SOURCE_ROOT/backend/requirements-dev.txt"
git clone --depth 1 --branch "$LLAMA_CPP_TAG" https://github.com/ggml-org/llama.cpp.git "$LLAMA_SOURCE"
git -C "$LLAMA_SOURCE" checkout --detach "$LLAMA_CPP_COMMIT"
test "$(git -C "$LLAMA_SOURCE" rev-parse HEAD)" = "$LLAMA_CPP_COMMIT"
test "$(git -C "$LLAMA_SOURCE" tag --points-at HEAD)" = "$LLAMA_CPP_TAG"
cmake -S "$LLAMA_SOURCE" -B "$LLAMA_SOURCE/build" -DGGML_CUDA=ON -DGGML_NATIVE=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build "$LLAMA_SOURCE/build" --target llama-server --config Release -j2
"$LLAMA_SERVER" --version
"$LLAMA_SERVER" --help | grep -F -- '--reasoning [on|off|auto]'
```

Si el último comando falla, registra el bloqueo: no cambies a `chat_template_kwargs` ni a una instrucción textual.

## 4. Descargar, verificar y medir cada candidato

Los repositorios oficiales son Apache-2.0. Qwen publica los GGUF Q4_K_M y sus hashes para [4B](https://huggingface.co/Qwen/Qwen3-4B-GGUF) y [8B](https://huggingface.co/Qwen/Qwen3-8B-GGUF). Ejecuta la celda primero con `candidate='4b'`, revisa su informe y después cambia únicamente esa línea a `candidate='8b'`; no descargues ni evalúes ambos en paralelo.

```bash
%%bash
set -euo pipefail
source /kaggle/working/coteach-evaluation/config.sh
candidate='4b'
case "$candidate" in
  4b) name=Qwen3-4B; repository="$QWEN4_REPOSITORY"; revision="$QWEN4_REVISION"; filename="$QWEN4_FILE"; sha256="$QWEN4_SHA256" ;;
  8b) name=Qwen3-8B; repository="$QWEN8_REPOSITORY"; revision="$QWEN8_REVISION"; filename="$QWEN8_FILE"; sha256="$QWEN8_SHA256" ;;
  *) echo 'El candidato debe ser 4b u 8b.' >&2; exit 2 ;;
esac
curl --fail --location --retry 3 --output "$MODELS/$filename" "https://huggingface.co/$repository/resolve/$revision/$filename"
printf '%s  %s\n' "$sha256" "$MODELS/$filename" | sha256sum --check --strict
output_dir="/kaggle/working/coteach-${candidate}-exploratory"
mkdir -p "$output_dir"
{
  printf 'candidate=%s\nrepository=%s\nmodel_revision=%s\nmodel_sha256=%s\n' "$name" "$repository" "$revision" "$sha256"
  printf 'llama_cpp_tag=%s\nllama_cpp_commit=%s\n' "$LLAMA_CPP_TAG" "$LLAMA_CPP_COMMIT"
  printf 'code_zip_sha256='; ( cd "$DATASET_ROOT" && sha256sum coteach-evaluation-source.zip )
  printf 'source_manifest_sha256='; sha256sum "$SOURCE_ROOT/source-manifest.txt"
  printf 'llama_server_version\n'; "$LLAMA_SERVER" --version
  printf 'nvidia_smi\n'; nvidia-smi
} > "$output_dir/revisions.txt"
cp "$EVALUATION_ROOT/config.sh" "$output_dir/config.sh"
cp "$SOURCE_ROOT/source-manifest.txt" "$output_dir/source-manifest.txt"
PYTHONPATH="$SOURCE_ROOT/backend" python "$SOURCE_ROOT/backend/scripts/evaluate-pedagogical-model.py" \
  --llama-server "$LLAMA_SERVER" --port "$SERVER_PORT" --model-path "$MODELS/$filename" --model-name "$name" \
  --model-repository "$repository" --model-revision "$revision" --model-sha256 "$sha256" \
  --quantization Q4_K_M --license Apache-2.0 --gpu-layers "$GPU_LAYERS" \
  --context-tokens "$CONTEXT_TOKENS" --context-overhead-tokens "$CONTEXT_OVERHEAD_TOKENS" \
  --max-tokens "$MAX_TOKENS" --seed "$SEED" --temperature "$TEMPERATURE" \
  --disable-thinking --repetitions 1 --output-dir "$output_dir"
```

El evaluador tokeniza prompt, esquema y margen; registra `context_exceeded` sin truncar ni reintentar. Cada respuesta se valida como `Analysis` del contrato v0.2.0 y las métricas distinguen `observed` de `unavailable`. `revisions.txt`, `config.sh` y `source-manifest.txt` quedan en cada salida junto con los informes. Para la medida completa cambia solo `--repetitions 1` por `--repetitions 3` y `exploratory` por `three-runs` en `output_dir`.

## 5. Recuperar la evidencia privada

Recupera juntos por candidato `report.json`, `report.md`, `responses.json`, `revisions.txt`, `config.sh` y `source-manifest.txt`, además del ZIP, su `.sha256`, su `.manifest.txt` y la versión privada del Dataset. Mantén estos artefactos privados. La tarea 1.3 continúa pendiente hasta que una persona revise la evidencia y el equipo decida el candidato.

## Alternativa Google Colab

En Colab se utiliza `SERVER_PORT=8089`, porque el 8080 puede estar ocupado. Para actualizar una sesión que ya tiene GPU, entorno Python, pesos y `llama-server` preparados, sube el paquete v2 privado y su `.sha256`/`.manifest.txt`, verifica el SHA-256, extrae el ZIP en un directorio nuevo y apunta `SOURCE_ROOT` a él. Conserva `LLAMA_SERVER`, `MODELS` y los parámetros experimentales existentes: no vuelvas a descargar pesos ni a compilar llama.cpp. Ejecuta una sola repetición exploratoria por candidato en directorios distintos de `coteach-evaluation-baseline` y de los resultados v1. Colab no garantiza GPU, duración ni cuota y no se usa como servicio persistente. [Límites de Colab](https://research.google.com/colaboratory/faq.html).
