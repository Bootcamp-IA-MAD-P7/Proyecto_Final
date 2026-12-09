# Tasks

## 1. Redactar el análisis en castellano (backend) · #175

**Criterios de aceptación:**

- El prompt pide castellano en el resumen y en cada elemento, con los términos del idioma estudiado entre comillas simples y la excepción de vocabulary.
- El perfil del prompt es `pedagogical-analysis-v4`.
- En los primeros 5 min de una clase real de inglés bajan los elementos que no son de vocabulario y no están en castellano (recuento local, sin versionar el audio ni el texto).

**Depende de:** —

- [x] 1.1 Añadir en `backend/tests/test_pedagogical_evaluation.py` el test de las instrucciones de idioma y actualizar la versión esperada a v4; verificar que falla con el prompt actual.
- [x] 1.2 Añadir el bloque de idioma y subir la versión en `backend/app/inference/pedagogical_prompt.py`; verificar que pasan los tests.
- [x] 1.3 Ejecutar `make test` y `make lint`; verificar que no hay regresiones.
- [x] 1.4 Repetir solo el análisis con `make measure-stages REUSE=1` sobre los primeros 5 min de la clase real de inglés, reutilizando transcripción y diarización, y comparar el recuento de idioma con la línea base; verificar que baja.

## 2. Integración y archivo del cambio (integración)

**Criterios de aceptación:**

- El cambio completo pasa `verify`, las specs están sincronizadas y el cambio queda archivado.
- No quedan hallazgos abiertos del reviewer dentro del alcance.

**Depende de:** 1

- [ ] 2.1 Ejecutar `openspec verify` del cambio completo y corregir cualquier hallazgo dentro del alcance; verificar que el resultado queda en verde.
- [ ] 2.2 Ejecutar `openspec sync` y `openspec archive` en el PR de integración; verificar que el cambio queda archivado y el commit de archive solo contiene el archivo del cambio.
