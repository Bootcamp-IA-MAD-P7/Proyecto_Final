# Proposal

## Why

E6 del [ROADMAP](../../../docs/ROADMAP.md), épica [#8](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/8): antes de la presentación del 15 de diciembre hay que procesar de extremo a extremo un lote representativo de la carga prevista en el entorno de la demo (en local con Docker, [ADR-0005](../../../docs/ADR/0005-local-only-environment.md)), documentar tiempos, recursos y limitaciones (RNF-04, OBJ-5) y entregar a CoTeach la guía de operación que pide ARCHITECTURE §9. La carga prevista son diez clases diarias de 30 a 60 minutos, individuales o de hasta cuatro alumnos ([respuestas de Lay](../../../docs/references/RESPUESTAS_LAY.md), pregunta 9): de 5 a 10 horas de audio al día.

Hoy falta lo necesario para hacerlo:

- No hay forma de enviar un lote por la API y medirlo: `make measure-stages` mide etapas sueltas de un archivo y no incluye el análisis de E4.
- El análisis no se ha medido con clases de duración real. La integración de E4 (#77) midió una clase sintética corta: 90 s de análisis y un pico de 5.967 MiB en el contenedor del worker ([evidencia](../../../docs/evaluation/pedagogical-analysis-integration.md)); en #75, el análisis llegó a 9.305 MiB ([evidencia](../../../docs/evaluation/pedagogical-analysis-worker.md)), y el equipo de referencia da 8 GB a Docker. ARCHITECTURE §7 aún no tiene la fila del análisis.
- No hay copia ni restauración de la base de datos. ARCHITECTURE §9 las pide antes de migrar, y la demo las necesita: procesar una clase tarda casi lo que dura, así que lo que se enseña se procesa antes y hay que poder volver a ese estado.
- No existe una guía para quien opere el servicio.

## What Changes

- **Ensayo por lotes:** `make rehearse AUDIO_DIR=<carpeta>` envía cada audio de una carpeta como una clase por la API, como lo haría CoTeach, espera a que todos terminen y escribe fuera de Git un informe solo con números: por clase, la duración y el tamaño del audio, la espera en la cola, la duración de cada etapa, los intentos y el estado final; por lote, los segundos de cálculo por minuto de audio, el pico de memoria de cada contenedor y el crecimiento de la base de datos. El worker registra además la duración de cada etapa en su log.
- **Copia y restauración de la base de datos:** `make db-backup` y `make db-restore FILE=<copia>`, sin el audio. Restaurar no necesita pasos propios para el audio ni para los plazos: al arrancar, el worker y `maintenance` ya caducan lo vencido, publican los resultados con el plazo vencido y borran el audio que la base de datos no conoce (spec `audio-retention`).
- **Medición del análisis:** `make measure-stages` mide también la etapa de análisis sobre la transcripción que acaba de producir, sin imprimirla; solo la guarda, con el análisis, si se le da una carpeta local con `OUT`.
- **Ensayo del lote y capacidad diaria:** en el equipo de referencia, las clases reales autorizadas se miden con `make measure-stages`, que puede conservar su transcripción y su análisis en una carpeta local fuera del repositorio (`OUT`), y uno o dos debates públicos de cinco o más voces recorren el servicio con `make rehearse`. `make extract-audio` saca el audio de las grabaciones en vídeo. ARCHITECTURE §7 registra los resultados y la capacidad diaria con un worker. No espera a la integración de E5. Composición confirmada por Glezino en #121.
- **Guía de operación:** `docs/OPERATIONS.md`, nueva y registrada en el mapa de documentación: requisitos del equipo, puesta en marcha con `make up-prod`, modelos, purga, copia y restauración, actualización del servicio y de los modelos con evaluación previa, diagnóstico, ensayo, límites y cómo preparar y restaurar una demo local.
- **Ensayo general de la demo:** con la configuración de producción (`make up-prod-e2e`), `make e2e PROD=1` pasa con los flujos de E5, las clases de la demo quedan procesadas, copiadas y restauradas en una prueba, y la presentación del 15 se ensaya con su plan B.

Fuera de alcance:

- Acelerar la diarización, una imagen del worker con GPU y cualquier despliegue en servidor (ARCHITECTURE §11, ADR-0005).
- Copias programadas, cifradas o remotas y su conservación: siguen como Objetivo (ARCHITECTURE §6), pendientes de la retención que decida Lay (PRD §14).
- Varios workers, límites de carga nuevos o cambiar de modelo (ADR-0006).
- Umbrales de calidad (PRD §14): el ensayo mide tiempos y recursos, no la calidad del repaso.
- Pasar clases reales por la API, porque el servicio guardaría su transcripción, sus hablantes y su repaso, y decidir si pueden enseñarse en la demo pública (PRD §14).
- Cambios en la web: se comprueba en la configuración de producción con `make e2e`; si algo falla, se corrige como bug.
- El guion de la presentación (quién cuenta qué): queda fuera del repositorio; la guía recoge cómo preparar y restaurar una demo local.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `service-operation`: duración de cada etapa en el log del worker, ensayo por lotes con informe numérico, y copia y restauración de la base de datos sin audio.

## Impact

- **Requisitos:** RNF-04 (volumen ensayado, recursos y límites documentados), OBJ-5 (lotes representativos de la carga), RNF-01 (sin contenido de clase en logs, informes ni mediciones) y RNF-02 (el audio no entra en las copias y restaurar respeta su plazo).
- **Contratos:** ninguno cambia; el ensayo usa la API 0.3 como cualquier cliente.
- **Código:** `backend/app/worker/` y `backend/app/logs.py` (duración de cada etapa), `backend/scripts/rehearse.py` (nuevo) y `backend/scripts/measure-stages.py` (análisis y salida local opcional), `Makefile` (`rehearse`, `extract-audio`, `db-backup`, `db-restore`, `up-prod-e2e` y `e2e PROD=1`) y `.gitignore` (`rehearsals/` y `backups/`). La web no cambia; la prueba E2E solo se adapta a su navegación.
- **Documentación:** `docs/OPERATIONS.md` (nueva), WORKFLOW §2 (mapa de documentación), README (enlace a la guía; conserva la puesta en marcha de desarrollo), ARCHITECTURE §6 y §9 (copias) y §7 y §11 (resultados del lote y del análisis).
- **ADR:** ninguno nuevo; no cambia tecnología ni patrón. Aplica ADR-0002 (cola y reintentos), ADR-0003 y ADR-0006 (inferencia privada con Qwen3-8B), ADR-0004 (audio fuera de las copias) y ADR-0005 (solo en local).
- **Dependencias:** solo la historia de integración espera a otra épica, a la integración de E5 (#106), porque ensaya la revisión y la publicación; la de E4 (#77) ya está en `dev`. Las demás solo dependen de lo que hay en `dev` o de otras secciones de este cambio.
- **Épica:** #8, con una historia por sección de `tasks.md`.
