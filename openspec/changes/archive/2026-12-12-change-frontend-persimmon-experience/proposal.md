# Proposal

## Why

La web de CoTeach-AI ya permite completar el flujo del MVP, pero su identidad y composición visual todavía corresponden al sistema previo. Para el ensayo y la entrega final, las pantallas existentes deben trasladar con la máxima fidelidad posible las cinco propuestas HTML aprobadas —acceso, panel docente, biblioteca, panel de aprendizaje y panel del alumno— y la identidad Persimmon, sin alterar las reglas de negocio, la privacidad ni el contrato.

La épica [#139](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/139) agrupa esta mejora transversal independiente de E5 y E6. `design.md` de Lai y los cuatro PNG adaptados son la referencia directa de identidad; los cuatro mockups originales de `docs/design/mockups/` conservan la estructura y experiencia por pantalla. `philosophy.md` no estaba disponible en el paquete de referencia y se documentará como una limitación pendiente de contraste, sin bloquear el trabajo.

## What Changes

- Adoptar los tokens Persimmon aprobados, Fraunces y Schibsted Grotesk locales, y la iconografía SVG coherente en las pantallas existentes.
- Adaptar el logotipo existente a la paleta Persimmon sin cambiar la denominación CoTeach-AI.
- Rediseñar la composición, proporciones, jerarquía tipográfica, distribución, espaciado, tarjetas, navegación y estados de acceso, clases, subida, seguimiento, resultado, revisión y publicación; no se trata de una sustitución aislada de colores y fuentes.
- Conservar los elementos visuales aprobados de agenda, calendario, recursos, preparación, audio, participación y navegación completa como superficies demostrativas no operativas. Estos elementos no crearán rutas, peticiones, persistencia, permisos ni acciones simuladas.
- Mostrar datos sintéticos en esas superficies exclusivamente con un modo explícito de demostración del frontend; fuera de ese modo, conservarán su composición con una indicación clara de que la capacidad está prevista y no está disponible.
- Añadir filtros locales por estado y ordenación por fecha sobre las clases ya devueltas por el contrato, como mejora secundaria que no bloquea la fidelidad visual principal.
- Validar los fundamentos cromáticos, tipográficos y los componentes compartidos con una captura de escritorio y aprobación humana en la historia de fundamentos; validar visualmente cada pantalla adaptada en su historia y completar la matriz responsive transversal en la historia de integración.
- Documentar la procedencia y licencia de fuentes, las referencias visuales, los activos autorizados y la limitación de `philosophy.md`.

## Capabilities

### New Capabilities

- Ninguna.

### Modified Capabilities

- `frontend-experience`: sustituye la identidad visual anterior por Persimmon, exige fidelidad verificable a las cinco referencias aprobadas y distingue contenido contractual de superficies demostrativas no operativas, sin cambiar autorización, contrato ni capacidades del MVP.

## Impact

- Afecta a `frontend/`, en especial tokens, estilos, componentes, layouts, pantallas, configuración explícita de demostración y pruebas de frontend/E2E.
- Afecta a `docs/design/` y a `docs/ROADMAP.md` para registrar la referencia Persimmon y E8.
- Se apoya en RF-01 a RF-05 y RNF-01 al representar sus flujos existentes, y en RNF-03 al autoalojar fuentes libres sin una dependencia externa de ejecución.
- No modifica backend, worker, maintenance, OpenAPI, contratos, autorización, caché por identidad ni lógica de negocio; tampoco implementa las capacidades futuras representadas visualmente.
