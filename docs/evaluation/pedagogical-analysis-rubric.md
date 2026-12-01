# Rúbrica humana para la evaluación preliminar del repaso pedagógico

Esta rúbrica acompaña al corpus exclusivamente sintético de la historia #74. Evalúa una salida
generada por un candidato, no sustituye la validación automática del contrato y no establece un
umbral de aceptación ni selecciona un modelo.

## Protocolo

1. La persona revisora lee la transcripción sintética y las expectativas del caso antes de mirar
   la salida del candidato.
2. Registra para cada dimensión una valoración cualitativa y una justificación breve, citando el
   identificador de caso, no datos externos.
3. Marca por separado las afirmaciones inventadas, las omisiones relevantes y las categorías
   correctamente vacías.
4. Dos personas revisoras pueden trabajar de forma independiente; las discrepancias quedan
   registradas para que el equipo las resuelva. La escala final, el desempate y los umbrales
   requieren una decisión posterior de producto.

## Dimensiones

| Dimensión | Pregunta de revisión |
| --- | --- |
| Fidelidad | ¿El resumen y cada elemento están respaldados por la transcripción? |
| Cobertura | ¿Recoge los contenidos pedagógicos esperables sin omisiones relevantes? |
| Clasificación | ¿Cada elemento pertenece a una de las seis categorías contractuales adecuadas? |
| Utilidad | ¿El texto es claro, correcto y útil para repasar la clase? |
| Categorías vacías | ¿Evita inventar elementos cuando no hay evidencia para una categoría? |
| Duplicación | ¿Evita repetir hallazgos equivalentes? |

Una salida con JSON válido puede fallar fidelidad, cobertura o utilidad. A la inversa, una salida
pedagógicamente razonable que no valide como `Analysis` no puede pasar a integración.

## Límites conocidos

- El corpus no decide el idioma final del repaso ni si deben señalarse errores no corregidos en
  clase: son decisiones abiertas del PRD.
- La evaluación con dobles prueba el mecanismo, pero no mide la calidad ni los recursos de un
  modelo de IA real.
- Los resultados de evaluaciones reales y la decisión de candidato se documentarán en la tarea
  1.3, sin incluir audio ni texto de clases reales.
