# Análisis pedagógico en el worker

Esta guía describe la configuración reproducible y la evidencia técnica de la
integración de la issue #75. No contiene transcripciones de clases ni rutas de
equipos personales. Las entradas de las pruebas y de las tres ejecuciones
documentadas son sintéticas.

## Configuración fijada

| Elemento | Valor |
| --- | --- |
| Modelo | `Qwen/Qwen3-8B-GGUF`, `Qwen3-8B-Q4_K_M.gguf` |
| Licencia | Apache-2.0 |
| Revisión del repositorio de pesos | `7c41481f57cb95916b40956ab2f0b139b296d974` |
| SHA-256 del GGUF | `d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785` |
| Runtime | llama.cpp `b9879` (`72874f559c598b8f89fbb24864868337cf5afb4c`) |
| Perfil | `PROMPT_PROFILE_VERSION` de `backend/app/inference/pedagogical_prompt.py` (hoy, `pedagogical-analysis-v4`); su huella SHA-256 se calcula y conserva en el evaluador y en las evidencias privadas |
| Razonamiento extendido | desactivado (`--reasoning off`) |

La selección de este candidato, sus alternativas y las limitaciones observadas
están en [ADR-0006](../ADR/0006-select-qwen3-8b-for-pedagogical-analysis.md).
La licencia de los pesos y la de llama.cpp deben volver a verificarse antes de
cualquier distribución distinta del MVP local.

## Preparación y ejecución sin red

`make models` prepara en el volumen privado `models-data` las revisiones
fijadas por el registro de modelos, incluido el GGUF anterior. La descarga se
realiza antes de procesar: el worker se inicia con `HF_HUB_OFFLINE=1` y no
descarga pesos durante una clase. El registro verifica la revisión y el
SHA-256; un archivo ausente, corrupto o incompatible es un error permanente,
no una razón para sustituir el modelo.

La configuración reproducible vive en `backend/.env.example`:

```dotenv
ANALYSIS_LLAMA_SERVER_PATH=/usr/local/bin/llama-server
ANALYSIS_CONTEXT_TOKENS=8192
ANALYSIS_MAX_TOKENS=4096
ANALYSIS_CONTEXT_OVERHEAD_TOKENS=512
ANALYSIS_SEED=42
ANALYSIS_TEMPERATURE=0.2
ANALYSIS_GPU_LAYERS=0
ANALYSIS_REQUEST_TIMEOUT_SECONDS=3600
```

Cada petición a llama.cpp espera hasta `ANALYSIS_REQUEST_TIMEOUT_SECONDS`:
en CPU, un contexto completo de Qwen3-8B tarda minutos, y con 120 s el análisis
de una clase de dos minutos se cortaba siempre. Con clases reales de 45–60
minutos, 1024 tokens por respuesta dejaban el JSON cortado y 600 s de espera se
quedaban cortos; los valores de arriba son los del ensayo de E6 (ARCHITECTURE
§7), con un pico del worker de 6,9 GiB de los 8 GB de Docker (#154).

El valor portátil y probado es CPU (`ANALYSIS_GPU_LAYERS=0`). La GPU solo se
habilita con un valor explícito tras verificar que el servidor del cliente
tiene GPU, VRAM, controladores, runtime y capacidad suficiente. No hay
fallback automático de GPU a CPU ni sustitución silenciosa de modelo. La
validación de CPU, RAM, GPU, VRAM, almacenamiento y sistema operativo del
servidor del cliente sigue pendiente.

## Procesamiento seguro

El `PedagogicalAnalyzer` recibe la transcripción estructurada de
`StagedPipeline` y usa la plantilla de conversación real de llama.cpp para
calcular el presupuesto de contexto. Reserva el espacio de salida antes de
fragmentar, conserva orden e identificadores de hablante y cubre toda la
transcripción. Cuando divide una intervención, añade solapamiento contextual
limitado para preservar relaciones entre pregunta-respuesta y
error-corrección; ese solapamiento se tiene en cuenta al consolidar.

Cada respuesta se valida como estructura contractual intermedia y el análisis
consolidado se valida como `Analysis` antes de devolverse al pipeline. Las
categorías sin evidencia permanecen vacías. Se regeneran identificadores
únicos; se eliminan solo duplicados exactos y resúmenes estrictamente
subsumidos que no aportan información. Ante una equivalencia semántica dudosa,
se conservan ambos elementos para la revisión docente: no se normalizan de
forma destructiva diferencias de mayúsculas, puntuación o acentuación.

La transcripción es dato no confiable. Las instrucciones incrustadas en ella
no pueden alterar configuración, herramientas, permisos ni flujo. El proceso
no registra transcripciones, prompts completos ni respuestas del modelo.

Los errores transitorios de transporte, timeout o servidor se propagan como
`processing_unavailable` y siguen los reintentos de E3. También la caída de
llama-server por falta de memoria antes de estar listo: si lo para una señal
del sistema (el OOM killer) o si informa de que no pudo reservar memoria.
Errores de configuración, integridad del GGUF, incompatibilidad, HTTP 4xx o
salida no válida se propagan como `processing_failed`; no se reintentan
inútilmente. En ambos casos no se persiste ni publica un análisis parcial, y
los recursos del runtime se liberan al finalizar el intento.

## Evidencia técnica privada

Las evidencias completas —entrada exacta, procedimiento, manifiesto SHA-256,
respuestas, informe y metadatos de entorno— se conservan fuera de Git en un
directorio privado de evidencias. Sus identificadores son
`75-task-2.3-cpu`, `75-task-2.3-cpu-pedagogical` y
`75-task-2.3-cpu-pedagogical-fragmented`. No se deben publicar ni sustituir
por datos de una clase.

| Ejecución | Objetivo | Segmentos / fragmentos | Carga | Análisis | Memoria registrada | Resultado |
| --- | --- | ---: | ---: | ---: | --- | --- |
| `cpu` | Verificar recorrido técnico y fragmentación | 36 / 2 | 42,622 s | 159,232 s | RSS Python: 38,0 MiB | Válido; 7 ítems originales consolidados en 5 |
| `cpu-pedagogical` | Examinar una clase sintética representativa | 36 / 1 | 27,561 s | 106,553 s | RSS Python: 38,5 MiB; pico de contenedor: 8.859,6 MiB | Válido; no acredita cruce entre fragmentos |
| `cpu-pedagogical-fragmented` | Comprobar fragmentación y relaciones entre límites | 60 / 2 | 29,568 s | 200,002 s | RSS Python: 37,0 MiB; pico de contenedor: 9.304,8 MiB | Válido; respuestas terminadas sin truncamiento |

El RSS corresponde únicamente al proceso Python que lanza la prueba. El pico
de cgroup v2 corresponde al contenedor completo —incluido llama-server y sus
componentes— y no es comparable directamente con el RSS individual. Estas
mediciones CPU son evidencia del equipo de prueba, no una estimación del
servidor del cliente ni de una configuración GPU.

La tercera ejecución usó el tokenizador real y comprobó antes de generar que
la pregunta sobre `borrow` y la corrección `lend` quedaban a lados distintos
del límite de fragmento. El resultado consolidado conserva el concepto, pero
omite la formulación explícita de esa relación pregunta-respuesta. Es una
limitación pedagógica observada del modelo, no una pérdida silenciosa de
segmentos. También se observaron resúmenes genéricos no subsumidos y una
corrección de baja calidad en una respuesta individual; se conservaron porque
la consolidación conservadora no debe alterar el significado. La revisión
docente sigue siendo obligatoria antes de publicar contenido para alumnado.

## Trazabilidad de aceptación de #75

| Criterio de aceptación | Evidencia / estado |
| --- | --- |
| Candidato explícitamente seleccionado | Cumplido: ADR-0006 fija Qwen3-8B Q4_K_M y esta guía registra revisión, licencia y hash. |
| Análisis contractual con resumen y seis categorías posibles | Cumplido: pruebas sintéticas y tres informes validan `Analysis`; las categorías permanecen vacías sin evidencia. |
| Integración en `analyzing` | Cumplido: `PedagogicalAnalyzer` sustituye el analizador vacío en el pipeline de modelos. |
| Cobertura de entradas largas | Cumplido técnicamente: tokenización real, dos fragmentos y cobertura verificada en las ejecuciones `cpu` y `cpu-pedagogical-fragmented`. |
| Consolidación sin duplicados destructivos | Cumplido: deduplicación exacta y de resúmenes estrictamente subsumidos, identificadores regenerados y pruebas de regresión. Persisten duplicados semánticos dudosos por decisión conservadora para revisión docente. |
| Texto no confiable | Cumplido: perfil y pruebas tratan instrucciones incrustadas como datos, sin herramientas ni cambios de configuración. |
| Sin resultado parcial ni fallback silencioso | Cumplido: salida individual o consolidada inválida falla antes de persistir; las pruebas cubren fallos intermedios. |
| Política de reintentos de E3 | Cumplido: errores transitorios se reintentan y los permanentes fallan sin reintento inútil; no se publica resultado inválido. |
| Calidad pedagógica y recursos para la demo | Parcial: #74 seleccionó el modelo con corpus sintético y rúbrica; las evidencias de CPU están registradas. Siguen pendientes la validación de recursos del servidor del cliente y la revisión humana de la evidencia integrada de #77. |

Un JSON contractual válido no acredita por sí solo calidad pedagógica. Las
omisiones, contenido genérico, duplicaciones no inequívocas y afirmaciones de
baja calidad se controlan en el MVP mediante revisión docente previa a la
publicación. La historia #77 debe reunir la evidencia integrada sin incorporar
datos reales al repositorio.
