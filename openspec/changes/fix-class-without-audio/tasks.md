# Tasks

## 1. Clase guardada siempre con su audio (backend e integración) · #195

**Criterios de aceptación:**

- Si la conexión se pierde al confirmar y la clase quedó guardada, conserva su audio, y repetir el envío con la misma `Idempotency-Key` devuelve esa clase, que se puede procesar.
- Si la clase no quedó guardada, repetir el envío crea una sola clase con su audio, y el audio del primer intento se elimina en el mantenimiento.
- En ambos casos el primer envío recibe `503 service_unavailable` con `retryable: true`.
- Un fallo anterior a la confirmación sigue sin dejar audio.

**Depende de:** —

- [ ] 1.1 Añadir tests sobre PostgreSQL que fallen: conexión perdida al confirmar con la clase guardada y sin guardar, y la repetición de cada una con la misma clave.
- [ ] 1.2 Señalar la confirmación dudosa desde `PostgresJobStore.create_class`, declararla en `JobStore` y conservar el audio en la ruta con respuesta `503`; verificar que pasan los tests de 1.1 y los que exigen no dejar audio en los demás fallos.
- [ ] 1.3 Comprobar con un test que el mantenimiento elimina el audio de un envío sin confirmar que no se guardó y respeta el de uno guardado.
- [ ] 1.4 Actualizar la recepción de una clase en `docs/ARCHITECTURE.md`; verificar que `openapi.json` no cambia.
- [ ] 1.5 Ejecutar los tests con una base de datos propia de la prueba, sin tocar la demo en marcha, además de `make lint` y `openspec validate --all`; verificar que no hay regresiones.
- [ ] 1.6 Tras la revisión del PR, ejecutar `verify` del cambio, `sync` y `archive`; verificar que el commit de archive solo contiene el archivo del cambio.
