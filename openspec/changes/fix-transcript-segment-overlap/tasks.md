# Tasks

## 1. Marcas solapadas entre segmentos (inferencia) · #147

**Criterios de aceptación:**
- Una palabra que empieza antes del final de la anterior, en el mismo segmento o en el siguiente, se ajusta para empezar donde acaba la anterior, sin cambiar el texto.
- Una transcripción con ese solape entre segmentos se une con los hablantes sin error.

**Requisitos:** RF-02, RF-04.

**Depende de:** —

- [x] 1.1 Escribir el test que reproduce el solape entre segmentos y comprueba que `assign_speakers` lo acepta; verlo fallar.
- [x] 1.2 Arrastrar el final de la palabra anterior entre segmentos en `FasterWhisperTranscriber._phrases`.
- [x] 1.3 Ejecutar los tests del backend y `ruff`. El piloto con la clase real que falló se repite en #121.
