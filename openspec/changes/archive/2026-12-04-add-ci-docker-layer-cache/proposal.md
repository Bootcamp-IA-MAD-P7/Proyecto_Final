# Proposal

## Why

El job `Servicios` del CI ejecuta `make ci` sin caché de capas de Docker, así que cada PR reconstruye desde cero las imágenes de desarrollo y de producción. Desde #75, la etapa `llama-builder` compila `llama-server` y la imagen `worker` instala PyTorch, pyannote y faster-whisper: `ci-production-build` pasó de 1 min 43 s a 6 min 4 s y el job ronda los 8-10 min, aunque el PR no toque el `Dockerfile` ni las dependencias (Issue #114). Es una mejora suelta del CI, fuera de cualquier épica.

## What Changes

- En el CI, las construcciones de `make ci` (imágenes de desarrollo de cada servicio y de producción) leen y escriben una caché de capas en la caché de GitHub Actions, por servicio y por entorno.
- La caché se activa solo en el CI: `make ci` en local construye igual que hoy, sin depender de GitHub ni de credenciales.
- Una prueba de regresión de la configuración comprueba que la caché cubre cada servicio que se construye y que no aparece fuera del CI.
- Se documenta en CONTRIBUTING §8 y se miden los tiempos con la caché fría y caliente.

## Capabilities

### New Capabilities

- Ninguna.

### Modified Capabilities

- Ninguna: no cambia el comportamiento del producto ni de producción, solo cómo construye el CI.

## Impact

- `.github/workflows/ci.yml` (job `Servicios`), `Makefile` (objetivo `ci` y una regresión nueva), un archivo de Compose nuevo solo para la caché del CI y su script de prueba en `.github/scripts/`.
- CONTRIBUTING §8. Sin cambios en OpenAPI, contratos, ADR, `Dockerfile`, imágenes de producción ni `.env`.
- Issue: #114.
