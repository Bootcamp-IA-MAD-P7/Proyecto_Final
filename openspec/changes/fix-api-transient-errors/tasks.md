# Tasks

## 1. Errores transitorios y localizables de la API (backend e integración) · #189

**Criterios de aceptación:**

- Con la base de datos caída, `/v1` responde `503 service_unavailable` con `retryable: true`; un fallo distinto sigue siendo `500 internal_error`.
- El `request_id` de cada 5xx aparece en los registros de la API con la operación, el código y el tipo y lugar del fallo.
- Los registros no contienen tokens, nombres ni contenido de las clases, aunque estén en el mensaje de la excepción.
- El contrato, la guía de integración y el cliente de ejemplo describen ese comportamiento.

**Depende de:** —

- [x] 1.1 Añadir tests que fallen: `503` en `/v1` con la base de datos caída, también al enviar una clase (sin audio guardado), y `500` ante otro error, incluido uno de integridad.
- [x] 1.2 Clasificar en `app/db` los errores que significan que la base no está disponible y responder `503` o `500` desde el manejo común de errores; verificar que pasan los tests de 1.1.
- [x] 1.3 Añadir tests que fallen: cada 5xx deja una línea JSON con el `request_id` de la respuesta, y el mensaje de la excepción no aparece en ningún registro.
- [x] 1.4 Registrar los 5xx con los campos del diseño y configurar los registros al arrancar la API; verificar que pasan los tests de 1.3.
- [x] 1.5 Quitar la excepción del `500` en `backend/scripts/integration-client.py` y ajustar su test; verificar que solo repite conexiones perdidas y errores con `retryable: true`.
- [x] 1.6 Actualizar `docs/CONTRACTS/coteach-ai-api.md` (errores), la tabla de errores de `docs/CONTRACTS/coteach-integration.md` y los registros en `docs/OPERATIONS.md` y `docs/ARCHITECTURE.md`; verificar que `openapi.json` no cambia.
- [x] 1.7 Reproducir los pasos de la issue con una base de datos propia de la prueba, sin tocar la demo en marcha: parar la base, recibir `503`, encontrar su `request_id` en los registros y comprobar que la API se recupera al volver la base.
- [x] 1.8 Ejecutar `make test`, `make lint` y `openspec validate --all`; verificar que no hay regresiones.
- [x] 1.9 Tras la revisión del PR, ejecutar `verify` del cambio, `sync` y `archive`; verificar que el commit de archive solo contiene el archivo del cambio.
