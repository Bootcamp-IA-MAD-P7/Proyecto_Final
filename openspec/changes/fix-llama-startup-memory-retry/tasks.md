# Tasks

## 1. Reintentar el análisis si llama-server cae por memoria al arrancar (backend) · #156

**Criterios de aceptación:**

- Si llama-server termina por una señal o por no poder reservar memoria antes de estar listo, `load()` lanza `processing_unavailable` reintentable (RNF-05).
- Un GGUF ausente o incompatible, o un puerto ocupado, siguen dando `processing_failed` no reintentable.
- No se persiste ningún resultado de análisis de ese intento.

**Depende de:** —

- [x] 1.1 Tests en `backend/tests/test_llama_runtime.py` con un `popen` simulado: una salida por señal y una con `failed to allocate` en stderr dan `LlamaServerInterrupted`; una salida con código 1 sin texto de memoria, y una de puerto ocupado, dan `RuntimeError` que no es `LlamaServerInterrupted`.
- [x] 1.2 Implementar `LlamaServerInterrupted` y su clasificación en `_startup_error()` de `backend/app/inference/llama_runtime.py`; verificar que pasan los tests de 1.1.
- [x] 1.3 Tests en `backend/tests/test_pedagogical_analyzer.py`: un servidor que lanza `LlamaServerInterrupted` en `__enter__` da `PROCESSING_UNAVAILABLE` reintentable y cierra el servidor; uno que lanza `RuntimeError` sigue dando `PROCESSING_FAILED` no reintentable.
- [x] 1.4 Tratar `LlamaServerInterrupted` en `PedagogicalAnalyzer.load()` (`backend/app/inference/pedagogical.py`); verificar que pasan los tests de 1.3.
- [x] 1.5 Documentar el caso en la política de errores de `docs/evaluation/pedagogical-analysis-worker.md`.
- [x] 1.6 Ejecutar `make test` y `make lint`; verificar que no hay regresiones.

## 2. Integración y archivo del cambio (integración)

**Criterios de aceptación:**

- El cambio completo pasa `verify`, las specs están sincronizadas y el cambio queda archivado.

**Depende de:** 1

- [ ] 2.1 Ejecutar `verify` del cambio completo y corregir los hallazgos dentro del alcance.
- [ ] 2.2 Ejecutar `sync` y `archive`; verificar que el commit de archive solo contiene el archivo del cambio.
