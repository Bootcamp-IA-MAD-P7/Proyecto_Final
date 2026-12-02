# Tasks

Plan de la funcionalidad `add-review-and-publication` (E5, épica #6). Una sección por historia: primero el contrato; después la corrección y la aprobación en la API, que desbloquean la publicación automática y la lista de clases; las dos de la web, que avanzan contra el contrato con MSW, y al final la integración, que espera también a la de E4. El diseño está en [design.md](design.md).

## 1. Contrato v0.3 de revisión, publicación y clases (contrato) · #100

**Criterios de aceptación:**
- `backend/openapi.json` (0.3.0) declara `GET /v1/classes` y `GET /v1/classes/{class_id}` con sus objetos, y `result_already_published` en el 409 de `PATCH .../review`; el test de desviación pasa.
- Las dos rutas nuevas exigen token y responden con ejemplos del contrato hasta la sección 4.
- `docs/CONTRACTS/coteach-ai-api.md` (0.3.0) documenta lo que el artefacto no cuenta según el diseño («Contrato 0.3.0»), sin copiar campos, con la nota de compatibilidad MINOR.
- Los fixtures del contrato tienen ejemplos válidos e inválidos de la lista y el detalle, y el error `result_already_published`.
- El PRD registra como propuestas pendientes de Lay las dos reglas provisionales del diseño.
- `make backend-test` y `make backend-lint` pasan.

**Depende de:** —

- [x] 1.1 Añadir a `app/contract/` los modelos de la lista y el detalle de clases y `ErrorCode.RESULT_ALREADY_PUBLISHED` con su mensaje seguro; verificar con tests de modelos que rechazan campos desconocidos.
- [x] 1.2 Declarar `GET /v1/classes` y `GET /v1/classes/{class_id}` respondiendo con los ejemplos del contrato, y el 409 `result_already_published` en la corrección; verificar con tests de rutas que exigen token y devuelven el ejemplo.
- [x] 1.3 Subir `CONTRACT_VERSION` a 0.3.0, regenerar `backend/openapi.json` con `make -C backend openapi` y añadir los ejemplos a `backend/tests/fixtures/contract/`; verificar que pasan el test de desviación y los de ejemplos.
- [x] 1.4 Actualizar la ficha del contrato (skill `contracts`): versiones y reemplazo por secciones, transiciones de la revisión, plazo y publicación automática, idempotencia de la aprobación, resultado publicado cerrado, estado `published` del trabajo, visibilidad de la lista y del detalle, orden de los errores, estado por versión e historial 0.3.0; verificar que no copia campos del artefacto.
- [x] 1.5 Registrar en el PRD §13 como propuestas pendientes de Lay la publicación automática de una revisión empezada (DEC-07) y el resultado publicado cerrado (DEC-08), y enlazar DEC-07 desde su pregunta de §14; verificar que DEC-05 y las 24 h no cambian.

## 2. Corrección versionada y aprobación en la API (backend) · #101

**Criterios de aceptación:**
- La migración 0004 crea las versiones y la cabecera del diseño y pasa los resultados existentes a la versión 1 de la IA sin cambiar su plazo; su `downgrade` los reconstruye.
- `PATCH .../review` cumple la spec `result-review` («Corrección versionada del resultado», «Asignación de voces a participantes» y «Estado de la revisión visible para la docente») con el orden de errores del diseño.
- `POST .../approve` cumple la spec `result-publication` («Aprobación y publicación por la docente» y «Resultado publicado cerrado a correcciones») y el trabajo pasa a `published`.
- El alumnado participante recibe la versión publicada, y 404 antes de que se publique (spec `api-access`).
- Las pruebas en PostgreSQL de la migración y de las correcciones concurrentes pasan en `make ci`; `make backend-test` y `make backend-lint` pasan.

**Depende de:** 1

- [x] 2.1 Crear la migración 0004 y actualizar `app/db/tables.py` con `result_versions` y la cabecera de `results`, moviendo los resultados existentes a la versión 1 con origen `ai`; verificar con una prueba en PostgreSQL de `upgrade` y `downgrade` que conserva contenido y plazo.
- [x] 2.2 Adaptar las dos `JobStore` para que `complete` guarde la versión 1 de la IA y la cabecera y `get_result` componga el `Result` vigente; verificar que siguen pasando los tests del worker y de las rutas.
- [x] 2.3 Añadir la corrección a las dos `JobStore` (bloqueo de la cabecera, versión esperada, versión nueva con su autor, revisión `in_review` y rechazo tras publicar) con las validaciones del diseño; verificar con un test por escenario de «Corrección versionada del resultado» y «Asignación de voces a participantes».
- [x] 2.4 Añadir a las dos `JobStore` la transición de publicación y la aprobación (idempotente, con conflicto de versión y el trabajo a `published`); verificar con un test por escenario de «Aprobación y publicación por la docente».
- [x] 2.5 Conectar `PATCH .../review` y `POST .../approve` a la `JobStore`, con el acceso en una dependencia y el orden de errores del diseño; verificar con tests de rutas para la docente, el alumno participante, una persona ajena, un resultado sin terminar, uno publicado y una versión desactualizada.
- [x] 2.6 Probar en PostgreSQL dos correcciones desde la misma versión y una corrección frente a una aprobación; verificar en `make ci` que solo una gana y la otra recibe 409.
- [x] 2.7 Actualizar ARCHITECTURE §5 («Revisión y publicación», la parte de la API) y §6 (tablas de resultados y versiones); verificar que coinciden con la ficha del contrato.

## 3. Publicación automática al vencer el plazo (backend) · #102

**Criterios de aceptación:**
- Cada ciclo de `maintenance`, también al arrancar, cumple la spec `result-publication`, «Publicación automática al vencer el plazo», con la transición de la sección 2 y el modo `automatic`.
- Una aprobación y una publicación automática del mismo resultado a la vez dejan una sola publicación.
- El plazo cumple la spec `result-publication`, «Plazo de revisión configurable».
- Los logs cuentan las publicaciones sin contenido ni datos de personas; `make backend-test`, `make backend-lint` y `make ci` pasan.

**Depende de:** 2

- [x] 3.1 Añadir a las dos `JobStore` la publicación de los resultados sin publicar con el plazo vencido (`FOR UPDATE SKIP LOCKED` en PostgreSQL), con la transición de la sección 2; verificar con un reloj controlado antes, en y después del plazo, con la revisión `pending` y con `in_review`.
- [x] 3.2 Publicar en el ciclo de `maintenance`, después de caducar trabajos y antes de purgar el audio, también al arrancar, con un log de recuento; verificar con tests de `maintenance` el escenario del proceso parado al vencer el plazo.
- [x] 3.3 Probar en PostgreSQL una aprobación y una publicación automática del mismo resultado a la vez; verificar en `make ci` que queda una sola publicación y que la aprobación la recibe.
- [x] 3.4 Cubrir con tests del worker que el plazo es el fin del trabajo más `REVIEW_PERIOD_HOURS` y que cambiar la variable no altera los plazos guardados; verificar que `backend/.env.example` la describe como provisional (DEC-05).
- [x] 3.5 Actualizar ARCHITECTURE §3 (`maintenance` publica) y §5 (publicación automática); verificar que lo construido figura como Actual.

## 4. Lista y detalle de clases (backend) · #103

**Criterios de aceptación:**
- `GET /v1/classes` y `GET /v1/classes/{class_id}` cumplen la spec `api-access`, «Lista y detalle de las clases visibles», con los objetos del contrato 0.3.0 y la lista de la más reciente a la más antigua.
- Cada clase lleva el estado del trabajo y, si hay resultado, su revisión con el plazo y su publicación; el detalle añade los participantes.
- En PostgreSQL la lista sale de una sola consulta; los tests con las dos `JobStore`, `make backend-test`, `make backend-lint` y `make ci` pasan.

**Depende de:** 1, 2

- [x] 4.1 Añadir a las dos `JobStore` la lista y el detalle de las clases visibles para un sujeto y un rol, con la regla de visibilidad del diseño; verificar con tests para la docente, un alumno con y sin clases publicadas, una persona ajena y la credencial de servicio.
- [x] 4.2 Conectar las dos rutas a la `JobStore` en lugar de los ejemplos; verificar con tests de rutas cada escenario de la spec y el 404 de un identificador mal formado.
- [x] 4.3 Comprobar en PostgreSQL el orden de la lista y que se resuelve en una consulta; verificar en `make ci`.
- [x] 4.4 Actualizar la ficha del contrato («Estado por versión») y ARCHITECTURE §5 (interfaces); verificar que ninguna ruta responde ya con ejemplos.

## 5. Revisión y aprobación docente en la web (frontend) · #104

**Criterios de aceptación:**
- Los tipos se regeneran del contrato 0.3.0 y `make frontend-lint` pasa.
- La vista de resultado cumple la spec `frontend-experience`, «Revisión docente en la web».
- La vista de progreso trata el estado `published` como un trabajo terminado.
- Teclado, lector de pantalla, contraste AA y disposición en escritorio, tableta y móvil se mantienen con el sistema de diseño de #66.
- Los mocks de MSW, sintéticos y con estado, cubren versiones, 409, 422 y los dos modos de publicación; `make frontend-test` pasa.

**Depende de:** 1

- [x] 5.1 Regenerar los tipos con `make -C frontend generate-api` y añadir a MSW la corrección y la aprobación con estado de versiones, el detalle de la clase, los conflictos y los resultados publicados por la docente y al vencer el plazo; verificar con tests del cliente que los mocks cumplen los tipos.
- [x] 5.2 Mostrar en la vista de resultado el estado de la revisión, el plazo en la hora local y la publicación con su modo; verificar con tests de componentes los tres estados de la revisión y los dos modos.
- [x] 5.3 Añadir el modo de edición del resumen y de los elementos del repaso (editar, añadir, borrar y cambiar de categoría); verificar con tests de componentes y de teclado.
- [x] 5.4 Añadir la edición del texto de cada intervención y la asignación de voces con los participantes del detalle de la clase; verificar con tests que la transcripción muestra el nombre o el identificador asignado.
- [x] 5.5 Guardar con `expected_result_version` solo las secciones cambiadas, tratar el 409 y el 422 y aprobar con confirmación; verificar con tests de integración de React cada escenario de la spec.
- [x] 5.6 Tratar `published` como terminado en el progreso del trabajo; verificar con un test que abre el resultado.
- [x] 5.7 Comprobar la accesibilidad y la disposición en escritorio, tableta y móvil con las pruebas establecidas del frontend.

## 6. Lista de clases y espacio del alumnado en la web (frontend) · #105

**Criterios de aceptación:**
- La web cumple la spec `frontend-experience`, «Lista de clases según el rol»: la docente ve sus clases con su estado y su plazo, el alumnado ve sus clases publicadas y cada una abre su progreso o su resultado.
- La docente entra en su lista, con la acción de subir una grabación, y la navegación ofrece la lista a cada rol.
- La caché sigue separada por identidad (spec `frontend-experience`, «Cierre y cambio de sesión»).
- Teclado, lector de pantalla, contraste AA y disposición en escritorio, tableta y móvil; los mocks de MSW son sintéticos; `make frontend-test` y `make frontend-lint` pasan.

**Depende de:** 1

- [x] 6.1 Añadir a MSW la lista de clases de cada rol con clases sintéticas en cada estado; verificar con tests del cliente que cumplen los tipos.
- [x] 6.2 Crear la página «Mis clases» de la docente con el estado localizado y el plazo de cada clase y el enlace a su progreso o a su resultado; verificar con tests de componentes y de integración.
- [x] 6.3 Mostrar en el espacio del alumnado sus clases publicadas y el estado vacío; verificar con tests que no consulta resultados hasta abrir uno y que no muestra controles docentes.
- [x] 6.4 Ajustar la navegación y la entrada de cada rol sin ofrecer rutas que no existen; verificar con tests de navegación y de cambio de sesión.
- [x] 6.5 Comprobar la accesibilidad y la disposición en escritorio, tableta y móvil con las pruebas establecidas del frontend.

## 7. Revisión y publicación de extremo a extremo (integración) · #106

**Criterios de aceptación:**
- Sin mocks y con `make up-e2e`, la docente sube una clase, corrige el repaso, asigna una voz y aprueba; el alumno participante ve la clase en su lista y exactamente la versión aprobada, y un alumno ajeno ni la ve ni la abre.
- Una clase sin revisión se publica sola al vencer un plazo corto configurado para la prueba, y el alumno la ve como publicada al vencer el plazo.
- `make e2e` cubre las dos rutas con el análisis de E4 y `make ci` pasa.
- ARCHITECTURE y la ficha del contrato describen lo construido, y `verify` del cambio completo no deja discrepancias.

**Depende de:** 2, 3, 4, 5, 6 y la integración de E4 (#77)

- [x] 7.1 Añadir un segundo alumno sintético al emisor de pruebas y a la web de demostración, y una forma de levantar la prueba con un plazo de revisión y un ciclo de `maintenance` cortos; verificar que figura en `make help` y en el README.
- [x] 7.2 Ampliar `make e2e` con la corrección, la asignación de una voz y la aprobación, y con lo que ven el alumno participante y el ajeno; verificar que pasa contra `make up-e2e`.
- [x] 7.3 Ampliar `make e2e` con la publicación automática; verificar que pasa y que deja margen a la ruta de aprobación.
- [x] 7.4 Actualizar ARCHITECTURE §3, §5, §6 y §8 y la ficha del contrato con lo construido; verificar que nada construido sigue marcado como Objetivo.
- [x] 7.5 Ejecutar `verify` del cambio completo, `sync` y `archive` (skill `pull-requests`) con `Closes #6`; verificar que `openspec validate --strict` pasa y que `result-review` y `result-publication` llegan a `openspec/specs/`.
