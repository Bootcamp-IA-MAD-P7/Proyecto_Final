# Proposal

## Why

Si el volumen `audio-data` lo crea primero `make up`, cuyos contenedores corren como root, queda como `root:root 755`. Después, con `make up-prod`, el backend y el worker corren como `app` (uid 10001) y no pueden escribir en él: `POST /v1/classes` responde 500 (issue #153, épica E6 #8, RF-01). El volumen `models-data` tiene el mismo problema para `make models PROD=1` (#163).

## What Changes

- `compose.production.yaml` añade un servicio de un solo uso, `volume-owner`, que con la imagen `prod` del backend y como root da al uid 10001 los volúmenes `audio-data` y `models-data` (solo lo que no es ya suyo), y termina.
- `backend`, `worker` y `maintenance` de producción esperan a que termine bien (`service_completed_successfully`).
- Si `make models PROD=1` ya existe en `dev` (#163), ejecuta antes `volume-owner`, porque `run --no-deps` no arranca dependencias.
- Desarrollo no cambia: sus contenedores corren como root y pueden escribir en cualquier caso.

## Capabilities

### New Capabilities

<!-- Ninguna. -->

### Modified Capabilities

- `service-operation`: producción local usa los volúmenes compartidos aunque los haya creado antes la configuración de desarrollo.

## Impact

- Configuración: `compose.production.yaml`; `Makefile` (solo `models` con `PROD=1`, si #163 está en `dev`).
- CI: `.github/scripts/test-compose-startup-order.sh` comprueba el nuevo orden de arranque en producción.
- Documentación: `docs/ARCHITECTURE.md` §7 (volumen de audio). La guía de operación (PR #159) quitará el arreglo manual con `chown`.
- ADR: ninguno nuevo; sigue ADR-0004 (volumen privado) y ADR-0005 (solo local).
- Requisitos: RF-01, RNF-01.
- Issue: #153 (épica E6 #8).
