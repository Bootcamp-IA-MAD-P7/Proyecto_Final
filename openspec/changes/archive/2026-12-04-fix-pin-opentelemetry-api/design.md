# Design

## Context

FastAPI 0.165.0 trae su telemetría nativa (`fastapi/telemetry/_asgi.py`), que en cada petición llama a `opentelemetry._logs.get_logger("fastapi", __version__, logger_provider, schema_url=…)`. `opentelemetry-api` 1.46.0 cambió esa firma, y la dependencia no está fijada en el backend.

## Decisions

- **Fijar `opentelemetry-api==1.45.2`** en lugar de actualizar FastAPI: es el cambio mínimo, deja la imagen igual que la que ya pasó el ensayo de la demo y no toca el código. Actualizar FastAPI, cuando publique una versión compatible, es una decisión aparte.
- **Junto a FastAPI**, con un comentario que dice por qué está fijada y que se puede quitar cuando FastAPI sea compatible con la 1.46 o posterior.

## Risks / Trade-offs

- Una versión fijada no recibe parches de seguridad de la 1.46 o posteriores hasta que se actualice FastAPI. Se acepta para el MVP: el servicio corre solo en local.
