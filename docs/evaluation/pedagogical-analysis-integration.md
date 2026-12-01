# Evaluación integrada del repaso pedagógico

Esta síntesis recoge la evaluación de la integración de la issue #77 sobre
evidencia exclusivamente sintética. La revisión detallada —guion, audio,
transcripción, respuestas, registros y manifiesto SHA-256— se conserva fuera
del repositorio. No contiene clases reales ni datos personales.

## Método y alcance

Se aplicó la [rúbrica pedagógica](pedagogical-analysis-rubric.md) al recorrido
audio → transcripción → diarización → análisis → publicación de una clase
sintética de inglés. Es una **evaluación asistida por IA con conformidad humana
de la responsable de la tarea**; no equivale a una revisión humana
independiente ni establece umbrales de aprobación.

El recorrido procesó 16 intervenciones en orden, con dos hablantes, y devolvió
13 elementos distribuidos entre las seis categorías contractuales. El escenario
sin voz produjo correctamente transcripción y análisis vacíos y no se publicó.
El escenario de audio no admitido fue rechazado antes del procesamiento.

## Resultados de la rúbrica

| Dimensión | Valoración | Evidencia resumida |
| --- | --- | --- |
| Fidelidad | Parcial | Algunos errores de transcripción (`deadline` → `badline`, `since` → `sins`) se propagaron al análisis; además se reformuló una duda no explícita. |
| Cobertura | Parcial | Se recuperaron `borrow`, `lend`, `reliable` y dos correcciones, pero no la explicación de `since`/`for` ni la corrección `fewer homework` → `less homework`. |
| Clasificación | Mejorable | La clasificación de `borrow`/`lend` es mejorable y los conceptos clave son redundantes respecto de gramática. |
| Utilidad | Condicionada a revisión docente | El resultado puede orientar el repaso, pero requiere revisión antes de mostrarlo a alumnado. |
| Categorías vacías | Acreditada solo sin voz | El caso sin voz no inventó contenido; esta evidencia no se generaliza a otras clases. |
| Duplicación | Mejorable | Persisten redundancias semánticas entre gramática y conceptos clave. |

Las discrepancias de transcripción no se atribuyen exclusivamente a Whisper:
el audio procede de voces sintéticas de espeak-ng. Se mantienen como mejoras
futuras la evaluación de ASR superiores y pruebas con voces humanas
autorizadas.

## Configuración y mediciones observadas

El recorrido usó `INFERENCE_PIPELINE=models` en CPU, Whisper small int8,
pyannote Community-1 float32 y Qwen3-8B Q4_K_M con
`ANALYSIS_GPU_LAYERS=0`, sin acceso de inferencia a servicios externos. La
revisión, hashes y configuración del modelo están en
[pedagogical-analysis-worker.md](pedagogical-analysis-worker.md).

| Medida | Valor observado |
| --- | ---: |
| Normalización | 0,394 s |
| Transcripción | 12,053 s |
| Diarización | 57,164 s |
| Análisis pedagógico | 89,557 s |
| Hasta `ready_for_review` | 159,409 s |
| Hasta publicación docente | 160,855 s |
| Pico de memoria del contenedor worker | 5.966,64 MiB |

El pico procede del cgroup del contenedor completo y no es comparable con el
RSS de un proceso individual. Estas mediciones solo describen el entorno de
prueba; no validan los recursos del servidor del cliente ni constituyen una
estimación de producción.

## Decisiones y limitaciones

Se mantienen Qwen3-8B Q4_K_M, Whisper small y pyannote Community-1 para el
MVP. Esta decisión no declara calidad suficiente para producción ni añade
umbrales de aceptación. La revisión docente antes de publicar contenido para
alumnado es obligatoria. Siguen pendientes la validación de recursos del
servidor del cliente y las mejoras de ASR y de grabaciones autorizadas con voz
humana.

## Validación técnica de integración

La validación de la tarea 4.3 reutilizó la evidencia E2E de 4.1 y no repitió
inferencia. Para la suite backend se derivó durante la ejecución
`TEST_DATABASE_URL` desde la conexión interna del contenedor (`db`); no se
versionó ni modificó ninguna configuración local.

| Comprobación | Resultado |
| --- | --- |
| Backend con PostgreSQL | 547 superadas, 4 descartadas; salida 0. |
| Frontend | 62 superadas; salida 0. |
| Lint, tipos y build de frontend | Correctos; `check:api` regeneró y comprobó el cliente sin divergencias. |
| Autorización, acceso, revisión y publicación | Cubiertos por las regresiones de rutas y worker ejecutadas contra PostgreSQL aislado; salida 0. |
| `make ci` aislado | Correcto, salida 0; incluye Ruff, formato, backend, frontend, contrato y construcción de imágenes. |
| OpenSpec | `openspec validate --all`: 8 elementos válidos, 0 fallos. |
| Integridad del diff | `git diff --check`: correcto. |

La validación global de OpenSpec emitió una advertencia no bloqueante y ajena a
esta historia: un requisito largo de `add-review-and-publication` (E5). No se
ha corregido dentro de #77.

## Revalidación posterior a E5

El 1 de diciembre de 2026 se repitió el E2E contra el entorno aislado tras
integrar la navegación, revisión y confirmación de publicación de E5. La
prueba docente navega explícitamente de «Mis clases» a «Subir una grabación»;
la confirmación de publicación se mantiene después de aprobar el resultado.
La evidencia de la ejecución fallida anterior por la ruta de navegación se
conserva por separado de esta repetición correcta.

| Comprobación | Resultado |
| --- | --- |
| E2E con modelos locales y datos sintéticos | 3 escenarios superados: clase con repaso y publicación (2,6 min), clase sin voz (13,2 s) y audio no admitido (1,7 s); total 2,9 min. |
| Pruebas de frontend | 115 superadas; salida 0. |
| Lint, tipos y build de frontend | Correctos; `check:api` regeneró y comprobó el cliente sin divergencias. |
| OpenSpec | `openspec validate --all` y `openspec validate add-pedagogical-analysis --strict`: correctos. |
| Integridad del diff | `git diff --check`: correcto. |

Esta revalidación no sustituye la evaluación pedagógica ni repite inferencias
adicionales: confirma la compatibilidad del recorrido ya validado con el flujo
de E5. Se mantienen las advertencias conocidas del volumen de modelos externo,
del import de `app.inference.models` y de un requisito largo de E5; ninguna
interrumpió la ejecución.
