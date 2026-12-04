# Proposal

## Why

`make models`, `make models-check` y `make measure-stages` usan la configuración de desarrollo (`$(COMPOSE)`). En un equipo que solo levanta el servicio con `make up-prod`, construyen la imagen `worker-dev` y montan `backend/` en el contenedor, aunque el volumen de modelos sea el mismo (issue #163, épica E6 #8).

## What Changes

- Los tres objetivos aceptan `PROD=1`: con él, usan la configuración de producción (`$(COMPOSE_PROD)`) y la imagen `worker` de `make up-prod`; sin él, siguen como hoy, con la de desarrollo, que es la que usa `make e2e`.
- Con `PROD=1`, `make models` monta solo `backend/.env` (de solo lectura) para leer `HF_TOKEN`, y `make measure-stages` monta solo `backend/scripts/`, que la imagen de producción no incluye.
- `make help` documenta el parámetro.
- Sin cambio de comportamiento del servicio: no hay delta de specs.

## Capabilities

### New Capabilities

<!-- Ninguna. -->

### Modified Capabilities

<!-- Ninguna: es una mejora de operación sin cambio de comportamiento del servicio. -->

## Impact

- Código: `Makefile`.
- Documentación: la guía de operación (`docs/OPERATIONS.md`, del PR #159 de #122) usará `PROD=1` en §3, §7 y §8; ese ajuste va en ese PR.
- Contratos y ADR: ninguno (sigue ADR-0003: el worker no descarga modelos mientras procesa).
- Issue: #163 (épica E6 #8).
