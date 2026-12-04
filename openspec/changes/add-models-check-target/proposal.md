# Proposal

## Why

Para comprobar que el worker tiene los modelos, quien opera el servicio tiene que escribir `docker compose run --rm --no-deps -T worker python -m app.inference.models check`, y los mensajes de `make e2e` y de `backend/scripts/measure-stages.py` remiten a «README, Modelos de inferencia», que la guía de operación (#122) sustituye por `docs/OPERATIONS.md` §3 (issue #157, épica E6 #8).

## What Changes

- Nuevo objetivo `make models-check`, con su descripción en `make help`, que ejecuta `python -m app.inference.models check` en el worker con la misma configuración que `make models`.
- `make e2e` usa ese objetivo para su comprobación previa.
- Los mensajes de `make e2e` y de `measure-stages.py` remiten a la guía de operación (`docs/OPERATIONS.md` §3).
- Sin cambio de comportamiento del servicio: no hay delta de specs.
- Fuera del alcance: `make models`, `make models-check` y `make measure-stages` usan la configuración de desarrollo (`$(COMPOSE)`), así que en un equipo que solo usa `make up-prod` construyen la imagen de desarrollo del worker. El volumen de modelos es el mismo, así que la comprobación es correcta; se propone una Issue aparte.

## Capabilities

### New Capabilities

<!-- Ninguna. -->

### Modified Capabilities

<!-- Ninguna: es una mejora de operación sin cambio de comportamiento. -->

## Impact

- Código: `Makefile` y `backend/scripts/measure-stages.py`.
- Documentación: `docs/OPERATIONS.md` (§3 y §7) pasará a usar `make models-check`, pero ese ajuste va en el PR de la guía (#122), no en este cambio.
- Contratos y ADR: ninguno.
- Issue: #157 (épica E6 #8).
