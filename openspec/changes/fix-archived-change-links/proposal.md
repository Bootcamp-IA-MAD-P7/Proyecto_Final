# Proposal

## Why

`docs/ARCHITECTURE.md` §5 enlaza al diseño de `add-review-and-publication` en `openspec/changes/`, pero el cambio está archivado y el enlace da 404 (issue #158, épica E6 #8). `docs/ROADMAP.md` tiene el mismo problema con `add-class-reception`, `add-pedagogical-analysis` y `add-review-and-publication`.

## What Changes

- Los enlaces de `docs/ARCHITECTURE.md` y `docs/ROADMAP.md` a esos cambios apuntan a su carpeta en `openspec/changes/archive/`, conservando el ancla.
- Sin cambio de comportamiento: no hay delta de specs.
- Fuera del alcance: los enlaces relativos dentro de los propios cambios archivados, que se rompieron al moverlos y son históricos.

## Capabilities

### New Capabilities

<!-- Ninguna. -->

### Modified Capabilities

<!-- Ninguna. -->

## Impact

- Documentación: `docs/ARCHITECTURE.md` y `docs/ROADMAP.md` (solo las rutas de los enlaces; el contenido del ROADMAP no cambia).
- Contratos y ADR: ninguno.
- Issue: #158 (épica E6 #8).
