# Proposal

## Why

La Issue [#86](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/86), detectada al validar la #63: `openspec validate --specs --strict` falla porque el texto del primer requisito de `class-processing` tiene 642 caracteres y supera el límite de 500. La validación estricta global queda en rojo aunque el comportamiento del producto sea correcto.

## What Changes

- Reestructurar el texto del requisito «Envío de una clase» de `openspec/specs/class-processing/spec.md` para dejarlo por debajo de 500 caracteres, concentrando en él solo la conducta y apoyándose en los escenarios ya existentes para los casos límite.
- Conservar literalmente el significado y el alcance funcional: autorización, validación del audio por contenido, límites de tamaño y duración, almacenamiento privado junto a la clase y el trabajo, respuesta 202 con ambos identificadores sin esperar al procesamiento, y ausencia de clase, trabajo o audio tras un rechazo.
- No añadir, quitar ni relajar requisitos ni escenarios: la corrección es de redacción de la spec, no de comportamiento. Se archiva con `--skip-specs`.

## Capabilities

### New Capabilities

- Ninguna.

### Modified Capabilities

- Ninguna en sentido funcional: no cambia el comportamiento observable de `class-processing`, solo se reescribe el texto de un requisito para que pase la validación estricta. Sin delta de specs.

## Impact

- Documentación: `openspec/specs/class-processing/spec.md` (únicamente el párrafo del primer requisito).
- No cambian el código, los tests, el contrato API (`backend/openapi.json`), los ADR ni la arquitectura. Aplica los requisitos RF-01 y RNF-05 que ya cita el propio requisito.
