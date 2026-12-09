# Tasks

## 1. Reducir la fragmentación de la diarización (backend) · #174

**Criterios de aceptación:**

- Un tramo de otra voz de menos de 1 s dentro de una frase no la divide; un cambio de voz de al menos 1 s sí.
- Una clase de dos participantes se diariza con exactamente dos voces; con más participantes se mantiene el máximo.
- Los segmentos siguen ordenados, sin solaparse y sin perder texto.
- En los primeros 5 min de una clase real 1–1 bajan los segmentos de menos de 1 s y las frases partidas entre voces (medición local, sin versionar el audio ni el texto).

**Depende de:** —

- [x] 1.1 Añadir en `backend/tests/test_assign_speakers.py` los casos del tramo de menos de 1 s (al principio, en medio y al final de una frase) y del cambio de al menos 1 s; verificar que los nuevos fallan con el código actual.
- [x] 1.2 Implementar la absorción de tramos cortos en `backend/app/inference/speakers.py`; verificar que pasan todos los tests de `test_assign_speakers.py`.
- [x] 1.3 Añadir en `backend/tests/test_diarization.py` los casos de dos participantes (`num_speakers=2`) y de más participantes (`max_speakers`), e implementarlo en `backend/app/inference/diarization.py`; verificar que pasan.
- [x] 1.4 Ejecutar `make test` y `make lint`; verificar que no hay regresiones.
- [ ] 1.5 Medir con `make measure-stages REUSE=1` sobre los primeros 5 min de la clase real 1–1, reutilizando la transcripción, y comparar las cifras de fragmentación con la línea base; verificar que bajan.

## 2. Integración y archivo del cambio (integración)

**Criterios de aceptación:**

- El cambio completo pasa `verify`, las specs están sincronizadas y el cambio queda archivado.
- No quedan hallazgos abiertos del reviewer dentro del alcance.

**Depende de:** 1

- [ ] 2.1 Ejecutar `openspec verify` del cambio completo y corregir cualquier hallazgo dentro del alcance; verificar que el resultado queda en verde.
- [ ] 2.2 Ejecutar `openspec sync` y `openspec archive` en el PR de integración; verificar que el cambio queda archivado y el commit de archive solo contiene el archivo del cambio.
