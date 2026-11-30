# Proposal

## Why

E5 del [ROADMAP](../../../docs/ROADMAP.md), épica [#6](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/6): el profesorado tiene que poder corregir y aprobar el resultado de una clase antes de compartirlo, o que este se publique solo al vencer el plazo configurado, y el alumnado autorizado tiene que consultar únicamente lo publicado de su clase (RF-05). Hoy `PATCH .../review` y `POST .../approve` devuelven los ejemplos del contrato sin guardar nada, `maintenance` no publica, no hay forma de encontrar una clase sin su enlace y la vista del alumnado está vacía.

## What Changes

- **Corrección versionada:** la docente de la clase corrige un resultado sin publicar enviando las secciones que cambia (transcripción, análisis o asignación de voces) con la versión que ha leído. Cada corrección crea una versión nueva y conserva las secciones no enviadas; una versión desactualizada recibe 409 y un cambio no válido, 422, sin crear nada. El original de la IA y cada corrección quedan guardados por separado.
- **Asignación de voces a participantes:** la docente asocia cada voz de la transcripción a un participante de la clase, lo que E3 dejó pendiente (RD-04).
- **Aprobación y publicación:** al aprobar la versión vigente, el servicio la publica para el alumnado autorizado (modo `teacher_approved`) y el trabajo pasa a `published`. Repetir la aprobación devuelve la misma publicación.
- **Publicación automática:** `maintenance` publica la versión vigente de los resultados sin publicar cuyo plazo ha vencido (modo `automatic`), también los que la docente empezó a corregir sin aprobar, una sola vez aunque coincida con una aprobación o el proceso estuviera parado. El plazo sigue configurable con `REVIEW_PERIOD_HOURS` (24 h, provisional según DEC-05).
- **Resultado publicado cerrado:** un resultado publicado ya no admite correcciones (409 `result_already_published`), así que el alumnado ve siempre exactamente lo publicado.
- **Lista y detalle de clases:** `GET /v1/classes` lista a la docente sus clases con el estado del trabajo, de la revisión y de la publicación, y al alumnado solo sus clases publicadas; `GET /v1/classes/{class_id}` da el detalle con los participantes, que la web necesita para asignar voces.
- **Web:** la docente ve sus clases y su estado, corrige el resumen, los elementos del repaso, el texto de las intervenciones y la asignación de voces, guarda, resuelve los conflictos de versión y aprueba; el alumnado ve sus clases publicadas y abre su resultado solo para lectura.
- **Contrato 0.3.0 (MINOR, compatible):** las dos rutas de clases, el error `result_already_published` y la documentación de versiones, estados de la revisión, publicación automática y visibilidad.

Fuera de alcance: corregir un resultado ya publicado o volver a publicarlo; editar marcas temporales, partir o unir intervenciones y crear voces; consultar el historial de versiones por la API; avisos por correo u otras notificaciones; resúmenes individuales (RF-06) y referencias temporales pedagógicas (RF-07); el emisor de identidad de CoTeach ([ADR-0004](../../../docs/ADR/0004-access-and-retention.md)); la conservación de transcripciones y resultados (PRD §14), y el despliegue ([ADR-0005](../../../docs/ADR/0005-local-only-environment.md)).

## Capabilities

### New Capabilities

- `result-review`: corrección versionada del resultado por la docente de la clase, asignación de voces a participantes y estado de la revisión.
- `result-publication`: aprobación docente, publicación automática al vencer el plazo, plazo configurable y resultado publicado cerrado a correcciones.

### Modified Capabilities

- `api-access`: la lista y el detalle de clases muestran a cada persona solo las clases que puede ver; al alumnado, solo las publicadas.
- `frontend-experience`: la revisión docente en la web y la lista de clases según el rol.

## Impact

- **Requisitos:** RF-05 (revisión y publicación), RD-06 y DEC-05 (plazo provisional), RF-02 (asociar nombres a las personas hablantes), RF-04 (resultado consultable), RNF-01 (acceso limitado) y RD-05 (el profesorado conserva el criterio).
- **Contratos:** `docs/CONTRACTS/coteach-ai-api.md` y `backend/openapi.json` pasan a 0.3.0; la web regenera sus tipos (skill `contracts`).
- **Código:** `backend/app/contract/`, `app/api/`, `app/jobs/` (las dos `JobStore`), `app/db/` y una migración nueva, `app/maintenance/`; en la web, la vista de resultado, las vistas de inicio por rol, la navegación y los mocks de MSW.
- **Documentación:** ARCHITECTURE §3 (maintenance publica), §5 («Revisión y publicación»), §6 (tablas de resultados y versiones) y §8 (E2E); el PRD registra como propuestas pendientes de Lay las dos reglas que decide este plan (revisión empezada al vencer el plazo y resultado publicado cerrado); `backend/.env.example` si cambia alguna variable.
- **ADR:** aplica ADR-0002 (transiciones cortas y atómicas en PostgreSQL) y ADR-0004 (acceso resuelto en el servidor). No necesita uno nuevo: no cambia tecnología ni patrón.
- **Dependencias:** depende de E1, cerrada. Con E4 (`add-pedagogical-analysis`, en curso) no comparte requisitos de las specs, así que los dos cambios se archivan en cualquier orden; la historia de integración espera a la de E4 (#77), como pide el ROADMAP. E4 toca la inferencia y la etapa de análisis del worker; este cambio, la API, la `JobStore`, las tablas de resultados y `maintenance`.
- **Épica:** #6. Una historia por sección de `tasks.md`, creadas al aprobar este plan.
