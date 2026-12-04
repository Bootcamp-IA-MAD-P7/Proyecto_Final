# Tasks

## 1. Distinguir timeout de análisis de modelo no disponible (backend) · #135

**Criterios de aceptación:**

- Cuando la generación del análisis agota el tiempo de espera, el error es de procesamiento por agotamiento de tiempo y no `processing_unavailable` (RF-03).
- Cuando el modelo/servidor no está disponible al arrancar, el error sigue siendo `processing_unavailable` retryable.
- No se persiste un resultado parcial ni se confunde el timeout con indisponibilidad del modelo.

**Depende de:** —

- [x] 1.1 Añadir test de regresión en `backend/tests/test_pedagogical_analyzer.py` con un doble que simule `TimeoutError` en la petición de análisis; verificar que el error no es `PROCESSING_UNAVAILABLE`, representa agotamiento de tiempo y no deja resultado parcial.
- [x] 1.2 Mantener/ajustar la cobertura existente para que el timeout de arranque del servidor siga clasificándose como `processing_unavailable` retryable; verificar que el test actual de startup timeout pasa con la semántica correcta.
- [x] 1.3 Implementar la clasificación en `backend/app/inference/pedagogical.py` para que `analyze()` trate `TimeoutError` y timeouts envueltos en `URLError` como fallo de procesamiento distinto de `processing_unavailable`; verificar que pasan los tests de `backend/tests/test_pedagogical_analyzer.py`.
- [x] 1.4 Ejecutar `make test` y `make lint` en local; verificar que no hay regresiones en el backend.

## 2. Integración y archivo del cambio (integración)

**Criterios de aceptación:**

- El cambio completo pasa `verify`, las specs están sincronizadas y el cambio queda archivado.
- No quedan hallazgos abiertos del reviewer dentro del alcance.

**Depende de:** 1

- [x] 2.1 Ejecutar `openspec verify` del cambio completo y corregir cualquier hallazgo dentro del alcance; verificar que el resultado queda en verde.
- [x] 2.2 Ejecutar `openspec sync` y `openspec archive` en el PR de integración; verificar que el cambio queda archivado y el commit de archive solo contiene el archivo del cambio.
