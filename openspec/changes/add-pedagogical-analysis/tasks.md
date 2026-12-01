# Tasks

Plan de la funcionalidad `add-pedagogical-analysis` (E4, épica #4). La evaluación preliminar y la web pueden empezar sin esperar a E3; la interfaz `Analyzer` que entregó #55 ya está integrada en `dev`. La responsable delegada de #74 seleccionó Qwen3-8B Q4_K_M para el MVP a partir de evidencia sintética y revisión asistida por IA. La última sección integra E4 solo después de E3.

## 1. Evaluación preliminar de candidatos de análisis (inferencia) · #74

**Criterios de aceptación:**

- Existe un conjunto versionado de transcripciones exclusivamente sintéticas y una rúbrica humana que cubren resumen, las seis categorías, omisiones y afirmaciones inventadas, sin datos personales ni contenido de clases.
- Se pueden ejecutar candidatos intercambiables sobre ese conjunto y registrar versión/revisión, configuración, estructura contractual, latencia y memoria.
- La evidencia compara candidatos y deja trazable una decisión explícita de la persona responsable; no selecciona automáticamente modelo, hardware, idioma ni umbral pedagógico.

**Depende de:** —

- [x] 1.1 Definir las transcripciones sintéticas y la rúbrica de revisión humana para resumen y las seis categorías, y verificar mediante tests que no contienen datos de clase ni valores fuera del contrato.
- [x] 1.2 Implementar el ejecutor de evaluación de candidatos desacoplado del worker, con dobles para tests y captura de versión, configuración, validez, latencia y memoria; verificar sus pruebas unitarias sin descargar modelos.
- [x] 1.3 Documentar un formato de informe reproducible y un perfil pedagógico versionado con huella; conservar el baseline exploratorio externo, ejecutar y registrar tres repeticiones formales por candidato con parámetros y recursos comparables, limitaciones y diagnóstico seguro de arranque, sin versionar textos ni audio reales. La responsable delegada de #74 seleccionó Qwen3-8B Q4_K_M para el MVP mediante revisión asistida por IA; la revisión docente de cada resultado sigue siendo obligatoria antes de publicarlo y queda pendiente validar los recursos del servidor del cliente.

## 2. Generación y validación del análisis en el worker (backend) · #75

**Criterios de aceptación:**

- Tras una decisión explícita sobre candidato, el adaptador de análisis recibe la transcripción de E3 y devuelve únicamente un `Analysis` válido del contrato vigente v0.3.0 con resumen y las seis categorías posibles, incluso cuando deba fragmentar una entrada larga y consolidarla sin duplicados.
- Las categorías sin hallazgos permanecen vacías; no hay fallback silencioso, contenido fijo ni resultado parcial si el modelo falla o entrega una estructura inválida.
- Los errores se integran con el procesamiento y reintentos de E3 sin publicar un resultado inválido.

**Depende de:** selección documentada de #74; #55 ya entregó la interfaz `Analyzer` y el `StagedPipeline` (PR #80, integrada en `dev`), y #58 ya entregó la política de reintentos y fallos (PR #84, integrada en `dev`).

- [x] 2.1 Tras la decisión aprobada del equipo, incorporar la dependencia y configuración local del candidato seleccionado siguiendo ADR-0003 o actualizar/crear el ADR si la elección lo exige; verificar carga sin red durante el procesamiento.
- [x] 2.2 Implementar el adaptador de análisis sobre la interfaz `Analyzer` entregada por #55, fragmentando transcripciones que excedan el contexto, consolidando todos los fragmentos sin duplicados y tratando las instrucciones maliciosas de la transcripción como datos; validar su salida como `Analysis` y verificar con transcripciones sintéticas los seis valores contractuales, listas vacías, identificadores únicos, cobertura de fragmentos e inyección de instrucciones.
- [x] 2.3 Conectar el adaptador a la etapa `analyzing` sin modificar adaptadores de ASR o diarización, y cubrir con tests los fallos de modelo, salida inválida y ausencia de resultado persistido/publicable conforme a la política entregada por #58.
- [x] 2.4 Documentar la configuración, licencia/revisión del modelo seleccionado y la medición técnica correspondiente sin incluir datos de clases; verificar los comandos documentados en el equipo autorizado.

## 3. Presentación del repaso pedagógico (frontend) · #76

**Criterios de aceptación:**

- La vista de resultado muestra primero el resumen general y presenta de forma localizada las seis categorías contractuales, reutilizando tokens y componentes de #66.
- Una categoría sin elementos tiene un estado vacío claro; los errores de consulta, autorización, revisión y publicación siguen con su tratamiento actual.
- Escritorio, tableta y móvil conservan contraste AA, orden semántico y navegación por teclado; los escenarios de MSW son exclusivamente sintéticos y conformes al contrato.

**Depende de:** —

- [x] 3.1 Diseñar e implementar los componentes presentacionales de resumen, categorías e ítems reutilizando el sistema de diseño existente; verificar sus pruebas unitarias, etiquetas accesibles y orden de teclado.
- [x] 3.2 Integrar la composición en la vista de resultado sin alterar autorización, rutas, caché de sesión, transcripción ni controles de E5; verificar en pruebas de integración de React la agrupación, localización y estados vacíos.
- [x] 3.3 Ampliar los escenarios MSW con análisis sintéticos de varias y ninguna categoría, y verificar que el cliente usa sin cambios `backend/openapi.json` y que no aparecen datos de capacidades fuera del MVP.
- [x] 3.4 Verificar responsividad y contraste de la composición de análisis en escritorio, tableta y móvil mediante las pruebas o comprobaciones del frontend establecidas en el repositorio.

## 4. Integración y evidencia de repaso pedagógico (integración) · #77

**Criterios de aceptación:**

- Una grabación autorizada o simulada recorre E2, E3 y E4 hasta devolver una transcripción y un análisis válido con resumen y categorías; la web lo muestra según el contrato.
- La evidencia de la demostración distingue las pruebas técnicas de la revisión pedagógica humana y registra recursos, resultados y limitaciones sin publicar contenido de clase.
- Las regresiones de autorización, contratos, transcripción, reintentos y presentación existente continúan superándose.

**Depende de:** #74, #75, #76 y las historias #55, #56, #57, #58 y #60 de E3.

- [x] 4.1 Ejecutar el recorrido integrado audio → transcripción → análisis → consulta web con una entrada permitida y verificar resultado contractual, seis categorías posibles y estados de fallo sin resultado parcial. La evidencia externa de #77 conserva el guion y audio sintéticos, la configuración efectiva, registros por etapa, resultados contractuales, captura visual y manifiestos SHA-256. El recorrido E2E superó los escenarios de clase sintética autorizada, ausencia de voz y audio no admitido; el resultado publicado contiene resumen y las seis categorías posibles conforme al contrato vigente. Los fallos internos de transcripción, diarización y análisis, sus estados `retry_wait`/`failed` y la ausencia de persistencia o publicación parcial se validaron mediante dobles de prueba. La evaluación de calidad pedagógica —incluidos los errores de transcripción y las omisiones detectadas— corresponde a 4.2; la validación completa de backend corresponde a 4.3.
- [x] 4.2 Aplicar la rúbrica humana a la evidencia de integración, registrar cobertura, precisión cualitativa, omisiones, afirmaciones inventadas, latencia y memoria, y documentar límites para la demo sin declarar umbrales no aprobados. La evaluación asistida por IA con conformidad humana se conserva detalladamente fuera de Git y se sintetiza en `docs/evaluation/pedagogical-analysis-integration.md`; no es una revisión humana independiente ni declara umbrales. Se acreditan limitadamente las categorías vacías en el escenario sin voz; los errores de transcripción, omisiones, redundancias y calidad condicionada a revisión docente quedan documentados sin cambiar modelos.
- [x] 4.3 Ejecutar las validaciones de backend, frontend, contrato y OpenSpec aplicables, y comprobar regresiones de acceso y publicación existentes antes de la revisión independiente. El backend aislado con PostgreSQL superó 547 pruebas (4 descartadas), el frontend 62; lint, tipos, build, contrato sin divergencias, `make ci`, `openspec validate --all` y `git diff --check` terminaron correctamente. `TEST_DATABASE_URL` se derivó temporalmente de la conexión interna del contenedor, sin modificar configuración versionada. Se conserva una advertencia no bloqueante y ajena a #77 en `add-review-and-publication`.
- [x] 4.4 Ejecutar `openspec validate add-pedagogical-analysis --strict` y la revisión independiente del cambio completo; corregir hallazgos dentro de alcance antes de sincronizar y archivar en el PR de integración. La revisión independiente no dejó hallazgos abiertos tras actualizar las referencias al contrato vigente v0.3.0 y el seguimiento de #77; la validación estricta y `git diff --check` son correctos. La sincronización y el archivado quedan pendientes de revisión humana del resultado y de la preparación del PR.

## Workflow follow-up

- Historias creadas y vinculadas a la épica #4: #74 (evaluación concluida y modelo seleccionado; pendiente de cierre administrativo), #75 (las dependencias #55 y #58 están satisfechas por las PR #80 y #84, respectivamente), #76 (lista) y #77 (integración en revisión). Sigue pendiente validar los recursos del servidor del cliente antes de configurar el modelo para un despliegue.
- El PR de la sección 4 sincroniza las specs y archiva el cambio después de la revisión humana y del CI; no se archiva durante las historias 1 a 3.
