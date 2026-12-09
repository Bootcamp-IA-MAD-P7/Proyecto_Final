# Spec Delta

## MODIFIED Requirements

### Requirement: Repaso pedagógico estructurado desde la transcripción
Cuando una clase tenga una transcripción procesada, el servicio SHALL generar y conservar un análisis conforme al contrato [API de CoTeach AI](../../../docs/CONTRACTS/coteach-ai-api.md), separado de la transcripción y compuesto por un resumen general y elementos pedagógicos válidos (RF-03, RF-04).

#### Scenario: Clase con contenidos pedagógicos identificados
- **WHEN** finaliza el análisis de una transcripción de clase con contenidos relevantes
- **THEN** el resultado consultable contiene `general_summary` y elementos de análisis separados de sus segmentos de transcripción.

#### Scenario: Análisis sin elementos identificables
- **WHEN** finaliza el análisis de una transcripción sin contenidos que clasificar
- **THEN** el resultado contiene un resumen que refleje la sesión y una lista de elementos vacía, sin inventar contenido.

#### Scenario: Clase en otro idioma
- **WHEN** finaliza el análisis de una clase cuya transcripción está en el idioma estudiado, por ejemplo inglés
- **THEN** el resumen general y el contenido de los elementos están redactados en castellano, con las palabras, expresiones y frases del idioma estudiado entre comillas simples; solo los elementos de `vocabulary` pueden ir en el idioma estudiado.
