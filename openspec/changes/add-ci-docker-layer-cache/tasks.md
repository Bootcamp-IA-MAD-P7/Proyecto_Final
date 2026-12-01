# Tasks

## 1. Caché de capas de Docker en el CI de servicios (configuración) · #114

**Criterios de aceptación:**

- En el job `Servicios`, las imágenes de desarrollo y de producción de `make ci` leen y escriben la caché de GitHub Actions (`type=gha`), por servicio y entorno, y una ejecución sin cambios en el `Dockerfile` ni en las dependencias la reutiliza.
- `make ci` en local construye igual que hoy, sin la caché de GitHub ni credenciales nuevas.
- Un lint, un test o una construcción que fallan siguen haciendo fallar el job, y una caché no disponible no lo rompe.
- `make ci-cache-regression` comprueba la configuración de la caché y forma parte de `make ci`.
- El PR anota el tiempo del job antes, con la caché fría y con la caché caliente.

**Depende de:** —

- [x] 1.1 Añadir `compose.ci-cache.yaml` con `cache_from` y `cache_to` de `type=gha` por servicio y entorno, y la variable del `Makefile` que lo suma a `COMPOSE` y `COMPOSE_PROD` solo cuando se pasa; verificar con `docker compose config` que en local no cambia nada.
- [x] 1.2 Añadir `make ci-cache-regression` y su script en `.github/scripts/`, dentro de `make ci`; verificar que falla si un servicio construido no tiene caché o si la caché aparece sin el archivo del CI.
- [ ] 1.3 Preparar buildx y el runtime de Actions en el job `Servicios` y pasar la variable a `make ci`; verificar en el CI del PR con la caché fría y, tras otro push, con la caliente.
- [ ] 1.4 Documentar la caché en CONTRIBUTING §8 y anotar los tiempos en el PR; verificar `make ci` en local, OpenSpec estricto y `git diff --check`.
