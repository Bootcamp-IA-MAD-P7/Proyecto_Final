# Design

## Context

Ver [proposal.md](proposal.md). La capacidad `frontend-experience` ya cubre diez requisitos: identidad, responsive, autorización visual, ausencia de simulación, procesamiento localizado, transcripción y análisis pedagógico, revisión y lista de clases. El frontend React dispone de tokens CSS, componentes reutilizables, `AppShell`, MSW, pruebas unitarias y E2E Playwright.

La base es `dev` tras el archivado de E5: los requisitos de revisión, publicación y lista ya pertenecen a la especificación principal. E8 no modifica sus contratos ni reglas. Los cuatro mockups de `docs/design/mockups/` son la referencia de estructura y experiencia; `Panel CoTeach-AI para profesoras-2.png`, `Panel CoTeach-AI_ Agenda y aprendizaje-1.png`, `Panel de CoTeach‑AI para profesores-4.png` y `Panel docente CoTeach-AI en terracota-3.png`, en `C:\devF5\projects\CoTeach-design-reference`, son referencia directa de identidad y acabado. `design.md` está incluido en `coteach-mockups.zip`; `philosophy.md` no está disponible y se registra como limitación.

## Goals / Non-Goals

**Goals:**

- Reproducir con máxima fidelidad posible la composición y el acabado visual de las cinco propuestas HTML aprobadas en todas las rutas existentes.
- Conservar la riqueza visual de agenda, calendario, recursos, preparación, audio, participación y navegación completa como superficies demostrativas claramente separadas del flujo real.
- Centralizar Persimmon en tokens y componentes compartidos para evitar estilos divergentes.
- Conservar permisos, privacidad, estados, rutas, contrato, caché por identidad y flujos existentes.
- Validar los fundamentos y componentes compartidos en escritorio; validar las pantallas que se adapten en sus historias y completar la matriz responsive transversal en la integración, siempre con capturas externas y aprobación humana.

**Non-Goals:**

- No añadir backend, endpoints, campos, permisos, persistencia, operaciones, rutas de producto ni reglas de autorización.
- No convertir agenda, calendario, recursos, reproductor, preparación, participación, notas, filtros futuros o módulos de vocabulario en capacidades funcionales del MVP.
- No usar los datos personales, imágenes o controles de ejemplo incluidos en referencias.
- No usar Google Fonts ni una dependencia de iconos durante la ejecución.

## Decisions

### Referencias, precedencia y matriz por pantalla

`design.md` de Lai prevalece ante diferencias entre referencias. Los mockups originales determinan qué estructura trasladar; los PNG Persimmon determinan su identidad. Las cinco propuestas HTML definitivas son la referencia directa y aprobada para trasladar esa combinación a React. La implementación documentará esta matriz sin inferir capacidades fuera del contrato:

| Ruta o superficie | Estructura CoTeach-AI | Identidad Persimmon/Lai | Límite funcional |
|---|---|---|---|
| Acceso | `acceso.html` | `mockup-onboarding.html` | Mantiene los perfiles sintéticos y su autenticación real; no crea onboarding. |
| Inicio docente y shell | `panel-docente.html` | `Panel CoTeach-AI para profesoras-2.png`, `Panel de CoTeach‑AI para profesores-4.png`, `Panel docente CoTeach-AI en terracota-3.png` y `mockup-teacher.html` | Clases y revisiones disponibles usan datos contractuales; agenda, sesiones, grabaciones, grupos y recursos son demostrativos. |
| Biblioteca docente | `biblioteca-clases.html` y `biblioteca-docente.html` | `Panel CoTeach-AI para profesoras-2.png`, `Panel CoTeach-AI_ Agenda y aprendizaje-1.png`, `Panel de CoTeach‑AI para profesores-4.png`, `Panel docente CoTeach-AI en terracota-3.png` y `mockup-teacher.html` | Estados, fecha y acciones usan el contrato; búsqueda, idioma, grupo y modalidad son demostrativos. |
| Inicio de aprendizaje y shell | `panel-aprendizaje.html` | `mockup-student.html` | Clases publicadas usan el contrato; agenda, próxima clase, recursos y preparación son demostrativos. |
| Biblioteca y resultado de alumnado | `biblioteca-estudiante.html` y `panel-alumno.html` | `mockup-student.html`, `mockup-transcript.html` y `mockup-debrief.html` | Resultados publicados, transcripción y análisis son reales; calendario, audio, participación, notas, preparación y pestañas futuras son demostrativos. |
| Subida | CTA de `Biblioteca_de_clases_CoTeach-AI-3.png` | `mockup-modals.html` y reglas de componentes | No añade metadatos ni consentimiento nuevo. |
| Procesamiento | Sin equivalente directo | `mockup-lesson.html`, `mockup-modals.html` y reglas de estados | No representa clase en vivo ni porcentajes no aportados por API. |
| Resultado de alumnado | `panel-alumno.html` | `mockup-transcript.html` y `mockup-debrief.html` | No añade audio, notas, recursos o métricas funcionales. |
| Revisión docente | Panel docente y biblioteca originales | `mockup-transcript.html`, `mockup-debrief.html`, `mockup-modals.html` | Conserva edición, conflicto y publicación de E5. |

### Tokens, fuentes y activos

Los tokens Persimmon se expresarán como variables CSS semánticas, sin colores inline: `#FAF6F0`, `#F3ECE1`, `#1A1815`, `#4A443C`, `#6E665C`, `#E7DFD2`, `#B5452E`, `#96381F`, `#F6E2D9`, `#2E7D5B`, `#E05445` y, solo sobre fondos oscuros, `#A9A093`. `#D95D39` solo podrá ser decorativo, nunca texto o fondo de acción.

Fraunces y Schibsted Grotesk se autoalojarán como WOFF2 con su licencia SIL Open Font License 1.1, origen, revisión y hash documentados. `font-display: swap` conserva la disponibilidad si la fuente aún no ha cargado. Fraunces se limita a marca y jerarquía display sin cursiva; Schibsted Grotesk se usa en interfaz, contenido y controles; fechas, horas y números usan numerales tabulares.

Se adapta el SVG de CoTeach-AI a Persimmon y se amplía solo el set SVG necesario para acciones ya existentes. Los SVG inline de Lai son ejemplos, no una biblioteca de activos autorizados. Las referencias no aportan fotografías, ilustraciones ni logotipo aislado reutilizables.

### Contenido contractual y superficies demostrativas

Todo dato disponible mediante el contrato conserva su fuente, sus permisos y su flujo real: clases visibles, estados, fechas, progreso, resultados, transcripción, análisis, revisión y publicación no se sustituyen por datos demostrativos. Los bloques futuros conservan la composición aprobada, pero no son enlaces ni controles operativos, se anuncian mediante una leyenda global y un indicador discreto, y no desencadenan solicitudes ni cambian estado.

El modo explícito `VITE_DEMO_CONTENT=true` permite mostrar exclusivamente en la demostración los ejemplos sintéticos aprobados para esas superficies. Fuera de ese modo, las mismas superficies usan copy neutral de disponibilidad futura, sin fechas, métricas, alumnado, clases ni otros datos ficticios. La configuración no altera el contrato, los permisos ni la caché.

### Rutas de presentación y navegación

La ruta existente `/` mostrará el panel inicial del rol y `/classes` su biblioteca, reutilizando `GET /v1/classes`; no se crean rutas API ni rutas de producto futuras. Los nodos visuales futuros de la barra lateral serán elementos no navegables, con nombre accesible que indica su carácter demostrativo. Las acciones reales conservan enlace, teclado, foco y autorización de API.

### Componentes y composición

Se reutilizan `Button`, `Card`, `StatusBadge`, `FilePicker`, `InlineNotice`, `ProgressIndicator`, `ClassList`, paneles de resultado, editor y layouts. Se ajustan sus variantes compartidas antes de cambiar pantallas. Las tarjetas usan radio de 16 px, botones 10 px y chips completos; las acciones primarias usan terracota y los estados no dependen solo del color.

El shell y cada pantalla se recomponen para reflejar jerarquía editorial, densidad y alineaciones de sus referencias. Docencia usa una biblioteca de gestión con tabla compacta y columnas alineadas; alumnado, un cuaderno personal con filas de aprendizaje. Las etiquetas de columna aparecen una única vez en escritorio y se trasladan a la fila solo cuando el diseño responsive oculta la cabecera. En tableta y móvil se conserva toda acción real en una columna o disposición equivalente sin desplazamiento horizontal.

### Filtros y ordenación secundarios

La biblioteca podrá derivar filtros solo de `job_state`, `review` y `publication`, y ordenar localmente por `submitted_at`. La búsqueda textual y los filtros por idioma, grupo o modalidad se representan solo como demostrativos no operativos; no se implementan paginación ni consultas adicionales. La composición y accesibilidad visual se terminan antes de esta mejora, que no bloquea la presentación.

### Accesibilidad, movimiento y validación

El foco visible será un contorno terracota de 2 px con offset de 2 px; se conserva la semántica, el orden de tabulación y los nombres accesibles actuales. Las transiciones serán sutiles y se desactivarán con `prefers-reduced-motion`. Las pruebas de contraste validarán textos, controles, foco y estados contra WCAG AA.

La historia de fundamentos ejecutará el frontend real con MSW y datos sintéticos existentes y conservará fuera del repositorio una captura de escritorio de los tokens y componentes compartidos. Esa aprobación humana acredita la base cromática, tipográfica y de componentes, no la composición definitiva de las pantallas ni su respuesta completa en todos los anchos.

Las historias que adapten pantallas generarán con Playwright sus capturas de escritorio, tableta y móvil fuera del repositorio; las compararán con sus referencias concretas y las presentarán para aprobación humana. La historia de integración completará la matriz responsive transversal de todas las rutas y recorridos críticos antes del cierre del cambio.

## Risks / Trade-offs

- [Las referencias contienen capacidades inexistentes] → Las superficies demostrativas permanecen no interactivas, con leyenda global, indicador accesible y sin peticiones ni operaciones.
- [La máxima fidelidad entra en conflicto con datos disponibles] → Los bloques reales usan el contrato; los demostrativos solo muestran datos sintéticos en el modo explícito de demostración y copy neutral fuera de él.
- [Fuentes o activos sin trazabilidad] → Solo se autoalojan fuentes de licencia verificada; no se reutilizan imágenes, ilustraciones o SVG de referencia sin autorización.
- [Cambio de tokens afecta todas las vistas] → Componentes compartidos y pruebas de contraste/revisión visual reducen divergencias.
- [Regresión de E5/E6] → Se preservan rutas, semántica, autorización y E2E; la revisión/publicación usa los escenarios ya sincronizados.
- [Ausencia de `philosophy.md`] → Se documenta la limitación y se contrasta después sin inventar compromisos de producto.

## Migration Plan

1. Incorporar fuentes, tokens, activos permitidos y componentes compartidos con regresiones de contraste y accesibilidad.
2. Adaptar las pantallas por historias independientes y validar visualmente cada una antes de integrarla.
3. Ejecutar la integración sobre rutas, MSW y E2E ya existentes.
4. Sincronizar el delta de `frontend-experience` y archivar el cambio desde la historia de integración.

Vuelta atrás: cada historia conserva cambios acotados a estilos y componentes; retirar el cambio restaura los tokens y composición previos sin migración de datos ni compatibilidad de API.

## Open Questions

- El contenido de `philosophy.md`, cuando se facilite, se contrastará con las decisiones de copy y diseño. Solo requerirá actualizar el cambio si contradice una regla aprobada de `design.md` o el alcance del MVP.
