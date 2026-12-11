# Guía de integración para CoTeach

> Cómo usa la plataforma de CoTeach (Odoo) el servicio por su API: firmar un token, enviar una clase y recoger el resultado. Los campos exactos están en [`backend/openapi.json`](../../backend/openapi.json) y las reglas, en el [contrato](coteach-ai-api.md).

## Antes de empezar

Hacen falta tres cosas del servicio instalado ([guía de operación](../OPERATIONS.md#2-puesta-en-marcha)):

| Dato | Dónde está | Valor por defecto |
|---|---|---|
| Dirección de la API | `BACKEND_PORT` del `.env` de la raíz | `http://localhost:8000`, solo desde el propio equipo |
| Secreto de firma | `AUTH_SECRET` del `.env` de la raíz | Ninguno: se genera al instalar |
| Emisor y audiencia | `AUTH_ISSUER` y `AUTH_AUDIENCE` de `backend/.env` | `coteach-ai-dev-issuer` y `coteach-ai-api` |

El secreto permite actuar como cualquier persona. Guárdalo solo en el servidor de la plataforma, nunca en el navegador ni en una aplicación móvil: es el servidor quien llama a la API.

## Probarlo en cinco minutos

[`integration-client.py`](../../backend/scripts/integration-client.py) hace el papel de Odoo con una clase completa. Solo necesita Python 3.11 o posterior, sin instalar nada, y sus funciones se pueden copiar.

Pon `INFERENCE_PIPELINE=fake` en `backend/.env`, que termina en segundos y sin modelos, y vuelve a levantar el servicio para que lo aplique. Después, con un audio sintético de al menos un minuto:

```sh
AUTH_SECRET=<el secreto del servicio> python3 backend/scripts/integration-client.py --audio clase.mp3 --poll-seconds 1
```

Con `make up`, el secreto es el de `backend/.env`; con `make up-prod` o `make up-server`, el del `.env` de la raíz. Si el servicio usa otro emisor u otra audiencia, pon también `AUTH_ISSUER` y `AUTH_AUDIENCE` delante. No exportes `AUTH_SECRET` en la shell: tendría prioridad sobre el `.env` de la raíz al levantar el servicio.

El programa corrige el resumen y publica la clase, así que no lo uses con una clase real.

## El recorrido de una clase

### 1. Firmar un token para quien hace la petición

Cada petición lleva `Authorization: Bearer <token>`. La plataforma firma el token en el momento, según quién actúa. Es un JWT con HS256, que cualquier biblioteca genera a partir del secreto y de estos campos ([detalle](coteach-ai-api.md#token)):

```json
{
  "sub": "odoo-partner-7",
  "role": "teacher",
  "iss": "coteach-ai-dev-issuer",
  "aud": "coteach-ai-api",
  "exp": 1797000000
}
```

`exp` es la hora actual en segundos Unix más 900, es decir, 15 minutos; el del ejemplo es solo una muestra. En Python, con PyJWT, es `jwt.encode(campos, secreto, algorithm="HS256")`; la función `sign_token` del cliente de ejemplo lo hace sin bibliotecas. Hay tres tipos de token:

| Quién | `role` | `sub` | Para qué |
|---|---|---|---|
| La plataforma | `service` | Uno fijo, por ejemplo `coteach-platform` | Enviar clases, seguirlas y leer lo publicado |
| La docente | `teacher` | Su identificador | Ver el borrador, corregir y aprobar |
| El alumno | `student` | Su identificador | Leer el resultado publicado de sus clases |

El identificador de cada persona lo elige la plataforma y tiene que ser **el mismo** en el `sub` del token y en el `participant_id` con el que se la apunta en la clase. Así sabe el servicio qué clases puede ver. Conviene que sea estable y opaco, como `odoo-partner-42`, y no un correo ni un número suelto: tiene que ser texto.

### 2. Enviar la clase

`POST /v1/classes` con el token de la plataforma y un cuerpo `multipart/form-data` de dos partes:

- `audio`: el archivo, ya comprimido ([formatos y límites](coteach-ai-api.md#audio-de-la-clase)).
- `metadata`: un JSON como este.

```json
{
  "external_class_id": "odoo-class-1024",
  "participant_count": 2,
  "participants": [
    { "participant_id": "odoo-partner-7", "role": "teacher", "display_name": "Ana" },
    { "participant_id": "odoo-partner-42", "role": "student", "display_name": "Luis" }
  ],
  "consent_reference": "odoo-consent-1024"
}
```

Añade la cabecera `Idempotency-Key` con un valor propio de esa clase, como `class-odoo-class-1024`. Si la conexión se corta y repites el envío con la misma clave, recibes la clase que ya existía en lugar de crear otra. La clave vale para el mismo `sub`: por eso el de la plataforma es fijo.

Antes del primer envío, comprueba el token con una petición pequeña, como `GET /v1/classes`. Si el token no vale o el audio es demasiado grande, el servicio responde y cierra sin leer el resto: con un audio largo, muchos clientes HTTP ven una conexión cortada en lugar del `401` o el `413`.

La respuesta, `202`, trae `class_id` y `job_id`. Guarda los dos.

### 3. Seguir el procesamiento

El servicio no avisa al terminar: hay que preguntar con `GET /v1/jobs/{job_id}`. Una clase tarda casi el doble de lo que dura, más la espera si hay otras delante, así que basta con consultar cada pocos minutos.

| `state` | Qué hacer |
|---|---|
| `queued`, `normalizing`, `transcribing`, `diarizing`, `analyzing` | Esperar |
| `retry_wait` | Esperar: el servicio lo repite solo |
| `ready_for_review` | Avisar a la docente: hay un borrador |
| `published` | El alumnado ya puede leerlo |
| `failed` | No se va a repetir. Avisar y, si el audio es correcto, enviar la clase con otra `Idempotency-Key` |
| `expired` | El audio venció antes de procesarse. Hay que enviarlo de nuevo con otra `Idempotency-Key` |

### 4. Revisar y aprobar

Con el token de la docente:

1. `GET /v1/classes/{class_id}/result` devuelve la transcripción, el repaso, la fecha límite (`review.review_due_at`) y la versión (`result_version`).
2. `PATCH /v1/classes/{class_id}/review` guarda las correcciones y crea otra versión. También asigna cada voz a una persona: el servicio separa las voces, pero no sabe de quién son. Cada sección enviada **reemplaza a la anterior entera**, así que hay que mandarla completa.
3. `POST /v1/classes/{class_id}/approve` publica el resultado.

Las dos últimas llevan `expected_result_version`, la versión que se leyó. Una corrección que cambia el repaso y asigna dos voces:

```json
{
  "expected_result_version": 1,
  "changes": {
    "analysis": {
      "general_summary": "La clase practica saludos.",
      "items": [
        { "item_id": "item-01", "category": "vocabulary", "content": "Saludos" }
      ]
    },
    "speaker_assignments": [
      { "speaker_id": "speaker-1", "participant_id": "odoo-partner-7" },
      { "speaker_id": "speaker-2", "participant_id": "odoo-partner-42" }
    ]
  }
}
```

Para aprobar basta con `{ "expected_result_version": 2 }`. Después de aprobar ya no se puede corregir.

### 5. Entregar el resultado

El alumno lo lee con `GET /v1/classes/{class_id}/result` y su propio token. Antes de publicarse recibe `404`, igual que si la clase no existiera. La plataforma también puede leer lo publicado con su token, y hasta entonces recibe el mismo `404`.

## Qué pasa si nadie revisa

Al vencer `review.review_due_at`, el servicio publica la última versión guardada, con las correcciones que hubiera, en cuanto pasa su siguiente ciclo de mantenimiento. El estado pasa a `published` y `publication.mode` vale `automatic` en lugar de `teacher_approved`.

El plazo es de 24 horas desde que termina el procesamiento y se cambia con `REVIEW_PERIOD_HOURS` en `backend/.env`. Solo afecta a las clases que se procesen después.

**La plataforma tiene que ofrecer la revisión.** Si no lo hace, todo lo que genera la IA llega al alumnado sin que nadie lo haya leído.

## Qué errores repetir

Todo error trae `error.code`, `error.retryable` y `request_id` ([lista completa](coteach-ai-api.md#errores)).

| Respuesta | Qué hacer |
|---|---|
| Sin conexión, o `503` con `retryable: true` | Repetir con esperas cada vez mayores. El envío de una clase, siempre con la misma `Idempotency-Key`. Si se corta siempre durante el envío, puede ser un `401` o un `413` (paso 2) |
| `401` | Firmar otro token. Si sigue igual, revisar el secreto, el emisor, la audiencia y la hora del servidor |
| `403` | No repetir: ese `role` no puede hacer esa operación |
| `404` | Al pedir el resultado como alumno o como plataforma, puede que aún no esté publicado: esperar a que el estado sea `published`. En los demás casos, no repetir: la clase no existe o ese `sub` no la ve |
| `409 result_not_ready` | Lo recibe la docente si el procesamiento no ha terminado: volver al paso 3 |
| `409 result_version_conflict` | Alguien guardó antes, o se perdió la respuesta de una corrección que sí se guardó. Leer el resultado otra vez y decidir |
| `409 result_already_published` | Ya no admite correcciones |
| `409 idempotency_conflict` | Esa clave se usó con otro audio u otros datos |
| `413`, `415`, `422` | No repetir: corregir el audio o los datos |
| `500` | Puede ser pasajero, como un reinicio de la base de datos. Repetir unas pocas veces solo las consultas y el envío con su `Idempotency-Key`. Si sigue, buscar la hora y la ruta de la petición en los registros (`make logs`) |

## Pendiente de acordar

- Quién firma los tokens en producción y cómo se comprueba la `consent_reference` ([PRD §14](../PRD.md#14-preguntas-abiertas)).
- Si hiciera falta que la plataforma firme con una clave privada en lugar de un secreto compartido, sería un cambio del servicio.
