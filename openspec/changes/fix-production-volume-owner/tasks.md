# Tasks

## 1. Dar los volúmenes al usuario de producción al arrancar (operación) · #153

**Criterios de aceptación:**

- Tras crear `audio-data` con `make up`, `make up-prod` recibe una clase sin 500 (RF-01).
- `backend`, `worker` y `maintenance` de producción arrancan después de `volume-owner`, y `worker` y `maintenance` siguen esperando al backend sano (#87).
- Con volúmenes ya del uid 10001, `volume-owner` no cambia nada.
- Desarrollo no cambia.

**Depende de:** —

- [x] 1.1 Ampliar `.github/scripts/test-compose-startup-order.sh` para exigir en producción que `backend`, `worker` y `maintenance` dependan de `volume-owner` con `service_completed_successfully`, y que `volume-owner` corra sin red; verificar que falla antes del cambio.
- [x] 1.2 Añadir `volume-owner` a `compose.production.yaml` y las dependencias; verificar que pasa `make ci-startup-order-regression`.
- [x] 1.3 Reproducir #153 en un proyecto de Compose aparte (sin tocar los volúmenes de trabajo): crear el volumen de audio con la configuración de desarrollo y comprobar que, con producción, `volume-owner` lo deja del uid 10001 y el backend puede escribir en él.
- [x] 1.4 Si `make models PROD=1` (#163) ya está en `dev`, ejecutar antes `volume-owner`; verificar con `make -n`.
- [x] 1.5 Actualizar `docs/ARCHITECTURE.md` §7.

## 2. Integración y archivo del cambio (integración)

**Criterios de aceptación:**

- El cambio pasa `verify`, las specs están sincronizadas y el cambio queda archivado.

**Depende de:** 1

- [x] 2.1 Ejecutar `verify` del cambio completo y corregir los hallazgos dentro del alcance.
- [x] 2.2 Ejecutar `sync` y `archive`; verificar que el commit de archive solo contiene el archivo del cambio.
