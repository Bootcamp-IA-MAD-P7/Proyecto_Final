# Proposal

## Why

`opentelemetry-api` llega al backend como dependencia de FastAPI, sin versión fijada en `backend/requirements.txt`. La 1.46.0, publicada el 4 de diciembre de 2026, ya no acepta los argumentos con los que FastAPI 0.165.0 pide su logger en cada petición, así que toda petición a la API falla con `TypeError` en cualquier imagen construida sin caché: el job «Servicios» del CI está en rojo y `make up-prod` desde cero dejaría la demo sin API (issue #169, épica E6 #8).

## What Changes

- Fijar `opentelemetry-api==1.45.2`, la última versión con la que pasan los tests, en `backend/requirements.txt`, junto a FastAPI y con un comentario que explica el motivo y cuándo quitarlo.
- Sin cambio de comportamiento: no hay delta de specs.
- Fuera del alcance: actualizar FastAPI o fijar el resto de dependencias transitivas.

## Capabilities

### New Capabilities

<!-- Ninguna. -->

### Modified Capabilities

<!-- Ninguna. -->

## Impact

- Código: `backend/requirements.txt`.
- Contratos y ADR: ninguno.
- Issue: #169 (épica E6 #8).
