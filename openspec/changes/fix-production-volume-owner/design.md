# Design

## Context

- Docker copia el dueño del directorio de la imagen al volumen con nombre solo cuando lo crea vacío.
- Desarrollo (`compose.override.yaml`) corre como root y monta `backend/`; producción (`compose.production.yaml`) usa las imágenes `prod` y `worker`, que corren como `app` (uid 10001) con `data/` en modo 700.
- `audio-data` lo montan `backend`, `worker` y `maintenance` en las dos configuraciones (ARCHITECTURE §7); `models-data`, solo `worker`.

## Goals / Non-Goals

**Goals:**

- `make up-prod` recibe y procesa clases aunque los volúmenes los haya creado `make up`.
- Sin pasos manuales ni imágenes externas nuevas.

**Non-Goals:**

- Cambiar el usuario de los contenedores de desarrollo.
- Separar los volúmenes de desarrollo y producción.

## Decisions

### Servicio de arranque `volume-owner` solo en producción

- **Decisión:** un servicio en `compose.production.yaml` que reutiliza la imagen `prod` del backend con `user: "0"`, monta `audio-data` y `models-data`, ejecuta `chown 10001:10001` sobre los directorios raíz y `find … ! -user 10001 -exec chown 10001:10001 {} +` sobre su contenido, sin red (`network_mode: none`) y con `restart: "no"`. `backend`, `worker` y `maintenance` dependen de él con `service_completed_successfully`.
- **Rationale:** arregla el caso del orden de creación sin tocar desarrollo; solo cambia lo que no es ya del uid 10001, así que en un arranque normal no hace nada; reutiliza una imagen que `make up-prod` ya construye.
- **Alternativa considerada: uid 10001 también en desarrollo.** Rompe el montaje de `backend/` en Linux (archivos del usuario del equipo) y obliga a rehacer las imágenes de desarrollo.
- **Alternativa considerada: volúmenes distintos.** `make up-prod` dejaría de ver el audio de `make up`, en contra de ARCHITECTURE §7.
- **Alternativa considerada: `alpine` para el `chown`.** Añade una imagen externa más que descargar; la del backend ya está.

## Risks / Trade-offs

- Tras usar `make up-prod`, los archivos quedan del uid 10001; `make up` sigue funcionando porque corre como root.
- El `find` recorre el volumen en cada arranque; con diez clases y los modelos son pocos archivos y solo lee metadatos.
- Un contenedor que corre como root, aunque solo unos segundos, sin red y con un comando fijo.
