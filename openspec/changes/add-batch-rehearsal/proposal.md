# Proposal

## Why

E6 del [ROADMAP](../../../docs/ROADMAP.md), épica [#8](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/8): antes de la presentación del 15 de diciembre hay que procesar un lote reducido de clases de extremo a extremo en el entorno de la demo (en local con Docker, [ADR-0005](../../../docs/ADR/0005-local-only-environment.md)), documentar tiempos, recursos y limitaciones (RNF-04, OBJ-5) y entregar a CoTeach la guía de operación que pide ARCHITECTURE §9. Hoy solo hay mediciones de etapas sueltas con `make measure-stages` (E3), el worker registra cuándo empieza cada etapa pero no cuánto tarda, no hay forma de enviar y seguir un lote, no hay copia ni restauración de la base de datos y no existe ninguna guía para el operador.

## What Changes

- **Duración de cada etapa en los logs:** el worker registra, al terminar cada etapa de un trabajo, cuánto ha tardado, sin contenido de la clase.
- **Ensayo por lotes:** `make rehearse AUDIO_DIR=<carpeta>` envía por la API cada audio de una carpeta como una clase, espera a que todos terminen y escribe un informe solo con números: duración del audio, duración de cada etapa, pico de memoria de cada servicio, estado final, reintentos y fallos. Ni el audio ni el informe se versionan.
- **Copia y restauración de la base de datos:** `make db-backup` y `make db-restore`, sobre la configuración de producción local, sin el volumen del audio. Tras restaurar, los trabajos vencidos se caducan antes de que el worker retome ninguno.
- **Medición del análisis:** `make measure-stages` mide también la etapa de análisis con el modelo de E4, igual que las demás.
- **Web en configuración de producción y guion de la demo:** la demo completa se comprueba con `make up-prod` (artefacto estático servido por nginx) y se escribe el guion de la presentación del 15.
- **Guía de operación:** `docs/OPERATIONS.md`, nuevo y registrado en el mapa de documentación: requisitos del equipo, puesta en marcha en producción local, modelos, purga, copia y restauración, actualización de modelos con evaluación previa, diagnóstico y límites conocidos.
- **Ensayo del lote:** un lote de 8 a 10 clases (5 debates públicos y clases sintéticas; composición final por confirmar) recorre recepción, transcripción, análisis, revisión y publicación. Las clases reales autorizadas no entran en el lote: solo se miden con `make measure-stages`, sin guardar transcripción ni hablantes, para estimar tiempos y memoria. Los resultados se registran en ARCHITECTURE §7.

Fuera de alcance: acelerar la diarización, una imagen del worker con GPU y cualquier despliegue en servidor (ARCHITECTURE §11, ADR-0005); copias de seguridad automáticas, cifradas o programadas; límites de carga o concurrencia nuevos; decidir si las grabaciones reales pueden enseñarse en la demo pública (PRD §14); umbrales de calidad (PRD §14).

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `service-operation`: duración de cada etapa en los logs, ensayo por lotes con informe numérico y copia y restauración de la base de datos sin audio.

## Impact

- **Requisitos:** RNF-04 (volumen de pruebas, recursos y límites documentados), OBJ-5 (lotes representativos de la carga), RNF-01 (sin contenido en logs ni informes) y RNF-02 (el audio no entra en las copias y la restauración respeta su plazo).
- **Contratos:** ninguno cambia; el ensayo usa la API 0.3 tal cual.
- **Código:** `backend/app/worker/` (log de duración), `backend/scripts/` (ensayo y medición del análisis), `Makefile` (`rehearse`, `db-backup`, `db-restore`), `.gitignore` (informes y copias); en la web, solo los ajustes que pida la prueba con `make up-prod`.
- **Documentación:** `docs/OPERATIONS.md` (nuevo), WORKFLOW §2 (mapa de documentación), README (puesta en marcha y enlace a la guía), ARCHITECTURE §7 (resultados del lote, recursos del análisis) y §9 (copias), ROADMAP.
- **ADR:** aplica ADR-0002, ADR-0004 y ADR-0005. No necesita uno nuevo: no cambia tecnología ni patrón.
- **Dependencias:** la historia de integración ensaya el flujo completo, así que espera a las integraciones de E4 (#77) y E5 (#106), como pide el ROADMAP. Las demás solo dependen de lo que ya está en `dev` y pueden avanzar en paralelo a ellas.
- **Épica:** #8. Una historia por sección de `tasks.md`, creadas al aprobar este plan.
