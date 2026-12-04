# Tasks

## 1. Preparar y comprobar los modelos con la configuración de producción (operación) · #163

**Criterios de aceptación:**

- `make models PROD=1`, `make models-check PROD=1` y `make measure-stages PROD=1` usan `$(COMPOSE_PROD)` y la imagen `worker`, sin montar `backend/` entero.
- Usan el mismo volumen `models-data` que el worker de producción.
- Sin `PROD=1`, los tres objetivos y `make e2e` se comportan como hasta ahora.
- `make help` documenta `PROD=1`.
- La guía de operación (`docs/OPERATIONS.md`, que llega con el PR #159) refleja la configuración de cada objetivo; ese PR cierra #163.

**Depende de:** —

- [x] 1.1 Añadir al `Makefile` la selección de configuración por `PROD=1` para `models`, `models-check` y `measure-stages`, con el montaje de `backend/.env` en `models` y de `backend/scripts/` en `measure-stages`; verificar con `make -n` las dos variantes de cada objetivo.
- [x] 1.2 Comprobar con Docker en un proyecto de Compose aparte (sin tocar los volúmenes de trabajo) que `make models-check PROD=1` usa la imagen `worker` y lee el volumen.
- [x] 1.3 Ejecutar los checks que afecta el cambio (`make help`, `openspec validate --all`); verificar que no hay regresiones.

## 2. Integración y archivo del cambio (integración)

**Criterios de aceptación:**

- El cambio pasa `verify` y queda archivado con `--skip-specs`.

**Depende de:** 1

- [x] 2.1 Ejecutar `verify` del cambio completo y corregir los hallazgos dentro del alcance.
- [x] 2.2 Archivar con `--skip-specs`; verificar que el commit de archive solo contiene el archivo del cambio.
