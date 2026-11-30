# Tasks

## 1. Proteger el arranque de maintenance tras las migraciones (fix) · #87

**Criterios de aceptación:**

- El stack arranca con una base de datos nueva sin que `maintenance` ni el worker toquen tablas inexistentes ni necesiten reinicios manuales, en desarrollo y en producción.
- `make ci` falla si `worker` o `maintenance` dejan de esperar a `backend` sano, si el healthcheck de `backend` deja de usar `/ready` o si `backend` deja de migrar antes de servir.
- `make ci` finaliza correctamente.

**Requisitos:** ninguno del PRD; es una incidencia de operación local.

**Depende de:** —

- [x] 1.1 Escribir `.github/scripts/test-compose-startup-order.sh` sobre `docker compose config` de desarrollo y producción, más las comprobaciones de `backend/Makefile` y del `Dockerfile`.
- [x] 1.2 Comprobar que la prueba falla con la configuración anterior a `5c19367` y pasa con la actual.
- [x] 1.3 Añadir el objetivo `ci-startup-order-regression` al `Makefile` y a `make ci`.
- [x] 1.4 Ejecutar `openspec validate fix-maintenance-startup-order --strict`, `make test`, `make lint` y `git diff --check`.
