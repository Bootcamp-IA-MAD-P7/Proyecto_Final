# Tasks

## 1. Reestructurar el primer requisito de class-processing (docs) · #86

**Criterios de aceptación:**

- El texto del requisito «Envío de una clase» tiene 500 caracteres o menos y ya no dispara el aviso de `requirements[0]`.
- Se conservan todos los requisitos funcionales existentes: la validación por contenido del audio, los límites de tamaño y duración, el almacenamiento privado con la clase y el trabajo, la respuesta 202 con ambos identificadores sin esperar al procesamiento y la ausencia de clase, trabajo o audio en un envío rechazado.
- No se cambia el significado ni el alcance: los pormenores siguen cubiertos por los escenarios ya presentes del requisito.
- `openspec validate --specs --strict` y `openspec validate fix-class-processing-spec-validation --strict` finalizan correctamente.

**Requisitos:** RF-01 y RNF-05, citados en el propio requisito; no se introduce ninguno nuevo.

**Depende de:** —

- [ ] 1.1 Reducir el párrafo del requisito «Envío de una clase» en `openspec/specs/class-processing/spec.md` a 500 caracteres o menos, manteniendo su significado y apoyándose en los escenarios existentes para los casos límite.
- [ ] 1.2 Comprobar que los escenarios del requisito siguen cubriendo formatos por contenido, tamaño, duración, metadatos, identificadores y ausencia de efectos tras un rechazo, sin añadir ni borrar ninguno.
- [ ] 1.3 Ejecutar `openspec validate --specs --strict`, `openspec validate fix-class-processing-spec-validation --strict` y `git diff --check`; verificar que no cambian el contrato API ni ningún archivo de código.
