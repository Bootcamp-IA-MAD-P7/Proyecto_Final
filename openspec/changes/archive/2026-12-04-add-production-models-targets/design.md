# Design

## Context

- La imagen de producción del worker (`worker` en `backend/Dockerfile`) solo copia `app/`, corre como el usuario `app` (uid 10001) y no tiene `backend/.env` ni `scripts/`.
- En desarrollo, `make models` lee `HF_TOKEN` de `backend/.env` porque `backend/` está montado en `/app` (`compose.override.yaml`) y `app.inference.models` carga `/app/.env`. Compose fija `HF_TOKEN: ""` en el entorno del worker para que el worker nunca descargue.
- `make e2e` trabaja con `make up-e2e`, que es la configuración de desarrollo, y llama a `make models-check`.
- `$(COMPOSE_PROD)` exige `AUTH_SECRET` al interpolar; quien usa `make up-prod` ya lo tiene.

## Goals / Non-Goals

**Goals:**

- Preparar, comprobar y medir los modelos en un equipo de producción local sin construir `worker-dev` ni montar todo `backend/`.
- No cambiar nada para quien desarrolla ni para `make e2e`.

**Non-Goals:**

- Cambiar cómo descarga o verifica los modelos `app.inference.models`.
- Copiar `scripts/` o `.env` en la imagen de producción.

## Decisions

### Parámetro `PROD=1` en lugar de usar siempre producción

- **Decisión:** los tres objetivos eligen la configuración con `PROD=1` (producción) y, sin él, la de desarrollo, como hoy.
- **Rationale:** `make e2e` y quien desarrolla trabajan con la de desarrollo; usar siempre la de producción les obligaría a construir otra imagen y a tener `AUTH_SECRET`. Además, un volumen `models-data` creado por el worker de desarrollo (root) no es escribible por el usuario `app` de producción, así que `make models` fallaría en los equipos de desarrollo que ya lo tienen.
- **Alternativa considerada: usar siempre producción.** Más simple de explicar, pero rompe los equipos de desarrollo existentes por lo anterior.
- **Alternativa considerada: detectar si hay un worker de producción.** Frágil y poco explícita.

### Montajes mínimos con `PROD=1`

- **Decisión:** `make models PROD=1` monta `backend/.env` en `/app/.env` de solo lectura y solo durante esa ejecución, para que el CLI lea `HF_TOKEN` igual que en desarrollo. `make measure-stages PROD=1` monta `backend/scripts/` en `/app/scripts` de solo lectura. `make models-check PROD=1` no monta nada.
- **Rationale:** reutiliza el mecanismo de lectura del token que ya existe, no pone el token en la línea de órdenes y no lo deja en la imagen.

## Risks / Trade-offs

- Un volumen `models-data` creado antes por el worker de desarrollo no es escribible por el usuario de producción: `make models PROD=1` fallaría por permisos. En un equipo que solo usa `make up-prod`, el volumen lo crea el worker de producción y no pasa; el caso general lo resuelve #153, que da los volúmenes al usuario de producción al arrancar.
- El volumen de modelos de producción solo lo puede leer el usuario `app` (permisos 700). Por eso, con `PROD=1`, `make measure-stages` no cambia el usuario del contenedor al del equipo, como sí hace en desarrollo en Linux para escribir en `OUT`. En Linux, `OUT` tiene que admitir escritura del uid 10001; en Windows y macOS, Docker Desktop no lo exige.
- En Linux, el contenedor de producción (uid 10001) monta archivos del equipo con sus permisos: `backend/.env` con modo 600, o una carpeta de `AUDIO` con modo 700, no se pueden leer con `PROD=1`. `make env` crea el `.env` con 644.
- Al revés, tras `make models PROD=1` en Linux el volumen de modelos queda del uid 10001 con modo 700, y `make measure-stages OUT=…` sin `PROD=1`, que cambia el usuario al del equipo, no podrá leerlo. Basta con usar `PROD=1` de forma coherente en ese equipo.
- Con `PROD=1`, `measure-stages` usa `backend/scripts/` de la copia de trabajo y `app/` de la imagen `worker` construida por el último `make up-prod`. Tras actualizar el repositorio hay que volver a levantar `make up-prod` antes de medir.
- `make e2e` llama a `models-check` con `PROD=` para seguir en desarrollo aunque `PROD=1` venga del entorno.
- `$(COMPOSE_PROD)` sin `AUTH_SECRET` falla al interpolar, con el mismo mensaje que `make up-prod`.
