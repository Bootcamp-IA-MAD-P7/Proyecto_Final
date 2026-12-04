# Tasks

## 1. Arreglar los enlaces a cambios archivados (docs) · #158

**Criterios de aceptación:**

- El enlace de `docs/ARCHITECTURE.md` §5 apunta a `openspec/changes/archive/2026-12-02-add-review-and-publication/design.md#cabecera-y-versiones-inmutables`.
- Ningún documento fuera de `openspec/changes/archive/` enlaza a un cambio archivado por su ruta antigua.

**Depende de:** —

- [x] 1.1 Corregir el enlace de `docs/ARCHITECTURE.md` §5.
- [ ] 1.2 Corregir en `docs/ROADMAP.md` los enlaces a `add-class-reception`, `add-pedagogical-analysis` y `add-review-and-publication`.
- [ ] 1.3 Comprobar con un script que no queda ningún enlace relativo roto en los `.md` fuera de `openspec/changes/archive/`, y que el ancla existe.

## 2. Integración y archivo del cambio (integración)

**Criterios de aceptación:**

- El cambio pasa `verify` y queda archivado con `--skip-specs`.

**Depende de:** 1

- [ ] 2.1 Ejecutar `verify` del cambio completo y corregir los hallazgos dentro del alcance.
- [ ] 2.2 Archivar con `--skip-specs`; verificar que el commit de archive solo contiene el archivo del cambio.
