# Tasks

## 1. Valores por defecto del análisis para clases reales (backend) · #154

**Criterios de aceptación:**

- Sin fijar nada en `backend/.env`, el análisis usa un contexto de 8192 tokens, hasta 4096 por respuesta y 3600 s de espera por respuesta (RF-03, RNF-04).
- La reserva de respuesta y prompt sigue validándose y los nuevos valores la cumplen.
- `backend/.env.example`, ARCHITECTURE (§6 y §7) y la evaluación del worker de análisis muestran los nuevos valores y ya no piden fijarlos a mano.

**Depende de:** —

- [x] 1.1 Actualizar en `backend/tests/test_settings.py` los tests de los valores por defecto del análisis (8192, 4096, 3600 s); verificar que fallan con los valores actuales.
- [x] 1.2 Cambiar los valores por defecto en `backend/app/settings.py`; verificar que pasan los tests de `backend/tests/test_settings.py`.
- [x] 1.3 Actualizar `backend/.env.example`, `docs/ARCHITECTURE.md` (§6 y §7) y `docs/evaluation/pedagogical-analysis-worker.md`; verificar que no queda ninguna referencia a los valores antiguos como valores por defecto.
- [x] 1.4 Ejecutar `make test` y `make lint` en local; verificar que no hay regresiones.

## 2. Integración y archivo del cambio (integración)

**Criterios de aceptación:**

- El cambio completo pasa `verify`, las specs están sincronizadas y el cambio queda archivado.
- No quedan hallazgos abiertos del reviewer dentro del alcance.

**Depende de:** 1

- [x] 2.1 Ejecutar `verify` del cambio completo y corregir los hallazgos dentro del alcance; verificar que el resultado queda en verde.
- [x] 2.2 Ejecutar `sync` y `archive`; verificar que el cambio queda archivado y la spec `pedagogical-analysis` incluye el nuevo requisito.
