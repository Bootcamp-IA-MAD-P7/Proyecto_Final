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

- Acceso, cabecera, navegación por rol y biblioteca alcanzan máxima fidelidad posible a las referencias asignadas sin añadir rutas ni datos.
- Docente y alumnado conservan sus permisos, navegación y estados vacíos actuales.
- Los filtros por estado y la ordenación por fecha usan exclusivamente `ClassSummary` ya recibido y no bloquean la adaptación visual principal.
- La historia presenta capturas reales comparadas en los tres rangos de pantalla y recibe aprobación humana.

**Depende de:** 1.

- [ ] 2.1 Adaptar acceso, `AppShell`, cabecera y navegación por rol según la matriz de referencias; verificar rutas existentes, foco, teclado y redirecciones de alumnado.
- [ ] 2.2 Adaptar biblioteca docente, lista de alumnado y estados vacíos con datos contractuales; verificar estados de trabajo, revisión, publicación y acciones de progreso o resultado.
- [ ] 2.3 Añadir filtros locales por estado y ordenación por `submitted_at` después de la composición visual; verificar filtros, orden ascendente/descendente, lista vacía y que no hay nuevas llamadas API.
- [ ] 2.4 Añadir o actualizar pruebas unitarias y de integración de roles, filtros, ordenación, accesibilidad y responsive; verificar que MSW sigue usando solo datos sintéticos contractuales.
- [ ] 2.5 Capturar acceso, shell y biblioteca con Playwright en escritorio, tableta y móvil; comparar con los mockups originales y Persimmon, ajustar y presentar las capturas externas para aprobación humana. Esta historia valida esas pantallas; la matriz responsive transversal completa corresponde a #144.
- [ ] 2.6 Ejecutar lint, tests, build, validación estricta del cambio, `git diff --check` y la revisión independiente de la sección.

## 3. Subida y seguimiento del procesamiento (frontend) · [#142](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/142)

**Criterios de aceptación:**

- La subida, selector, errores y seguimiento preservan su lógica, autorización y mensajes actuales con composición Persimmon.
- Las etapas se muestran localizadas, los indicadores siguen siendo indeterminados sin porcentaje API y los estados no dependen solo del color.
- La historia presenta capturas reales comparadas en los tres rangos de pantalla y recibe aprobación humana.

**Depende de:** 1.

- [ ] 3.1 Adaptar subida, `FilePicker`, avisos, botones y errores a las reglas Persimmon; verificar formatos, 403, foco, teclado y distribución móvil.
- [ ] 3.2 Adaptar progreso, reintento, fallo, expiración y éxito sin modificar estados ni etapas del contrato; verificar las pruebas de seguimiento y ausencia de porcentajes inventados.
- [ ] 3.3 Añadir o actualizar regresiones de accesibilidad, responsive y estados semánticos; verificar que los mocks y la lógica de carga permanecen intactos.
- [ ] 3.4 Capturar subida y procesamiento con Playwright en escritorio, tableta y móvil; comparar con las reglas y patrones de referencia, ajustar y presentar las capturas externas para aprobación humana. Esta historia valida esas pantallas; la matriz responsive transversal completa corresponde a #144.
- [ ] 3.5 Ejecutar lint, tests, build, validación estricta del cambio, `git diff --check` y la revisión independiente de la sección.

## 4. Resultado, revisión y publicación (frontend) · [#143](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/143)

**Criterios de aceptación:**

- Transcripción, repaso, edición, confirmación y publicación alcanzan máxima fidelidad posible a sus referencias sin añadir pestañas, audio, métricas ni contenido inexistente.
- Docente y alumnado conservan revisión, conflictos, autorización, caché por identidad y modo de solo lectura de E5.
- Las seis categorías, estados vacíos y errores contractuales conservan contenido y orden semántico.
- La historia presenta capturas reales comparadas en los tres rangos de pantalla y recibe aprobación humana.

**Depende de:** 1.

- [ ] 4.1 Adaptar transcripción diarizada, resumen y categorías pedagógicas a la composición Persimmon; verificar categorías vacías, localización, marcas temporales, contraste y disposición responsive.
- [ ] 4.2 Adaptar editor, asignación de voces, conflictos, confirmación y estados de publicación sin alterar el flujo E5; verificar pruebas de revisión, foco, diálogo y resultado publicado de solo lectura.
- [ ] 4.3 Verificar autorización, cambio de sesión, caché por identidad y accesos de alumnado frente a las regresiones sincronizadas de E5; confirmar que no se añaden peticiones ni controles docentes redundantes.
- [ ] 4.4 Añadir o actualizar pruebas de accesibilidad, responsive y flujos docente/alumnado; verificar que los resultados MSW permanecen sintéticos y conformes al contrato.
- [ ] 4.5 Capturar resultado, revisión y publicación con Playwright en escritorio, tableta y móvil; comparar con panel de alumnado, transcripción, debrief y modales de referencia, ajustar y presentar las capturas externas para aprobación humana. Esta historia valida esas pantallas; la matriz responsive transversal completa corresponde a #144.
- [ ] 4.6 Ejecutar lint, tests, build, validación estricta del cambio, `git diff --check` y la revisión independiente de la sección.

## 5. Integración y validación de experiencia (integración) · [#144](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/144)

**Criterios de aceptación:**

- Todas las rutas existentes preservan comportamiento, permisos, contrato y accesibilidad con identidad Persimmon.
- Los recorridos E2E críticos de subida, procesamiento, transcripción, análisis, revisión y publicación pasan con la nueva presentación.
- La matriz responsive final de todas las rutas y recorridos críticos en escritorio, tableta y móvil recibe aprobación humana.
- El cambio queda validado, sincronizado y archivado mediante las operaciones disponibles de OpenSpec.

**Depende de:** 1, 2, 3 y 4.

- [ ] 5.1 Ejecutar regresiones de frontend, E2E y comprobaciones de contrato aplicables; verificar que las rutas y los nombres accesibles críticos de E5 y E6 conservan su comportamiento.
- [ ] 5.2 Completar la matriz responsive final de capturas Playwright de todas las rutas y recorridos críticos con datos sintéticos, referencias y metadatos de viewport fuera del repositorio; comparar, ajustar y presentar para aprobación humana.
- [ ] 5.3 Realizar la revisión independiente completa contra proposal, delta, diseño, tareas, permisos y referencias; corregir hallazgos aplicables y volver a validar lo afectado.
- [ ] 5.4 Ejecutar `openspec validate change-frontend-persimmon-experience --strict`, `openspec validate --all --strict`, lint, tests, build, E2E y `git diff --check`; conciliar manualmente especificación, tareas, implementación y evidencia visual.

## Workflow follow-up

- Tras completar la sección 5 y recibir aprobación humana, sincronizar el delta de `frontend-experience` y archivar el cambio con los comandos disponibles de OpenSpec desde el PR de integración.
- Ejecutar después `openspec validate --specs --strict` y `git diff --check`; no se usa `verify` porque no está disponible en la versión instalada.
