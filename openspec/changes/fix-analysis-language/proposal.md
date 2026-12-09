# Proposal

## Why

En clases reales de inglés, el análisis pedagógico mezcla castellano e inglés: muchas explicaciones de gramática, errores y correcciones, conceptos clave y el resumen general salen en inglés, aunque el repaso es para alumnado hispanohablante (issue #175). El prompt no fija el idioma de la respuesta.

## What Changes

- El prompt y el mensaje de sistema piden redactar en castellano el resumen general y el contenido de cada elemento, aunque la clase sea en otro idioma.
- Las palabras, expresiones y frases del idioma estudiado se citan entre comillas simples, con un ejemplo en el prompt.
- El vocabulario puede seguir en el idioma estudiado.
- El perfil del prompt pasa a `pedagogical-analysis-v4`.

## Capabilities

### New Capabilities

<!-- Ninguna: el cambio ajusta el comportamiento de una capacidad existente. -->

### Modified Capabilities

- `pedagogical-analysis`: el resumen y los elementos se redactan en castellano, con los términos del idioma estudiado entre comillas simples.

## Impact

- Código: `backend/app/inference/pedagogical_prompt.py` (instrucciones de idioma y versión del perfil).
- Tests: `backend/tests/test_pedagogical_evaluation.py`.
- Contrato: sin cambios en `docs/CONTRACTS/coteach-ai-api.md`.
- ADR: no requiere ADR nuevo.
- Requisito: RF-03; decisión DEC-09 del PRD, que cierra la pregunta abierta sobre el idioma del repaso.
- Issue: #175.
