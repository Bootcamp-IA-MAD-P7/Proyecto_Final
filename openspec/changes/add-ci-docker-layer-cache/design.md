# Design

## Context

`make ci` ejecuta, por cada servicio, `docker compose run --rm --build <servicio> make lint test` (imagen de desarrollo, `compose.yaml` más `compose.override.yaml`) y termina con `ci-production-build`, que construye `compose.yaml` más `compose.production.yaml`. En el runner de GitHub no hay capas de ejecuciones anteriores: medido en #102, lint y tests tardan unos 2 min y la construcción de producción hasta 6 min, casi todo en `llama-builder` y en las dependencias de inferencia de `worker`.

## Goals / Non-Goals

**Goals:**

- Reutilizar en el CI las capas que no cambian entre ejecuciones, en las imágenes de desarrollo y de producción.
- Dejar `make ci` en local exactamente como está.
- Que la caché no pueda ocultar un fallo ni romper el CI si no está disponible.

**Non-Goals:**

- Cambiar el `Dockerfile`, las etapas o las dependencias (como copiar `llama-server` de una imagen oficial): queda para otra Issue si la caché no basta.
- Publicar imágenes en un registro o cambiar cómo se despliega.

## Decisions

### Caché de buildx en GitHub Actions, por servicio y entorno

El job `Servicios` prepara buildx con el driver `docker-container` (necesario para exportar caché) y expone a los pasos las variables del runtime de Actions que usa `type=gha`. Un archivo de Compose solo para el CI, `compose.ci-cache.yaml`, añade a cada servicio que se construye `cache_from` y `cache_to` de `type=gha`, con `mode=max` para guardar también las etapas intermedias (como `llama-builder`) y un `scope` por servicio y entorno (`dev` o `prod`), para que la imagen de desarrollo y la de producción de un mismo servicio no se pisen la caché.

La exportación usa `ignore-error=true`: si la caché de GitHub falla o está llena, el build sigue y solo pierde la caché. Leer una caché no cambia el resultado del build, así que un lint, un test o una construcción que fallen siguen fallando.

Se descarta la caché en un registro (`type=registry`): pide credenciales con escritura en paquetes y publica capas. También se descarta guardar `/var/lib/docker` con `actions/cache`: es frágil y mucho más grande.

### Activada desde el Makefile solo en el CI

El `Makefile` tiene una variable vacía por defecto con los archivos extra de Compose del CI. `ci.yml` la pasa al llamar a `make ci`, que la añade a `COMPOSE` y `COMPOSE_PROD` en esa ejecución. Como pasar `-f` desactiva la carga automática de `compose.override.yaml`, el CI nombra explícitamente `compose.yaml`, `compose.override.yaml` y el archivo de la caché para las imágenes de desarrollo. En local nada cambia.

### Regresión de la configuración

`make ci-cache-regression`, dentro de `make ci` como las demás regresiones del CI, resuelve la configuración con `docker compose config` y comprueba que, con el archivo del CI, cada servicio con `build` tiene `cache_from` y `cache_to` de `type=gha` con su `scope`, y que sin él ninguno tiene caché. No necesita red ni la caché de GitHub.

## Risks / Trade-offs

- [La caché de GitHub tiene un límite por repositorio y expulsa lo más antiguo] → `scope` por servicio y entorno y `mode=max` solo donde compensa; si el límite se queda corto, se revisa con los tiempos medidos.
- [La primera ejecución tras cambiar el `Dockerfile` o los `requirements` sigue siendo lenta] → es el coste esperado; la mejora está en los PRs que no los tocan, que son casi todos.
- [Una capa en caché esconde que una dependencia ya no se descarga] → las versiones están fijadas y cambiar un `requirements` invalida su capa; no se cachea nada fuera de las capas de Docker.
- [Acciones de terceros en el workflow] → `docker/setup-buildx-action` y la que expone el runtime se fijan por versión, como `actions/checkout`.
