# Tasks

Una sección por historia ([WORKFLOW §5](../../../WORKFLOW.md#trabajo-por-capas)). Las secciones 1, 2 y 3 solo dependen de lo que ya está en `dev` y pueden avanzar en paralelo. La 4 ensaya el lote en el equipo de referencia en cuanto están la 1 y la 3, sin esperar a E5, para conocer los límites con margen. La 6 ensaya la demo completa y espera a la integración de E5 (#106); la de E4 (#77) ya está en `dev`.

## 1. Ensayo por lotes con informe numérico (backend) · #118

**Criterios de aceptación:**
- El worker registra `job stage finished` al terminar cada etapa, bien o con error, con el trabajo, la etapa, el intento, el resultado y su duración, sin contenido de la clase.
- `make rehearse AUDIO_DIR=<carpeta>` envía cada audio como una clase por la API, espera a que todos lleguen a un estado final o al tiempo máximo y escribe en `rehearsals/<fecha>/` un `report.json` y un `report.md` con los datos por clase y por lote del diseño, solo con números, estados y códigos.
- Un trabajo fallido no detiene el ensayo; el tiempo máximo agotado deja en el informe el último estado y termina con error; relanzar la misma carpeta no duplica clases, y un lote más largo que la vigencia del token termina igual.
- `rehearsals/` está fuera de Git y el comando figura en `make help` y en el README.

**Depende de:** —

- [x] 1.1 Registrar `job stage finished` con `attempt`, `outcome`, `duration_seconds` (reloj monótono) y, si falla, `error_code`, y añadir los campos a la lista de `app/logs.py`; verificar con tests del worker y un reloj controlado la etapa terminada y la fallida, sin contenido de la clase.
- [x] 1.2 Escribir el envío y la espera de `backend/scripts/rehearse.py`: token del emisor de pruebas renovado al caducar, metadatos sintéticos con las voces del archivo opcional de la carpeta, clave de idempotencia por contenido y consulta hasta un estado final o el tiempo máximo; verificar con la API simulada el lote completo, el fallo, el tiempo agotado, el relanzamiento y el token caducado.
- [x] 1.3 Escribir el informe a partir de los estados, el log del worker, los picos de memoria y el tamaño de la base de datos; verificar con datos sintéticos los cálculos por clase y por lote, el dato no disponible y que no aparecen nombres de archivo ni texto.
- [x] 1.4 Añadir `make rehearse AUDIO_DIR=… [RUN=…] [TIMEOUT_HOURS=…]`, que reinicia el worker, mide la base de datos, llama al script, recoge el log del worker y el pico de cada contenedor en su cgroup (v1 o v2) y genera el informe; añadir `rehearsals/` a `.gitignore`.
- [x] 1.5 Comprobar el ensayo con dos clases sintéticas contra `make up` con `INFERENCE_PIPELINE=fake`, que sirve en cualquier equipo, y documentar el comando en el README.

## 2. Copia y restauración de la base de datos (backend) · #119

**Criterios de aceptación:**
- `make db-backup` deja en `backups/` una copia de la base de datos, fuera de Git y sin audio.
- `make db-restore FILE=<copia>` no cambia nada sin una confirmación explícita; con ella, restaura la copia y vuelve a arrancar `backend`, `worker` y `maintenance` con la configuración que tenían, `backend` primero.
- Tras restaurar, el servicio devuelve las clases y los resultados de la copia, los trabajos con el audio vencido quedan en `expired` sin procesarse y los resultados con el plazo vencido se publican, sin pasos propios de la restauración.

**Depende de:** —

- [x] 2.1 Añadir `make db-backup` con `pg_dump` en formato personalizado dentro del servicio `db`, y `backups/` a `.gitignore`.
- [x] 2.2 Añadir `make db-restore FILE=…` con confirmación explícita, parada de `backend`, `worker` y `maintenance`, `pg_restore --clean --if-exists` y arranque de `backend` hasta `/ready` y después de `worker` y `maintenance`.
- [x] 2.3 Comprobar que los tests de E2 y E5 cubren el arranque tras una restauración (trabajo con el audio vencido, resultado con el plazo vencido y audio ausente) y añadir solo el que falte; enlazarlos en el PR.
- [x] 2.4 Probar a mano la copia y la restauración con `make up` y con `make up-prod`, describir el resultado en el PR y actualizar ARCHITECTURE §6 y §9: copias manuales sin audio, Actual; cifrado, programación y conservación, Objetivo.

## 3. Medición del análisis pedagógico (inferencia) · #120

**Criterios de aceptación:**
- `make measure-stages AUDIO=<archivo>` mide también la etapa de análisis sobre la transcripción que produce, en su propio proceso, con sus segundos por minuto de audio, su pico de memoria con llama-server incluido y el número de fragmentos.
- La transcripción no se imprime ni sale del directorio temporal, que se borra al terminar, también si una etapa falla.
- Sin los modelos preparados, el comando termina antes de medir con un mensaje que remite a `make models`.

**Depende de:** —

- [x] 3.1 Guardar la salida de la transcripción y de la diarización en el directorio temporal y combinarla con `assign_speakers` para el análisis.
- [x] 3.2 Añadir la etapa `analyzing` con el `PedagogicalAnalyzer` y la configuración del worker, midiendo también llama-server; verificar con dobles que solo se imprimen números y que el temporal se borra también si una etapa falla.
- [x] 3.3 Comprobar los modelos antes de medir, como `make e2e`; verificar el mensaje cuando faltan.
- [x] 3.4 Medir un audio público o sintético en un equipo con los modelos, describir el resultado en el PR y actualizar la descripción del comando (`DIARIZATION_MAX_SPEAKERS` para grabaciones de más de dos voces).

## 4. Ensayo del lote y capacidad diaria (operación) · #121

**Criterios de aceptación:**
- `make extract-audio IN=<carpeta> OUT=<carpeta>` deja el audio de cada vídeo de una carpeta en Opus mono, aceptado por la API, sin tocar los originales.
- `make measure-stages AUDIO=<archivo> OUT=<carpeta>` guarda en `<carpeta>/<nombre del audio>/` la transcripción con sus hablantes, el análisis y los números de cada etapa; sin `OUT` no guarda nada, como hasta ahora.
- En el equipo de referencia, las 3 clases reales autorizadas se miden con `make measure-stages OUT=…`, sin pasar por la API ni por la base de datos, y sus resultados quedan solo en una carpeta local de Glezino, fuera de Git.
- Con `make up-prod`, uno o dos debates públicos de 30 a 60 minutos y cinco o más voces recorren el servicio con `make rehearse`, y su informe queda fuera de Git (composición confirmada por Glezino en #121).
- ARCHITECTURE §7 registra el equipo, el volumen, los segundos por minuto de cada etapa en las clases reales y en los debates, los picos de memoria, los fallos y reintentos, el almacenamiento por clase y para 14 días, y la capacidad diaria con un worker frente a OBJ-5, deducida y señalada como tal, sin contenido de clase (RNF-04).
- `make e2e` pasa contra `make up-prod`.

**Depende de:** 1, 3

- [x] 4.1 Confirmar con Glezino la composición: las 3 clases reales (dos de unos 45 minutos y una de unos 56, de dos y tres voces) con sus resultados en local, y uno o dos debates de cinco o más voces por la API; los sintéticos no entran.
- [x] 4.2 Añadir `make extract-audio` y la opción `OUT` de `measure-stages`; verificar con dobles que sin `OUT` no queda nada, que con `OUT` se guardan la transcripción, el análisis y los números, y que un fallo no deja temporales. Documentar ambos en el README.
- [x] 4.3 Extraer el audio de las clases reales a una carpeta fuera del repositorio y hacer un piloto con `make measure-stages OUT=…` sobre la más larga; si el worker no cabe en la memoria de Docker o algo falla, parar, documentarlo y proponer el ajuste a Glezino o abrir un bug.
- [x] 4.4 Medir las otras dos clases reales con `make measure-stages OUT=…`, con `DIARIZATION_MAX_SPEAKERS` según sus voces, y guardar solo sus números para §7.
- [x] 4.5 Con `make up-prod`, pasar los debates elegidos por `make rehearse` con un `voices.json` de 8 voces, en tandas con el mismo `RUN`, y ejecutar `make e2e`.
- [x] 4.6 Registrar en ARCHITECTURE §7 los resultados y la capacidad diaria con un worker, y actualizar §11 con lo que cambie en las preguntas abiertas.
- [x] 4.7 Corregir los fallos del análisis que destape el piloto (caché de prompts de llama-server y respuestas en bucle), con el perfil pedagógico en v3, y registrarlos en el diseño y en ARCHITECTURE §7.

## 5. Guía de operación para CoTeach (docs) · #122

**Criterios de aceptación:**
- `docs/OPERATIONS.md` explica los requisitos del equipo, la puesta en marcha con `make up-prod`, los modelos, la purga, la copia y la restauración (qué incluyen, qué no y sus efectos), la actualización del servicio y de los modelos con evaluación previa, el diagnóstico, el ensayo, los límites y cómo preparar y restaurar una demo local, y enlaza en lugar de copiar lo que tiene otro dueño.
- WORKFLOW §2 la registra como dueña de la operación del servicio; README y ARCHITECTURE enlazan a ella sin repetir sus pasos.
- Otra persona del equipo la sigue en un clon limpio hasta levantar el servicio y hacer una copia y una restauración.

**Depende de:** 1, 2

- [x] 5.1 Escribir `docs/OPERATIONS.md` con las secciones de los criterios, con los comandos de las secciones 1 y 2 y los límites enlazados a ARCHITECTURE §7.
- [x] 5.2 Registrarla en el mapa de WORKFLOW §2 y enlazarla desde el README, que conserva la puesta en marcha de desarrollo, y desde ARCHITECTURE §7 y §9.
- [x] 5.3 Pedir a otra persona del equipo que la siga en un clon limpio y corregir lo que falle.

## 6. Ensayo general de la demo y entrega (integración) · #123

**Criterios de aceptación:**
- Con la configuración de producción en el equipo de la demo (`make up-prod-e2e`), `make e2e PROD=1` pasa con la revisión, la aprobación y la publicación automática de E5.
- Las clases de la demo están procesadas con un plazo de revisión que llega al 15, copiadas con `make db-backup`, y una restauración de prueba devuelve el mismo estado en la web.
- La presentación se ensaya completa siguiendo la guía, con su plan B: restaurar la copia y, si el equipo de la demo no puede procesar, enseñar solo lo ya procesado.
- `verify` del cambio completo no deja discrepancias y `service-operation` recoge los requisitos nuevos.

**Depende de:** 1, 2, 3, 4, 5 y la integración de E5 (#106)

- [x] 6.1 Ejecutar `make e2e PROD=1` contra `make up-prod-e2e` (la configuración de producción con los plazos cortos de la prueba) con las pruebas de E5 y anotar el resultado en el PR.
- [x] 6.2 Procesar las clases de la demo con un plazo de revisión que llegue al 15, dejar unas pendientes, aprobar una y dejar que otra se publique sola, y copiarlas con `make db-backup`, fuera de Git. Las clases de la demo son un debate público ya ensayado y audio sintético; las clases reales nunca entran en la base de datos de la demo.
- [x] 6.3 Restaurar la copia, en el equipo de la demo si es otro, y comprobar que la web muestra el mismo estado.
- [ ] 6.4 Ensayar la presentación completa siguiendo la sección de demo de la guía y corregir la guía con lo aprendido.
- [ ] 6.5 Ejecutar `verify` del cambio completo, `sync` y `archive` (skill `pull-requests`) con `Closes #8`; verificar que `openspec validate --strict` pasa y que `service-operation` recoge los requisitos nuevos.
