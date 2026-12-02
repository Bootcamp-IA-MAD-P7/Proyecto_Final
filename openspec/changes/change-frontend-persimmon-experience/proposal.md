# Proposal

## Why

La web de CoTeach-AI ya permite completar el flujo del MVP, pero su identidad y composición visual todavía corresponden al sistema previo. Para el ensayo y la entrega final, las pantallas existentes deben trasladar con la máxima fidelidad posible la experiencia de los mockups aprobados y la identidad Persimmon, sin alterar las reglas de negocio, la privacidad ni el contrato.

La épica [#139](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/139) agrupa esta mejora transversal independiente de E5 y E6. `design.md` de Lai y los cuatro PNG adaptados son la referencia directa de identidad; los cuatro mockups originales de `docs/design/mockups/` conservan la estructura y experiencia por pantalla. `philosophy.md` no estaba disponible en el paquete de referencia y se documentará como una limitación pendiente de contraste, sin bloquear el trabajo.

## What Changes

- Adoptar los tokens Persimmon aprobados, Fraunces y Schibsted Grotesk locales, y la iconografía SVG coherente en las pantallas existentes.
- Adaptar el logotipo existente a la paleta Persimmon sin cambiar la denominación CoTeach-AI.
- Rediseñar la composición, proporciones, jerarquía tipográfica, distribución, espaciado, tarjetas, navegación y estados de acceso, clases, subida, seguimiento, resultado, revisión y publicación; no se trata de una sustitución aislada de colores y fuentes.
- Añadir filtros locales por estado y ordenación por fecha sobre las clases ya devueltas por el contrato, como mejora secundaria que no bloquea la fidelidad visual principal.
- Validar los fundamentos cromáticos, tipográficos y los componentes compartidos con una captura de escritorio y aprobación humana en la historia de fundamentos; validar visualmente cada pantalla adaptada en su historia y completar la matriz responsive transversal en la historia de integración.
- Documentar la procedencia y licencia de fuentes, las referencias visuales, los activos autorizados y la limitación de `philosophy.md`.

## Capabilities

### New Capabilities

- Ninguna.

### Modified Capabilities

- `frontend-experience`: sustituye la identidad visual anterior por Persimmon, exige fidelidad verificable a las referencias aprobadas y añade exploración local accesible de las clases visibles, sin cambiar rutas, autorización ni contrato.

## Impact

- Afecta a `frontend/`, en especial tokens, estilos, componentes, layouts, pantallas y pruebas de frontend/E2E.
- Afecta a `docs/design/` y a `docs/ROADMAP.md` para registrar la referencia Persimmon y E8.
- Se apoya en RF-01 a RF-05 y RNF-01 al representar sus flujos existentes, y en RNF-03 al autoalojar fuentes libres sin una dependencia externa de ejecución.
- No modifica backend, worker, maintenance, OpenAPI, contratos, autorización, caché por identidad ni lógica de negocio.
