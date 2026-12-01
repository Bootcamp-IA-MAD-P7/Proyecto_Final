# Design

## Context

Ver [proposal.md](proposal.md). Lo que ya existe y condiciona el enfoque:

- El contrato 0.2.0 ya declara la petición de corrección (secciones `transcript`, `analysis` y `speaker_assignments` con `expected_result_version`), la de aprobación, la revisión (`pending`, `in_review`, `approved` y `review_due_at`) y la publicación (`unpublished` o `published`, con versión, fecha y modo `teacher_approved` o `automatic`). `PATCH .../review` y `POST .../approve` comprueban el acceso con `teaches()` y devuelven los ejemplos sin guardar nada (`backend/app/api/routes.py`).
- El worker guarda la versión 1 en `results`, una fila por clase con el `Result` entero en JSONB, con la revisión `pending`, la publicación `unpublished` y `review_due_at` igual al fin del trabajo más `REVIEW_PERIOD_HOURS` (24 por defecto, `Settings.review_period_hours`).
- `GET .../result` ya responde 404 al alumnado mientras la publicación no es `published`. `JobState.PUBLISHED` está declarado y no se produce.
- `maintenance` caduca trabajos y purga el audio y los huérfanos en cada ciclo y al arrancar, con un reloj inyectable; no publica.
- En la web, la vista de resultado tiene un botón «Aprobar» que llama a la aprobación de ejemplo, el espacio del alumnado está vacío y la navegación docente solo ofrece «Subir grabación».
- ARCHITECTURE §5 propone contar el plazo desde `ready_for_review` y guardarlo en UTC, editar con control de versión, que la aprobación y `maintenance` bloqueen la misma fila con una transición atómica e idempotente, y que el alumnado reciba solo la versión publicada. §6 pide distinguir el original de la IA de las correcciones docentes.
- E4 (`add-pedagogical-analysis`) está en curso: toca `app/inference/`, la etapa `analyzing` del worker y, ya mergeada (#76), la presentación del análisis en la vista de resultado.

## Goals / Non-Goals

**Goals:**

- Versionar el resultado con concurrencia optimista, conservando el original de la IA y quién hizo cada corrección.
- Una única transición de publicación, atómica e idempotente, que comparten la aprobación y `maintenance`.
- Resolver en el servidor, con una sola regla, qué clases ve cada persona.
- Una web que corrige, resuelve conflictos y aprueba sin decidir permisos.

**Non-Goals:**

- Consultar el historial de versiones por la API.
- Las tablas `reviews` y `audit_events` de ARCHITECTURE §6: en el MVP la revisión es un estado de la cabecera y la trazabilidad se reduce al autor y la fecha de cada versión y a los datos de la publicación.
- Paginar la lista de clases, filtrarla en el servidor o buscar en ella.
- Cambiar el plazo de una clase concreta o reabrir un resultado publicado.
- Simular el reloj del sistema en la prueba E2E.

## Decisions

### Cabecera y versiones inmutables

El resultado de una clase se guarda en dos tablas:

| Tabla | Una fila por | Contenido |
|---|---|---|
| `result_versions` | versión (`class_id`, `result_version`) | `transcript` y `analysis` validados por el contrato, `origin` (`ai` o `teacher`), `created_by` (sujeto del token de la docente; nulo para la IA) y `created_at`. Inmutable. |
| `results` | clase | Cabecera: versión vigente, `schema_version`, estado de la revisión, `review_due_at`, versión publicada, `published_at` y modo de publicación. Es la fila que se bloquea; un índice parcial localiza las que siguen sin publicar por su plazo. |

La versión 1 es siempre la de la IA (`origin = ai`). El `Result` del contrato se compone al leer: el contenido de la versión vigente con la revisión y la publicación de la cabecera. Como un resultado publicado ya no cambia (ver «Resultado publicado cerrado»), su versión vigente es la publicada y el alumnado recibe exactamente esa.

La migración 0004 crea `result_versions`, añade las columnas de la cabecera, mueve cada `results.body` existente a la versión 1 con origen `ai` y a la cabecera, sin cambiar su plazo, y quita `body`. Su `downgrade` reconstruye `body` desde la versión vigente.

Alternativas descartadas: guardar el `Result` entero por versión, que repite la revisión y la publicación en cada una y obliga a reescribir versiones antiguas al publicar; mantener `body` con columnas copiadas para las consultas, que deja dos fuentes del mismo dato.

### Corrección versionada

- **Quién:** la docente que imparte la clase según `teaches()`, con rol docente en el token. El alumnado participante recibe 403; quien no ve la clase, 404. La credencial de CoTeach no corrige.
- **Transacción corta (ADR-0002):** bloquea la cabecera con `SELECT … FOR UPDATE`, comprueba su estado, valida los cambios contra la versión vigente, inserta la versión siguiente y actualiza la cabecera (versión vigente y revisión `in_review`). No hay E/S externa dentro.
- **Reemplazo por secciones, como dice el contrato:** se toma la transcripción enviada o la vigente, se le aplican las asignaciones de voces y se toma el análisis enviado o el vigente. La API no compara contenidos: toda corrección aceptada crea una versión, y la web no envía correcciones sin cambios.
- **Validación (`invalid_review_changes`):** los modelos del contrato (referencias de los segmentos, identificadores únicos, intervalos y cambios vacíos) y las reglas que dependen de la clase: cada voz asignada existe en la transcripción resultante, cada participante asignado es de la clase, ninguna voz se asigna dos veces en la misma petición, no hay más voces que participantes y los segmentos siguen en orden y sin solaparse. Así una transcripción corregida conserva las garantías que el contrato da sobre la que produce el worker. Varias voces sí pueden ir al mismo participante: la diarización a veces parte a una persona en dos voces.
- **Orden de los errores** de la corrección y de la aprobación: 401; 404 si no ve la clase; 403 si no la imparte; 422 de forma de la petición; 409 `result_not_ready`; 409 `result_already_published` (solo la corrección); 409 `result_version_conflict`; 422 `invalid_review_changes` de las reglas de la clase. El acceso se resuelve en una dependencia de FastAPI, como en el envío de clases, para que 404 y 403 lleguen antes que el 422 de forma; las reglas de la clase se comprueban contra la versión vigente, después del conflicto de versión.

### Publicación: una sola transición

La `JobStore` publica en una transacción: la cabecera pasa a publicada con la versión vigente, la fecha (el reloj del proceso que publica) y el modo, y el trabajo pasa de `ready_for_review` a `published`. La usan dos caminos:

- **Aprobación** (modo `teacher_approved`, revisión `approved`): bloquea la cabecera; si ya está publicada y la versión indicada es la publicada, devuelve esa publicación sin cambiarla; si la versión indicada no es la vigente, 409 `result_version_conflict`; si no, publica.
- **`maintenance`** (modo `automatic`, la revisión se queda como estaba): selecciona las cabeceras sin publicar con `review_due_at` vencido con `FOR UPDATE SKIP LOCKED` y publica cada una en su propia transacción corta. Si una aprobación tiene la fila, la salta y en el ciclo siguiente ya la encuentra publicada; si `maintenance` llega antes, la aprobación espera, la encuentra publicada y devuelve esa publicación.

El ciclo de `maintenance` publica después de caducar trabajos y antes de purgar el audio, y también al arrancar, así que tras una parada publica los vencidos una sola vez. El plazo se compara con el reloj inyectado del proceso, no con `now()` de PostgreSQL, para probarlo con un reloj controlado. Los logs cuentan las publicaciones, sin contenido ni datos de personas.

Alternativas descartadas: publicar al consultar el resultado, que depende de que alguien lo consulte y no deja el trabajo en `published`; un `UPDATE` masivo sin bloquear las filas, que compite con la aprobación.

### Revisión empezada al vencer el plazo

Al vencer el plazo se publica también un resultado en `in_review`, con la última versión guardada y el modo `automatic`: Lay pidió que la revisión no bloquee el acceso del alumnado ([respuesta 17](../../../docs/references/RESPUESTAS_LAY.md)). La alternativa de ARCHITECTURE §5, mantenerlo sin publicar hasta que la docente lo apruebe, podía dejar al alumnado sin resultado indefinidamente. Es una regla provisional: la historia de contrato la registra en el PRD como propuesta pendiente de Lay, junto a la pregunta abierta que responde.

### Plazo de revisión

El worker ya guarda el plazo al terminar el trabajo con `REVIEW_PERIOD_HOURS`; este cambio lo conserva y lo prueba. Como el plazo se guarda por resultado, cambiar la variable solo afecta a los nuevos. Las 24 h siguen pendientes de Lay (DEC-05).

### Resultado publicado cerrado

Corregir un resultado publicado recibe 409 `result_already_published` y no crea versión. Así la versión vigente y la publicada coinciden siempre y no hace falta servir dos. La alternativa, seguir corrigiendo con versiones sin publicar hasta otra aprobación, exigía servir la versión publicada aparte, un estado de «cambios sin publicar» en la web y otra regla para `maintenance`. También es provisional y se registra en el PRD; si Lay pide corregir después de publicar, se puede añadir como cambio compatible del contrato.

### Lista y detalle de clases

- `GET /v1/classes` devuelve un objeto con la lista de clases visibles, de la más reciente a la más antigua y sin paginar: con unas diez clases al día el volumen del MVP es pequeño, y el objeto permite añadir un cursor después sin romper a ningún consumidor.
- Cada elemento lleva los identificadores de la clase y del trabajo, `external_class_id`, la fecha de envío, el estado del trabajo y, si hay resultado, su versión vigente, su revisión y su publicación (nulas si no). `GET /v1/classes/{class_id}` añade los participantes, que la web necesita para asignar voces y mostrar sus nombres.
- **Visibilidad, una regla en el servidor (ADR-0004):** quien envió la clase y la docente que la imparte la ven en cualquier estado; el alumnado participante, solo si está publicada. La lista filtra en PostgreSQL con una sola consulta, sin una consulta por clase.

Alternativas descartadas: entrar solo por enlace directo, que deja vacío el espacio del alumnado y no muestra a la docente sus pendientes; poner los participantes en cada elemento de la lista, que envía más datos personales de los necesarios; ponerlos en el `Result`, que mezcla los metadatos de la clase con el resultado que integra CoTeach.

### Contrato 0.3.0

Cambio MINOR compatible: las dos rutas con sus objetos y `ErrorCode.result_already_published`. `CONTRACT_VERSION` pasa a 0.3.0, así que los resultados nuevos llevan `schema_version` 0.3.0 y los anteriores conservan el suyo. La historia de contrato declara las rutas nuevas respondiendo con ejemplos hasta la historia de backend, como hizo el walking skeleton con la corrección y la aprobación, para que la web regenere sus tipos y trabaje con MSW desde el principio. La ficha documenta lo que el artefacto no cuenta: las versiones y el reemplazo por secciones, las transiciones de la revisión, el plazo y la publicación automática, la idempotencia de la aprobación, el resultado publicado cerrado, el estado `published` del trabajo, la visibilidad de la lista y el orden de los errores.

### Web

- **Vista de resultado de la docente:** muestra el estado de la revisión, el plazo en la hora local y la publicación. Un modo de edición explícito trabaja sobre una copia local de la versión leída: el resumen, los elementos del repaso con su categoría localizada (editar, añadir y borrar), el texto de cada intervención y la voz de cada participante, con los participantes del detalle de la clase. Guardar envía solo las secciones cambiadas con `expected_result_version`, y la respuesta sustituye a la versión de la caché de la sesión.
- **Errores:** ante 409 `result_version_conflict`, un aviso sin sobrescribir nada y la acción de cargar la versión vigente; ante 422, el mensaje, conservando la edición. Aprobar pide confirmación; un resultado publicado se muestra solo para lectura, con su modo.
- **Listas:** la docente entra en «Mis clases», con la acción de subir una grabación, y la navegación ofrece la lista ahora que existe la ruta; el alumnado ve sus clases publicadas en su espacio. Cada elemento abre el progreso (`/jobs/:jobId`) o el resultado. La vista de progreso trata `published` como un trabajo terminado.
- La caché sigue separada por identidad (spec `frontend-experience`, «Cierre y cambio de sesión») y los mocks de MSW son sintéticos y guardan estado para simular versiones y conflictos.
- Las dos historias de la web tocan las rutas de `App.tsx`: si avanzan a la vez, la segunda en mergearse se rebasa sobre la primera.

### Pruebas

- Unitarias con la `JobStore` en memoria y un reloj controlado: cada escenario de las specs.
- Integración en PostgreSQL, dentro de `make ci`: dos correcciones desde la misma versión, aprobación frente a publicación automática, `maintenance` parado al vencer el plazo y la migración de resultados existentes.
- E2E con `make e2e`: corrección, asignación de voz y aprobación; el alumno participante ve exactamente lo aprobado y uno ajeno no ve la clase. La ruta sin revisión usa un plazo corto configurado en el entorno de la prueba, con margen para que la ruta de aprobación termine antes de que venza.

## Risks / Trade-offs

- [Un resultado publicado automáticamente con errores ya no se corrige] → Regla provisional y documentada; la lista muestra a la docente sus pendientes con el plazo para que revise a tiempo.
- [Se publica una corrección a medias al vencer el plazo] → Cada corrección guardada reemplaza secciones completas y la web muestra el plazo; regla provisional pendiente de Lay.
- [Lay no ha validado las 24 h] → El plazo es configurable y se guarda por resultado.
- [Carreras entre la aprobación y `maintenance`] → Bloqueo de fila, `SKIP LOCKED` y transición idempotente, con pruebas en PostgreSQL.
- [La migración pierde resultados existentes] → En local solo hay datos sintéticos; la migración tiene `downgrade` y una prueba que comprueba plazos y contenido.
- [La prueba E2E depende de tiempos] → Plazo corto con margen; la regla de vencimiento se cubre además con un reloj controlado.
- [Solape con E4] → Archivos distintos salvo la vista de resultado, que #76 ya dejó en `dev`; la integración de E5 espera a #77. Si E4 añade una migración, la que llegue después se renumera.
- [Datos personales en las respuestas] → Los participantes solo salen en el detalle de una clase visible; los logs no llevan nombres ni contenido.

## Migration Plan

1. Contrato 0.3.0 con las rutas nuevas respondiendo ejemplos; la web regenera sus tipos.
2. Corrección y aprobación reales con la migración 0004: los resultados existentes pasan a la versión 1.
3. Publicación automática en `maintenance` y lista y detalle reales, en paralelo.
4. Las dos historias de la web, contra MSW desde el paso 1, se conectan a la API real al llegar a `dev`.
5. Integración de extremo a extremo, documentación, `verify`, `sync` y `archive`.

Vuelta atrás: el `downgrade` de la 0004 reconstruye `results.body` desde la versión vigente, y el contrato 0.3.0 es compatible con los clientes de 0.2.0.

## Open Questions

- La validación de Lay del plazo de 24 h (DEC-05) y de las dos reglas provisionales de este plan: cambiarían un valor configurable o una regla de `maintenance` y de la corrección, no el enfoque.
- Cuánto se conservan transcripciones y versiones (PRD §14): no se fija ningún plazo; se decide antes de producción.
