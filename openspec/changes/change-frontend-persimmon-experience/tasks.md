# Tasks

Plan de la funcionalidad `change-frontend-persimmon-experience` de E8, épica [#139](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/139). Las cinco secciones son historias frontend independientes que reutilizan el contrato, las rutas y los componentes existentes; no hay una historia de contrato ni backend. Cada historia conserva evidencias de validación visual fuera del repositorio con datos sintéticos y espera aprobación humana de sus capturas antes de marcar sus tareas como terminadas.

## 1. Fundamentos Persimmon y componentes compartidos (frontend) · [#140](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/140)

**Criterios de aceptación:**

- Las fuentes locales, tokens, foco, contraste y movimiento reducido siguen `design.md` de Lai; no hay colores inline ni solicitudes de fuentes externas.
- El logotipo conserva CoTeach-AI y la iconografía SVG solo cubre acciones ya implementadas.
- Los componentes compartidos y sus estados reproducen el acabado Persimmon sin alterar comportamiento ni semántica.
- Los fundamentos cromáticos, tipográficos y los componentes compartidos se presentan en una captura real de escritorio y reciben aprobación humana; esa aprobación no valida la composición definitiva de las pantallas ni su respuesta responsive completa.

**Depende de:** —

- [x] 1.1 Documentar en `docs/design/` la matriz de referencias, los activos autorizados, la procedencia y licencia OFL-1.1 de fuentes, y la ausencia de `philosophy.md`; verificar enlaces, licencias y límites de reutilización.
- [x] 1.2 Incorporar Fraunces y Schibsted Grotesk locales con hashes, `font-display: swap`, fallbacks y numerales tabulares; verificar que el frontend no solicita fuentes de terceros.
- [x] 1.3 Migrar tokens, reset y estilos globales al sistema Persimmon, incluido contraste AA, foco de 2 px con offset y `prefers-reduced-motion`; verificar con pruebas de contraste y estilos.
- [x] 1.4 Adaptar el SVG de marca y ampliar solo los iconos necesarios para acciones existentes; verificar nombres accesibles, foco limitado a la marca y ausencia de caracteres usados como iconos.
- [x] 1.5 Adaptar `Button`, `Card`, `StatusBadge`, avisos, progreso y selector de archivo; verificar variantes, estados, teclado y pruebas unitarias existentes o nuevas.
- [x] 1.6 Capturar los fundamentos y componentes compartidos con Playwright en escritorio usando datos sintéticos; comparar con los PNG Persimmon y presentar la captura externa para aprobación humana, dejando expresamente la composición de pantallas para #141, #142 y #143, y la validación responsive transversal para #144.
- [x] 1.7 Ejecutar lint, tests, build, `openspec validate change-frontend-persimmon-experience --strict`, `git diff --check` y la revisión independiente de la sección.

## 2. Acceso, shell y biblioteca de clases (frontend) · [#141](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/141)

**Criterios de aceptación:**

- Acceso, shell, paneles iniciales, navegación por rol y bibliotecas alcanzan máxima fidelidad posible a `acceso.html`, `panel-docente.html`, `biblioteca-clases.html`, `panel-aprendizaje.html` y `biblioteca-estudiante.html`.
- Los elementos futuros aprobados conservan su composición como demostrativos identificados, no navegables y no operativos; los datos sintéticos solo aparecen con el modo explícito de demostración.
- Docente y alumnado conservan permisos, navegación, estados vacíos, datos contractuales y acciones reales actuales.
- La biblioteca docente usa una tabla compacta con columnas alineadas y sin etiquetas repetidas; la del alumnado se presenta como cuaderno personal. Los filtros por estado y la ordenación por fecha usan exclusivamente `ClassSummary` y siguen siendo secundarios.
- La historia presenta capturas reales comparadas en los tres rangos de pantalla y recibe aprobación humana.

**Depende de:** 1.

- [x] 2.1 Adaptar acceso, `AppShell`, cabecera y navegación por rol a las cinco referencias aprobadas; incluir nodos futuros no navegables, leyenda global, foco, teclado y redirecciones de alumnado sin alterar permisos.
- [x] 2.2 Incorporar el panel inicial docente y el panel de aprendizaje de alumnado; reutilizar datos contractuales para clases y revisiones disponibles, y superficies demostrativas explícitas para agenda, próximas sesiones, grabaciones, preparación y recursos.
- [x] 2.3 Adaptar la biblioteca docente y el cuaderno de alumnado; separar sus composiciones, corregir la alineación de columnas y la duplicación de etiquetas, y mantener estados de trabajo, revisión, publicación y acciones reales de progreso o resultado.
- [x] 2.4 Mantener filtros locales por estado y ordenación por `submitted_at`; verificar orden ascendente/descendente, lista vacía y ausencia de llamadas API adicionales.
- [x] 2.5 Añadir o actualizar pruebas unitarias y de integración de rutas, roles, contenido contractual, superficies demostrativas, filtros, ordenación, accesibilidad y responsive; verificar que MSW sigue usando solo datos sintéticos contractuales.
- [x] 2.6 Capturar acceso, shell, ambos paneles iniciales y bibliotecas con Playwright en escritorio, tableta y móvil; comparar con las cinco referencias y presentar las capturas externas para aprobación humana. Aprobación visual de escritorio, tableta y móvil registrada por la responsable de frontend. Esta historia valida esas pantallas; la matriz responsive transversal completa corresponde a #144.
- [x] 2.7 Ejecutar lint, tests, build, validación estricta del cambio, `git diff --check` y la revisión independiente de la sección.

## 3. Subida y seguimiento del procesamiento (frontend) · [#142](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/142)

**Criterios de aceptación:**

- La subida, selector, errores y seguimiento preservan su lógica, autorización y mensajes actuales con composición Persimmon.
- Las etapas se muestran localizadas, los indicadores siguen siendo indeterminados sin porcentaje API y los estados no dependen solo del color.
- La presentación conserva la jerarquía del shell y distingue cualquier superficie demostrativa compartida sin incorporar una operación de subida o procesamiento inexistente.
- La historia presenta capturas reales comparadas en los tres rangos de pantalla y recibe aprobación humana.

**Depende de:** 1.

- [x] 3.1 Adaptar subida, `FilePicker`, avisos, botones y errores a las reglas Persimmon y al shell aprobado; verificar formatos, 403, foco, teclado y distribución móvil sin introducir operaciones demostrativas.
- [x] 3.2 Adaptar progreso, reintento, fallo, expiración y éxito sin modificar estados ni etapas del contrato; verificar las pruebas de seguimiento y ausencia de porcentajes inventados.
- [x] 3.3 Añadir o actualizar regresiones de accesibilidad, responsive y estados semánticos; verificar que los mocks y la lógica de carga permanecen intactos.
- [x] 3.4 Capturar subida y procesamiento con Playwright en escritorio, tableta y móvil; comparar con las reglas y patrones de referencia, ajustar y presentar las capturas externas para aprobación humana. Aprobación visual de escritorio, tableta y móvil registrada. Esta historia valida esas pantallas; la matriz responsive transversal completa corresponde a #144.
- [x] 3.5 Ejecutar lint, tests, build, validación estricta del cambio, `git diff --check` y la revisión independiente de la sección.

## 4. Resultado, revisión y publicación (frontend) · [#143](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/143)

**Criterios de aceptación:**

- Transcripción, repaso, edición, confirmación y publicación alcanzan máxima fidelidad posible a `panel-alumno.html`, `mockup-transcript.html`, `mockup-debrief.html` y `mockup-modals.html`; calendario, pestañas futuras, audio, participación, preparación y notas se conservan como superficies demostrativas no operativas.
- Docente y alumnado conservan revisión, conflictos, autorización, caché por identidad y modo de solo lectura de E5.
- Las seis categorías, estados vacíos y errores contractuales conservan contenido y orden semántico.
- La historia presenta capturas reales comparadas en los tres rangos de pantalla y recibe aprobación humana.

**Depende de:** 1.

- [x] 4.1 Adaptar resultado de alumnado, transcripción diarizada, resumen y categorías pedagógicas a la composición de `panel-alumno.html`; conservar calendario, pestañas, audio, participación, preparación y notas como superficies demostrativas identificadas y no operativas, y verificar categorías vacías, localización, marcas temporales, contraste y disposición responsive.
- [x] 4.2 Adaptar editor, asignación de voces, conflictos, confirmación y estados de publicación sin alterar el flujo E5; verificar pruebas de revisión, foco, diálogo y resultado publicado de solo lectura, y que ninguna superficie demostrativa suplanta contenido contractual.
- [x] 4.3 Verificar autorización, cambio de sesión, caché por identidad y accesos de alumnado frente a las regresiones sincronizadas de E5; confirmar que no se añaden peticiones ni controles docentes redundantes.
- [x] 4.4 Añadir o actualizar pruebas de accesibilidad, responsive, flujos docente/alumnado y separación de contenido real/demostrativo; verificar que los resultados MSW permanecen sintéticos y conformes al contrato.
- [x] 4.5 Validar resultado, revisión y publicación en escritorio, tableta y móvil frente a panel de alumnado, transcripción, debrief y modales de referencia; ajustar y presentar para aprobación humana. Aprobación visual y funcional manual registrada para los tres rangos. La generación de capturas Playwright no pudo persistir evidencias siguiendo el flujo autenticado real con sesión en memoria, sin alterar la aplicación; la evidencia automatizada se traslada explícitamente a 5.2 y sigue siendo obligatoria allí. Esta historia valida esas pantallas; la matriz responsive transversal completa corresponde a #144.
- [x] 4.6 Ejecutar lint, tests, build, validación estricta del cambio, `git diff --check` y la revisión independiente de la sección. Tests, lint, TypeScript, build, validación estricta y revisión independiente superados; `git diff --check` ejecutado sin errores por la persona responsable.

## 5. Integración y validación de experiencia (integración) · [#144](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/144)

**Criterios de aceptación:**

- Todas las rutas existentes preservan comportamiento, permisos, contrato y accesibilidad con identidad Persimmon.
- Los recorridos E2E críticos de subida, procesamiento, transcripción, análisis, revisión y publicación pasan con la nueva presentación.
- La matriz responsive final acredita fidelidad a las cinco propuestas aprobadas y la separación entre contenido contractual y demostrativo en escritorio, tableta y móvil, con aprobación humana.
- El cambio queda validado, sincronizado y archivado mediante las operaciones disponibles de OpenSpec.

**Depende de:** 1, 2, 3 y 4.

- [x] 5.1 Ejecutar regresiones de frontend, E2E y comprobaciones de contrato aplicables; verificar que las rutas y los nombres accesibles críticos de E5 y E6 conservan su comportamiento y que los elementos demostrativos no emiten solicitudes ni operaciones. E2E real ejecutado desde Git Bash con `COMPOSE_PROJECT_NAME=coteach-e4-integration`, reutilizando los tres modelos locales sin descarga: 4 pruebas superadas en 9,5 min (revisión y publicación docente con acceso exclusivo del alumno, publicación automática, grabación sin voz y rechazo de audio no admitido).
- [x] 5.2 Completar la matriz responsive final de capturas Playwright de las cinco referencias, rutas y recorridos críticos con datos sintéticos, referencias y metadatos de viewport fuera del repositorio; comparar, ajustar y presentar para aprobación humana, diferenciando el modo demostración del contenido contractual. Incluir obligatoriamente resultado de alumnado, revisión docente, confirmación y resultado publicado de #143, cuya evidencia automatizada se traslada desde 4.5 tras el problema de persistencia de capturas con sesión autenticada en memoria. Matriz de 36 capturas Playwright aprobada visualmente por la responsable de frontend.
- [x] 5.3 Realizar la revisión independiente completa contra proposal, delta, diseño, tareas, permisos, separación real/demostrativa y referencias; corregir hallazgos aplicables y volver a validar lo afectado. La revisión identificó dos hallazgos P2 de separación del modo demostrativo: datos sintéticos en el panel de estudiante y en el calendario/sesiones del resultado cuando `VITE_DEMO_CONTENT=false`. Se sustituyeron por copy neutral y se añadieron pruebas explícitas; la revisión de seguimiento no encontró hallazgos accionables (38 pruebas dirigidas correctas).
- [x] 5.4 Ejecutar `openspec validate change-frontend-persimmon-experience --strict`, `openspec validate --all --strict`, lint, tests, build, E2E y `git diff --check`; conciliar manualmente especificación, tareas, implementación y evidencia visual. Correctos: 135 pruebas frontend, lint con TypeScript y comprobación OpenAPI, build, `git diff --check`, validación estricta del cambio y E2E real posterior a 5.3 con `COMPOSE_PROJECT_NAME=coteach-e4-integration` (4 pruebas superadas en 9,4 min con modelos reales). La validación global estricta sigue pendiente exclusivamente por el bloqueo heredado de `service-operation` (requirement 11 superior a 500 caracteres); no se modifica dentro de esta historia.

## 6. Scroll independiente de resultados (frontend) · [#198](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/198)

**Criterios de aceptación:**

- En escritorio, transcripción y repaso pedagógico mantienen regiones de scroll independientes y accesibles en la lectura y edición docente.
- En tableta y móvil, el resultado conserva el scroll natural de la página sin scrolls anidados ni desbordamiento horizontal.
- Las acciones docentes, permisos, contrato y contenido del resultado no cambian.

**Depende de:** 4.

- [x] 6.1 Adaptar las regiones de transcripción y repaso de lectura y edición para usar scroll independiente solo en escritorio, preservando las acciones docentes fuera de ellas.
- [x] 6.2 Añadir regresiones de accesibilidad y responsive para foco visible, lectura y edición de resultados extensos.
- [x] 6.3 Ejecutar tests, lint, E2E y validaciones OpenSpec aplicables; comprobar vistas docente y alumnado en escritorio, tableta y móvil.

## Workflow follow-up

- Tras completar la sección 5 y recibir aprobación humana, sincronizar el delta de `frontend-experience` y archivar el cambio con los comandos disponibles de OpenSpec desde el PR de integración.
- Ejecutar después `openspec validate --specs --strict` y `git diff --check`; no se usa `verify` porque no está disponible en la versión instalada.
