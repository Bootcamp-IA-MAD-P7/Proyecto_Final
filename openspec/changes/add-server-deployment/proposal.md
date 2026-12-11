# Proposal

## Why

Hasta ahora el servicio solo se levanta en local ([ADR-0005](../../../docs/ADR/0005-local-only-environment.md)) y sus direcciones están fijadas a `localhost`. Antes de la `1.0.0` hacen falta dos destinos distintos:

- **Demo pública en Azure:** para enseñar el proyecto al público. Lleva la web con sus mockups, la API, una base de datos con clases de ejemplo ya procesadas y la subida de un audio con procesamiento simulado.
- **Servidor de CoTeach:** para el uso real. CoTeach usará la API desde su plataforma (Odoo) y no usará la web, que existe por el carácter pedagógico del proyecto.

Épica: E9 ([#180](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/180)).

## What Changes

- **Demo pública:** una configuración de Compose con `frontend`, `backend`, `worker`, `db` y un proxy con HTTPS en una sola dirección pública. El worker usa el modo simulado (`INFERENCE_PIPELINE=fake`): una subida crea una clase visible que pasa por las etapas y acaba con un resultado sintético, sin modelos. El contenido demostrativo de la web está activo, y un comando borra los audios recibidos y devuelve la base a su estado inicial.
- **Servidor sin web:** una configuración de Compose con `backend`, `worker`, `maintenance` y `db`. La dirección en la que escucha la API es configurable, el emisor de pruebas está siempre apagado y no arranca con la contraseña de base de datos de ejemplo.
- **Dependencias fijadas:** también las indirectas de Python, para que una imagen construida en otro equipo lleve lo mismo.
- **Guía de integración de la API:** cómo firma CoTeach el token y el recorrido completo de una clase, con un cliente de ejemplo que hace de Odoo.
- **Guía de despliegue** de los dos destinos y un ADR que reemplaza al ADR-0005.

Fuera de alcance:

- Inicio de sesión real y formulario de subida con datos propios en la web: CoTeach no la usará.
- Procesar clases con los modelos en Azure, o llevar allí clases reales.
- Avisos del servicio a Odoo al terminar una clase: se consulta el estado.
- GPU, varios workers y despliegue automático desde el CI.
- Copias cifradas: dependen de la retención que decida CoTeach (PRD §14). La guía explica cómo programar `make db-backup`.

## Capabilities

### New Capabilities

- `service-deployment`: demo pública con procesamiento simulado y despliegue del servicio sin web en un servidor.

### Modified Capabilities

Ninguna.

## Impact

- **Requisitos:** RF-04 (integración por API), RNF-01 (acceso y datos apropiados) y RNF-03 (infraestructura propia).
- **Contratos:** la API no cambia; el documento del contrato detalla el token.
- **Configuración:** `compose.demo.yaml`, `compose.server.yaml`, la configuración del proxy, `Makefile`, `.env.example` y los requisitos de Python.
- **Documentación:** OPERATIONS, ARCHITECTURE §7, §9 y §11, WORKFLOW §2 si se añade un documento, y el contrato.
- **ADR:** ADR-0007, que reemplaza al ADR-0005.
- **Entornos actuales:** `make up` y `make up-prod` no cambian.
