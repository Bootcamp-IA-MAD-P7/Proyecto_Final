# Tasks

## 1. Comprobar los modelos con make y remitir a la guía (operación) · #157

**Criterios de aceptación:**

- `make models-check` ejecuta `python -m app.inference.models check` en el worker y figura en `make help`.
- Los mensajes de `make e2e` y de `backend/scripts/measure-stages.py` que remiten a «README, Modelos de inferencia» remiten a `docs/OPERATIONS.md` §3.

**Depende de:** —

- [x] 1.1 Añadir `models-check` al `Makefile`, junto a `models`, con `$(COMPOSE)` como `models`, y usarlo en la comprobación previa de `e2e`; verificar que aparece en `make help`.
- [x] 1.2 Cambiar los mensajes de `e2e` y de `measure-stages.py` para que remitan a `docs/OPERATIONS.md` §3; verificar con `grep` que no queda «README, Modelos de inferencia» fuera de `openspec/changes/archive/`.
- [x] 1.3 Ejecutar los tests y el lint del backend (el frontend no cambia); verificar que no hay regresiones.

## 2. Integración y archivo del cambio (integración)

**Criterios de aceptación:**

- El cambio pasa `verify` y queda archivado con `--skip-specs`.

**Depende de:** 1

- [x] 2.1 Ejecutar `verify` del cambio completo y corregir los hallazgos dentro del alcance.
- [x] 2.2 Archivar con `--skip-specs`; verificar que el commit de archive solo contiene el archivo del cambio.
