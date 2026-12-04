# Tasks

## 1. Fijar opentelemetry-api en el backend (backend) · #169

**Criterios de aceptación:**

- Una imagen del backend construida sin caché instala `opentelemetry-api` 1.45.2 y la API responde: los tests del backend pasan en el job «Servicios» del CI.
- `backend/requirements.txt` explica por qué está fijada y cuándo quitarla.

**Depende de:** —

- [x] 1.1 Fijar `opentelemetry-api==1.45.2` en `backend/requirements.txt` con su comentario; verificar en local que con la 1.46.0 los tests de recepción fallan y con la 1.45.2 pasan.
- [x] 1.2 Comprobar en el CI del PR que «Servicios» pasa.

## 2. Integración y archivo del cambio (integración)

**Criterios de aceptación:**

- El cambio pasa `verify` y queda archivado sin delta de specs.

**Depende de:** 1

- [x] 2.1 Ejecutar `verify` del cambio y `archive --skip-specs`; verificar que `openspec validate --all --strict` pasa.
