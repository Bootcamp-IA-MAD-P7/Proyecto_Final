# Tasks

Una sección por historia ([WORKFLOW §5](../../../WORKFLOW.md#trabajo-por-capas)). Las secciones 1 a 5 solo dependen de lo que ya está en `dev`; la 6 ensaya el flujo completo y espera a las integraciones de E4 (#77) y E5 (#106).

## 1. Duración de las etapas y ensayo por lotes (backend) · #118

**Criterios de aceptación:**
- El worker registra `job stage finished` con el trabajo, la etapa, el resultado y la duración de cada etapa, también cuando falla, sin contenido de la clase.
- `make rehearse AUDIO_DIR=<carpeta>` envía cada audio como una clase, espera a que todos terminen o al tiempo máximo y escribe `report.json` y `report.md` en `rehearsals/<fecha>/` solo con números, estados y códigos.
- Un trabajo fallido no detiene el ensayo; relanzar la misma carpeta no duplica clases.
- `rehearsals/` está fuera de Git y el comando figura en `make help` y en el README.

**Depende de:** —

- [ ] 1.1 Registrar `job stage finished` con `duration_seconds` (reloj monótono), `outcome` y el código de error en el worker; test unitario con el reloj controlado de que se registra al terminar bien y al fallar, sin contenido.
- [ ] 1.2 Escribir `backend/scripts/rehearse.py`: token del emisor de pruebas, envío con clave de idempotencia por archivo, consulta de estados hasta el final o el tiempo máximo e informe; tests con la API simulada para el lote completo, el fallo, el tiempo agotado y el relanzamiento.
- [ ] 1.3 Añadir `make rehearse AUDIO_DIR=… [TIMEOUT=…]`, que muestrea `docker stats` y lee los logs del worker en el equipo y llama al script; añadir `rehearsals/` a `.gitignore`.
- [ ] 1.4 Comprobar el ensayo con dos clases sintéticas de `two-voices.sh` contra `make up` y que el informe no contiene texto ni nombres de archivo; documentar el comando en el README.

## 2. Copia y restauración de la base de datos (backend) · #119

**Criterios de aceptación:**
- `make db-backup` deja una copia de la base de datos en `backups/`, fuera de Git y sin audio.
- `make db-restore FILE=<copia>` pide confirmación, restaura y arranca el worker solo después del ciclo de arranque de `maintenance`.
- Tras restaurar, un trabajo con el audio vencido queda en `expired` sin procesarse, y uno con el audio ausente falla con un error seguro.

**Depende de:** —

- [ ] 2.1 Añadir `make db-backup` con `pg_dump` en el servicio `db` y `backups/` en `.gitignore`.
- [ ] 2.2 Añadir `make db-restore FILE=…` con confirmación, `pg_restore --clean` y el orden de arranque backend → maintenance (ciclo completado) → worker.
- [ ] 2.3 Test de integración sobre PostgreSQL: un trabajo sin terminar con el audio vencido queda `expired` en el primer ciclo de `maintenance` y el worker no lo reclama; un trabajo cuyo audio no existe falla con un error seguro.
- [ ] 2.4 Comprobar a mano copia y restauración con `make up-prod` y describir el resultado en el PR; actualizar ARCHITECTURE §6 y §9.

## 3. Medición del análisis pedagógico (inferencia) · #120

**Criterios de aceptación:**
- `make measure-stages AUDIO=<archivo>` mide también la etapa de análisis con el modelo de E4, en su propio proceso, con segundos por minuto de audio y pico de memoria.
- Sin el modelo preparado, la etapa se informa como no disponible con su código, sin números inventados ni resultados de ejemplo.
- ARCHITECTURE §7 recoge la medición del análisis en el equipo de referencia.

**Depende de:** —

- [ ] 3.1 Añadir la etapa `analyzing` a `measure-stages.py` con el adaptador del worker sobre la transcripción producida; solo números en la salida.
- [ ] 3.2 Informar la etapa como no disponible cuando falta el modelo; test del caso.
- [ ] 3.3 Medir una de las grabaciones del equipo de referencia y añadir la fila del análisis a la tabla de ARCHITECTURE §7.

## 4. Web en configuración de producción y guion de la demo (frontend) · #121

**Criterios de aceptación:**
- Con `make up-prod` y el emisor de pruebas, la web servida por nginx permite subir una clase, ver su progreso, revisarla, aprobarla y verla como alumno, sin errores en la consola ni llamadas a orígenes no configurados.
- El guion de la presentación del 15 está escrito: recorrido, cuentas de prueba, clases ya procesadas que se enseñan y plan B si algo falla.

**Depende de:** —

- [ ] 4.1 Recorrer la web con `make up-prod` y corregir lo que solo falle en la construcción de producción (rutas, variables de entorno, CORS); test si el fallo lo permite.
- [ ] 4.2 Escribir el guion de la demo en `docs/OPERATIONS.md` (sección «Demo»), con las clases que se procesan antes y el plan B.

## 5. Guía de operación para CoTeach (docs) · #122

**Criterios de aceptación:**
- `docs/OPERATIONS.md` explica requisitos del equipo, puesta en marcha con `make up-prod`, modelos, purga, copia y restauración, actualización de modelos con evaluación previa, diagnóstico y límites, y enlaza en lugar de copiar.
- WORKFLOW §2 la registra como dueña de la operación; README y ARCHITECTURE enlazan a ella sin repetir sus pasos.
- Otra persona del equipo la sigue en un clon limpio hasta tener el servicio levantado.

**Depende de:** —

- [ ] 5.1 Escribir `docs/OPERATIONS.md` con las secciones de los criterios y un hueco para los comandos de las secciones 1 y 2 si aún no están en `dev`.
- [ ] 5.2 Registrarla en el mapa de WORKFLOW §2 y enlazarla desde README y ARCHITECTURE §7 y §9.
- [ ] 5.3 Pedir a otra persona del equipo que la siga en un clon limpio y corregir lo que falle.

## 6. Ensayo del lote de extremo a extremo (integración) · #123

**Criterios de aceptación:**
- Con `make up-prod`, un lote de 8 a 10 clases públicas y sintéticas (composición confirmada por Glezino) recorre recepción, transcripción, análisis, revisión y publicación, y `make rehearse` produce su informe.
- Las clases reales autorizadas se miden solo con `make measure-stages`, sin pasar por la API ni guardar transcripción ni hablantes.
- ARCHITECTURE §7 registra el volumen ensayado, el equipo, los tiempos por etapa, los picos de memoria, los fallos y los límites para diez clases diarias, sin contenido de clase (RNF-04).
- La guía de operación tiene los comandos reales y una restauración ensayada sobre la base de datos del lote.
- `make ci` pasa y `verify` del cambio completo no deja discrepancias.

**Depende de:** 1, 2, 3, 4, 5 y las integraciones de E4 (#77) y E5 (#106)

- [ ] 6.1 Confirmar con Glezino la composición del lote (debates públicos y sintéticas) y preparar la carpeta en su equipo, fuera del repositorio.
- [ ] 6.2 Ejecutar `make rehearse` con el lote sobre `make up-prod` y guardar el informe fuera de Git.
- [ ] 6.3 Medir las clases reales autorizadas con `make measure-stages` en el mismo equipo y guardar solo sus números.
- [ ] 6.4 Aprobar una clase del lote y dejar que otra se publique sola con un plazo corto; verificar lo que ve el alumnado.
- [ ] 6.5 Copiar la base de datos del lote, restaurarla y comprobar que el servicio vuelve al mismo estado.
- [ ] 6.6 Registrar los resultados del lote y de las clases reales, y los límites, en ARCHITECTURE §7 y completar la guía de operación con los comandos reales.
- [ ] 6.7 Ejecutar `verify` del cambio completo, `sync` y `archive` (skill `pull-requests`) con `Closes #8`; verificar que `openspec validate --strict` pasa y que `service-operation` recoge los requisitos nuevos.
