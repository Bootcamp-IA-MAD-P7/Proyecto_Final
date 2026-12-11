# Tasks

## 1. Espera acotada de la API a la base de datos (backend e integración) · #194

**Criterios de aceptación:**

- Con la base de datos colgada y una conexión ya abierta, `/v1` responde `503 service_unavailable` con `retryable: true` en un tiempo acotado, y `GET /ready` responde 503.
- Ese `503` aparece en los registros con su `request_id`.
- Las consultas normales no se cortan y la API se recupera sin reiniciarse cuando la base vuelve a contestar.

**Depende de:** —

- [x] 1.1 Añadir tests que fallen, con PostgreSQL y un proxy TCP propio que deja de responder sin cerrar: `503` en `/v1` y en `/ready`, registro del error, recuperación, y una consulta más corta que el límite que termina bien.
- [x] 1.2 Añadir el límite de espera a `make_engine` y activarlo en `create_app`; verificar que pasan los tests de 1.1 y que el worker y el mantenimiento siguen sin él.
- [x] 1.3 Aclarar en `docs/CONTRACTS/coteach-ai-api.md` (errores) que el `503` también llega si la base no contesta a tiempo; verificar que `openapi.json` no cambia.
- [x] 1.4 Reproducir los pasos de la issue con `docker pause` sobre una base de datos propia de la prueba, sin tocar la demo en marcha.
- [x] 1.5 Ejecutar los tests y el lint del backend, y `openspec validate --all`; verificar que no hay regresiones.
- [ ] 1.6 Tras la revisión del PR, ejecutar `verify` del cambio, `sync` y `archive`; verificar que el commit de archive solo contiene el archivo del cambio.
