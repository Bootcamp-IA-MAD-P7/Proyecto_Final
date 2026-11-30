# Proposal

## Why

La Issue [#87](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/87), detectada al validar la #63: al arrancar el stack con una base de datos nueva, `maintenance` podía ejecutar su primer ciclo antes de que `backend` aplicara las migraciones y fallaba porque no existía la tabla `jobs`.

El commit `5c19367` (#60, PR #88) ya hizo que `maintenance` espere a `backend: service_healthy`, como el worker, y `backend` solo responde a `GET /ready` después de aplicar las migraciones (`make dev` en desarrollo y el `CMD` de producción). Falta la cobertura de regresión que pide la Issue: hoy nada impide que esa espera desaparezca sin que el CI lo note.

## What Changes

- Una prueba de regresión, `.github/scripts/test-compose-startup-order.sh`, que resuelve la configuración de Compose de desarrollo y de producción con `docker compose config` y comprueba que:
  - `worker` y `maintenance` dependen de `backend` con `condition: service_healthy`;
  - el healthcheck de `backend` consulta `/ready`;
  - `backend` aplica las migraciones antes de servir: `dev: migrate` en `backend/Makefile` y `app.db.migrate` antes de `uvicorn` en el `CMD` de producción del `Dockerfile`.
- Un objetivo `ci-startup-order-regression` en el `Makefile`, incluido en `make ci` (y por tanto en el job `Servicios` del CI).

## Capabilities

### New Capabilities

- Ninguna.

### Modified Capabilities

- Ninguna: el orden de arranque ya es el esperado; el cambio solo lo protege con una prueba. Se archiva con `--skip-specs`.

## Impact

- `Makefile` y `.github/scripts/`. No cambia el código de los servicios, Compose, OpenAPI ni el contrato API.
- Requisitos: RNF-01 no se ve afectado; la Issue no cita requisitos del PRD.
