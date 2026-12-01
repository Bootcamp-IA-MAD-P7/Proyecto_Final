# Design

## Context

Ver [proposal.md](proposal.md). Lo que ya existe y condiciona el enfoque:

- `make measure-stages AUDIO=<archivo>` mide cada etapa de E3 en su propio proceso dentro de la imagen del worker y solo imprime números (`backend/scripts/measure-stages.py`). Los resultados medidos están en ARCHITECTURE §7. No mide la etapa de análisis de E4.
- El worker registra `job stage` con `job_id` y `stage` al empezar cada etapa (`backend/app/worker/__init__.py`), en logs estructurados sin contenido de clases (spec `service-operation`). No registra cuánto tarda cada una.
- La API recibe clases con `POST /v1/classes` (202) y expone el estado del trabajo; el emisor de pruebas (`AUTH_DEV_ISSUER=true`) da tokens de docente y alumnado para la demo local ([ADR-0004](../../../docs/ADR/0004-access-and-retention.md)).
- `maintenance` ejecuta un ciclo al arrancar y después cada `MAINTENANCE_INTERVAL_SECONDS`: caduca los trabajos con el audio vencido, purga y publica los resultados con el plazo vencido. El worker y `maintenance` esperan a que `backend` esté sano.
- PostgreSQL vive en el servicio `db` con su propio volumen; el audio, en el volumen `audio-data`, fuera de Git y de las copias ([ADR-0004](../../../docs/ADR/0004-access-and-retention.md), ARCHITECTURE §6). No hay ninguna copia ni restauración.
- `make up-prod` levanta la configuración de producción local con un `AUTH_SECRET` propio y la web como artefacto estático en nginx; las demos se hacen en local ([ADR-0005](../../../docs/ADR/0005-local-only-environment.md)).
- El equipo de referencia es CPU (Ryzen 5 5600, 16 GB, Docker con 8 GB): unos 54 s de cálculo por minuto de audio en E3, sin contar el análisis.

## Goals / Non-Goals

**Goals:**

- Medir un lote representativo de extremo a extremo con las mismas imágenes y la misma configuración que la demo, sin que salga contenido de clase del equipo.
- Poder repetir el ensayo con otro lote u otro equipo con un solo comando.
- Que CoTeach pueda operar, copiar, restaurar y actualizar el servicio siguiendo una guía ensayada.

**Non-Goals:**

- Acelerar la diarización, usar GPU o cambiar de modelo.
- Paralelizar workers o fijar límites de carga nuevos.
- Copias de seguridad programadas, cifradas o remotas.
- Medir la calidad de la transcripción o del repaso: la rúbrica humana es de E4 (#77) y los umbrales siguen pendientes (PRD §14).

## Decisions

### Duración de cada etapa en el log del worker

Al terminar cada etapa, con éxito o con error, el worker registra `job stage finished` con `job_id`, `stage`, `outcome` y `duration_seconds` (reloj monótono). Es la única fuente de las duraciones del ensayo: el informe no depende de comparar marcas de tiempo de estados consultados por la API cada pocos segundos, que redondean al intervalo de consulta. No se añaden columnas a `jobs`: las duraciones son operación, no datos de la clase.

### Ensayo por lotes desde el equipo

`make rehearse AUDIO_DIR=<carpeta>` contra lo levantado (pensado para `make up-prod` con `AUTH_DEV_ISSUER=true`):

1. Obtiene un token de docente del emisor de pruebas y envía cada audio de la carpeta como una clase sintética (participantes y `consent_reference` de prueba), con una clave de idempotencia derivada del nombre del archivo, para que relanzar no duplique clases.
2. Consulta el estado de cada trabajo hasta que todos llegan a un estado final (`ready_for_review`, `published`, `failed` o `expired`), con un tiempo máximo configurable.
3. Mientras tanto, muestrea `docker stats` de cada servicio para su pico de memoria y CPU.
4. Lee del log del worker los `job stage finished` de esos trabajos.
5. Escribe `rehearsals/<fecha>/report.json` y un `report.md` legible: por clase, duración del audio, duración de cada etapa, estado final, intentos y código de error; por lote, totales, segundos de cálculo por minuto de audio, picos de memoria y hora de inicio y fin. Solo números, estados y códigos: nunca nombres de archivo de audio, texto, intervenciones ni nombres de personas. `rehearsals/` está en `.gitignore`.

El script es Python y se ejecuta en la imagen de desarrollo del backend con la API por la red de Compose; el muestreo de `docker stats` y la lectura de logs los hace el objetivo del `Makefile` en el equipo, porque necesitan el Docker del anfitrión. Alternativa descartada: un endpoint de métricas en la API, que expone datos operativos en la interfaz pública y se sale del alcance.

### Copia y restauración de la base de datos

- `make db-backup` ejecuta `pg_dump` en formato personalizado dentro del servicio `db` y deja la copia en `backups/<fecha>.dump`, fuera de Git. El volumen `audio-data` no se copia nunca (ADR-0004).
- `make db-restore FILE=<copia>` detiene `backend`, `worker` y `maintenance`, restaura con `pg_restore --clean`, arranca `backend` (que aplica las migraciones pendientes) y `maintenance`, espera a que este complete su ciclo de arranque y solo entonces arranca el worker. Así los trabajos cuyo audio venció mientras tanto quedan en `expired` antes de que el worker pueda reclamarlos, y los resultados con el plazo vencido se publican.
- El audio no restaurado se trata como ausente: un trabajo sin terminar cuyo audio ya no existe falla con un error seguro en lugar de procesar nada.
- Funciona igual con `make up` y con `make up-prod`; la guía usa `make up-prod`.

### Medición del análisis

`measure-stages.py` añade la etapa `analyzing` con el adaptador del worker de E4 sobre la transcripción que acaba de producir, en su propio proceso como las demás, e imprime sus segundos por minuto de audio y su pico de memoria. Si el modelo no está preparado, la etapa se informa como no disponible con su código, sin inventar números ni usar resultados de ejemplo.

### Guía de operación en un documento propio

`docs/OPERATIONS.md` es la fuente de verdad de cómo se opera el servicio en el equipo de la demo o de CoTeach: requisitos, puesta en marcha con `make up-prod`, preparación de modelos, purga, copia y restauración, actualización de modelos con evaluación previa, diagnóstico con logs y `/ready`, y límites medidos. Se registra en el mapa de documentación de WORKFLOW §2; README enlaza a ella para producción y conserva la puesta en marcha de desarrollo; ARCHITECTURE conserva el diseño y las mediciones y enlaza a la guía en lugar de repetir los pasos. Alternativa descartada: repartirla entre README y ARCHITECTURE, que mezcla a quien desarrolla con quien opera.

### Composición del lote

El lote que recorre el servicio por la API (`make rehearse`) son 8 a 10 clases: los 5 debates públicos usados en E3 y clases sintéticas de `two-voices.sh`. La composición final la confirma Glezino antes de la historia de integración.

Las clases reales autorizadas no entran en el lote: el servicio guardaría su transcripción, sus hablantes y su repaso en la base de datos. Solo se miden con `make measure-stages`, que procesa cada etapa en procesos temporales y únicamente imprime números, para estimar tiempos y memoria con la duración y las voces de una clase de verdad, como en E3. No se guarda ningún dato de su transcripción ni de sus hablantes, ni salen del equipo (RNF-01, RNF-04).

## Risks / Trade-offs

- **Duración del ensayo:** a unos 54 s por minuto de audio más el análisis, un lote de clases de una hora puede ocupar el equipo de 8 a 12 horas → lanzarlo de noche, con el tiempo máximo del ensayo por encima de esa estimación, y documentar el tiempo real.
- **Memoria de clases largas:** la transcripción de una clase de dos horas rondaría 7 GiB, cerca del límite de Docker → el informe registra el pico y la guía documenta el límite observado.
- **Representatividad:** debates y clases sintéticas no tienen la dinámica de una clase → las clases reales se miden aparte con `make measure-stages`, ARCHITECTURE §7 compara ambas mediciones y la limitación queda escrita.
- **Restauración sobre datos vivos:** `pg_restore --clean` borra lo que hay → el objetivo pide confirmación explícita y la guía lo advierte.
