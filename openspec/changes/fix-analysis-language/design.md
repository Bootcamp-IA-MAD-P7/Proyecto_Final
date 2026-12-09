# Design

## Context

`PEDAGOGICAL_INSTRUCTIONS` (`backend/app/inference/pedagogical_prompt.py`) está en castellano, pero no dice en qué idioma responder. Con una transcripción en inglés, el modelo local tiende a explicar en inglés lo que cita en inglés, y el resultado mezcla los dos idiomas.

## Goals / Non-Goals

**Goals:**

- Resumen y elementos en castellano, con los términos del idioma estudiado entre comillas simples.
- Medir el efecto en una clase real sin leer su texto.

**Non-Goals:**

- Traducir el vocabulario: puede seguir en el idioma estudiado.
- Validar el idioma en el esquema JSON o posprocesar la respuesta.
- Cambiar el modelo, su configuración o el troceado de transcripciones largas.

## Decisions

### Instrucción explícita de idioma con un ejemplo positivo

- **Decisión:** añadir al final de las instrucciones, justo antes de la transcripción, un bloque «Idioma de la respuesta» con cuatro reglas: castellano en el resumen y en cada elemento, términos del idioma estudiado entre comillas simples (con el ejemplo «uso de 'based on current trends' para 'projection' y 'prediction'»), explicaciones que empiezan en castellano («Uso de…», «Diferencia entre…», «Se corrige…» y no «Use of…») y la excepción de vocabulary. El mensaje de sistema repite la regla de idioma.
- **Ejemplos sin contenido:** en la medición, un bloque solo con la regla y sin mensaje de sistema apenas cambió el idioma (7 de 8 elementos seguían en inglés), y unos ejemplos completos por categoría lo dejaron todo en castellano, pero el modelo copió su contenido como si fuera de la clase. Por eso los ejemplos solo dan el arranque de la frase, sin términos que copiar.
- **Rationale:** es el cambio mínimo que fija el idioma sin tocar el esquema ni el contrato.
- **Alternativa considerada: comprobar el idioma después y reintentar.** Se descarta: detectar el idioma de forma fiable añade dependencias y duplica el tiempo del análisis en el peor caso.

### Nueva versión del perfil

- **Decisión:** `PROMPT_PROFILE_VERSION = "pedagogical-analysis-v4"`. La huella del prompt cambia con las instrucciones, así que las evaluaciones registradas con v3 no se mezclan con las nuevas.

## Risks / Trade-offs

- **[El modelo local no siempre obedece]** → Se mide en los primeros 5 min de una clase real con un recuento local de elementos que no están en castellano, y se compara con la línea base.
- **[Arranques de contraste en inglés]** → «Use of…», «Difference between…» y «Correction…» solo ilustran el fallo visto con clases de inglés; con otro idioma estudiado la regla general sigue siendo castellano con el idioma estudiado entre comillas. El castellano como idioma del repaso es la decisión de Glezino del 2026-12-09 en el ensayo con clases reales.
- **[Prompt más largo]** → Unas pocas decenas de tokens; los tests del presupuesto de contexto siguen pasando.

## Migration Plan

- Sin migración: las clases ya analizadas no cambian.

## Open Questions

- Ninguna.
