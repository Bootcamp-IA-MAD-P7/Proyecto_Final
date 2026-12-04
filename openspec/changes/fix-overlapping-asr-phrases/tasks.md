# Tasks

## 1. Reconciliar frases ASR solapadas en assign_speakers (backend) · #131

**Criterios de aceptación:**

- Cuando la transcripción produce frases con intervalos solapados, `assign_speakers` devuelve un `Transcript` con segmentos ordenados, sin solaparse y sin perder texto.
- Los casos existentes sin solape mantienen el mismo comportamiento.
- El pipeline por etapas puede continuar hasta el análisis con audio real que antes fallaba por este motivo (RF-02).

**Depende de:** —

- [x] 1.1 Añadir test de regresión en `backend/tests/test_assign_speakers.py` con frases ASR solapadas realistas; verificar que falla con el comportamiento actual y define el resultado esperado (ordenado, sin solape, sin pérdida de texto, `end_ms > start_ms`).
- [x] 1.2 Actualizar `test_overlapping_phrases_are_rejected` o sustituirlo por el comportamiento nuevo acordado en la spec, verificando que el test refleja el invariante de salida en lugar del rechazo.
- [x] 1.3 Implementar la reconciliación de solapes en `backend/app/inference/speakers.py` con barrido lineal sobre las piezas ordenadas, fusionando texto cuando el intervalo queda totalmente cubierto; verificar que pasan los tests de `backend/tests/test_assign_speakers.py`.
- [x] 1.4 Ejecutar `make test` y `make lint` en local; verificar que no hay regresiones en el backend.

## 2. Integración y archivo del cambio (integración)

**Criterios de aceptación:**

- El cambio completo pasa `verify`, las specs están sincronizadas y el cambio queda archivado.
- No quedan hallazgos abiertos del reviewer dentro del alcance.

**Depende de:** 1

- [x] 2.1 Ejecutar `openspec verify` del cambio completo y corregir cualquier hallazgo dentro del alcance; verificar que el resultado queda en verde.
- [x] 2.2 Ejecutar `openspec sync` y `openspec archive` en el PR de integración; verificar que el cambio queda archivado y el commit de archive solo contiene el archivo del cambio.
