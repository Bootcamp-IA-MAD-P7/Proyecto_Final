# Design

## Context

`LlamaCppServer.__enter__` arranca llama-server y espera a `/health`. Si el proceso termina antes, `_startup_error()` devuelve un `RuntimeError` genérico (o uno de puerto ocupado), y `PedagogicalAnalyzer.load()` lo trata en su `except Exception` como análisis no válido, sin reintento. Solo `OSError`, `TimeoutError` y `URLError` cuentan hoy como transitorios.

## Goals / Non-Goals

**Goals:**

- Reintentar el análisis cuando llama-server cae por memoria al arrancar.
- Mantener como permanentes los fallos que un reintento no arregla: binario o GGUF ausente, GGUF incompatible, puerto ocupado.

**Non-Goals:**

- Cambiar los reintentos, sus esperas o su número máximo (E3).
- Cambiar el contrato o añadir códigos de error.
- Reducir la memoria de llama-server.

## Decisions

### Excepción propia para la caída transitoria al arrancar

- **Decisión:** `llama_runtime` define `LlamaServerInterrupted(RuntimeError)`. `_startup_error()` la devuelve cuando el proceso terminó por una señal (`returncode < 0`, como el `SIGKILL` del OOM killer) o cuando el final de su stderr informa de que no pudo reservar memoria (`failed to allocate`, `out of memory`). El resto de salidas siguen siendo `RuntimeError` genérico. `PedagogicalAnalyzer.load()` captura `LlamaServerInterrupted` antes del `except Exception` y la convierte en `processing_unavailable` reintentable.
- **Rationale:** el código de salida y el stderr ya están en `LlamaCppServer`; una excepción con nombre deja la clasificación explícita en `load()` sin hacer pasar el fallo por `OSError`.
- **Alternativa considerada:** reintentar cualquier parada antes de estar listo. Se descarta: un GGUF incompatible fallaría tantas veces como intentos haya, retrasando el `failed` sin ganar nada.
- **Alternativa considerada:** solo la parada por señal. Cubre el OOM killer, pero no el caso en que llama.cpp no puede reservar el contexto y sale con código de error; los dos son falta de memoria del entorno.

## Risks / Trade-offs

- Un equipo que nunca tiene memoria suficiente gasta todos los intentos antes de `failed`. Está acotado por el máximo de intentos de E3, y el último intento ya queda `failed` no reintentable.
- Un GGUF corrupto con tamaños absurdos puede hacer que llama.cpp informe de `failed to allocate` y reintentarse hasta agotar los intentos en vez de fallar al primero. Es raro, está acotado igual que el caso anterior, y `make models` descarga los GGUF de revisiones fijadas.
- Una parada por señal ajena a la memoria (por ejemplo, un `SIGTERM` al parar el contenedor) también se reintenta, lo que es correcto para un fallo del entorno.
- Los textos de stderr dependen de la versión de llama.cpp fijada (b9879); si cambian, el caso por señal sigue cubierto.

## Delta de specs

`fix-analysis-timeout-error-classification` también modifica `Fallo seguro del análisis` y aún no está archivado. Como un MODIFIED reemplaza el requisito entero, los dos deltas llevan el mismo requisito completo: el de este cambio incluye el escenario de agotamiento de tiempo, ya implementado en `dev`, y el de aquel se actualiza con la frase y los escenarios de este. Así el requisito sincronizado es el mismo archive el que archive último.
