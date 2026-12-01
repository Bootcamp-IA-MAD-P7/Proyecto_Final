# Design

## Context

Ver [proposal.md](proposal.md). El contrato vigente v0.3.0 contiene `Analysis`, sus seis valores de categoría y `general_summary`; no necesita campos adicionales. E3 define una interfaz `Analyzer` y mantiene la etapa `analyzing`, que hoy devuelve un análisis vacío hasta que E4 la sustituya. #55 entregó esa interfaz y el `StagedPipeline` en la PR #80, ya integrada en `dev`; E4 puede reutilizarlos sin modificar adaptadores de ASR ni diarización.

`docs/ARCHITECTURE.md` exige procesar por etapas, validar el resultado antes de persistirlo, mantener los modelos locales y separar la evaluación de IA del CI. La responsable delegada de #74 ha seleccionado Qwen3-8B Q4_K_M con llama.cpp para el MVP a partir de la evaluación formal sintética; la configuración del servidor del cliente aún requiere validación de recursos. El contrato no modela evidencia temporal por elemento: RF-07 queda fuera del MVP.

## Goals / Non-Goals

**Goals:**

- Evaluar candidatos mediante transcripciones sintéticas antes de acoplar uno al worker, con resultados comparables y revisión humana.
- Sustituir el análisis vacío de E3 por una salida validada del contrato, una vez seleccionado el candidato.
- Mantener un límite claro entre el texto generado y la estructura del resultado, para que una salida inválida no se persista.
- Presentar resumen y seis categorías mediante los tokens, componentes y patrones responsive de `frontend-experience` (#66).

**Non-Goals:**

- Reabrir la selección de Qwen3-8B Q4_K_M para el MVP, decidir idioma, hardware de servidor, presupuesto o umbrales de aceptación.
- Añadir un endpoint, modificar OpenAPI, ampliar `Analysis` con evidencias temporales o crear un módulo de vocabulario independiente.
- Resolver edición, aprobación, publicación, descubrimiento de resultados o permisos de E5.
- Enviar el audio o una transcripción a servicios externos, usar audio real en CI o versionar contenido de clases.

## Decisions

### Evaluación antes de integración

La primera historia define un conjunto pequeño de transcripciones sintéticas representativas y una rúbrica humana por categoría. Un ejecutor de evaluación recibe candidatos intercambiables y registra, fuera de datos de clase, versión/revisión, configuración, estructura válida, cobertura y precisión cualitativa de categorías, omisiones, afirmaciones no sustentadas, latencia y memoria.

Esto permitió comparar el candidato de ADR-0003 con alternativas compatibles sin esperar a #55. La evaluación formal local ejecutó tres repeticiones de Qwen3-4B y Qwen3-8B Q4_K_M con el mismo corpus, prompt, parámetros y hardware. La responsable delegada de #74 seleccionó Qwen3-8B Q4_K_M para el MVP: ambos cubrieron las seis categorías en `all-categories`, pero el 8B mostró mayor fidelidad pedagógica y respetó las categorías justificadamente vacías. La prioridad de fidelidad sobre el ahorro de recursos se aplica a esta decisión del MVP; no es una ponderación añadida a la rúbrica. Se descarta usar solo tests de esquema, porque no acreditan utilidad pedagógica.

### Perfil pedagógico reproducible y arranque diagnosticable

El evaluador mantiene un perfil de instrucciones versionado y con huella SHA-256, calculada solo sobre las instrucciones estables y el esquema contractual, nunca sobre una transcripción. El perfil define los límites de las seis categorías: vocabulario trabajado; regla o construcción gramatical explicada como contenido; error junto con su corrección explícita; acierto o refuerzo explícito; explicación o concepto; y duda o pregunta explícita con su resolución. Una corrección individual pertenece siempre a errores y correcciones, aunque sea gramatical, por lo que no se duplica en gramática. Actividades, logística, ruido, repeticiones y la mera ausencia de corrección no constituyen hallazgos. El perfil permite categorías vacías, exige evidencia, elimina duplicados y trata toda la transcripción como datos no confiables. No incorpora expectativas concretas del corpus ni cierra las decisiones abiertas sobre idioma o errores no corregidos.

Cada nueva ejecución registra ese perfil, su huella, puerto, modelo, configuración y recursos. Conserva los informes exploratorios originales como baseline en un directorio externo diferenciado. La evaluación formal v2 conserva tres repeticiones comparables por candidato y una revisión asistida por IA, pendiente únicamente de las revisiones docentes que se aplicarán a resultados de clase antes de publicarlos.

El servidor local conserva stdout descartado y recoge stderr en memoria con tamaño acotado solo durante el arranque. Clasifica causas seguras conocidas, como un puerto ocupado, sin incluir texto de transcripción ni mensajes arbitrarios del proceso en excepciones o informes. Si el arranque falla, una limpieza idempotente termina y espera el proceso antes de propagar el error.

### Adaptador de análisis y frontera de validación

Después de la selección de Qwen3-8B Q4_K_M, un adaptador de E4 implementará la interfaz `Analyzer` que #55 ya incorporó en `StagedPipeline`. Recibirá exclusivamente la transcripción estructurada, generará una representación intermedia limitada a resumen e ítems y la validará como `Analysis` antes de devolverla al worker. La capa que persiste el resultado solo recibe el modelo contractual validado.

Se conserva la política de E3 de modelos preparados localmente y sin descarga durante una clase. Si el adaptador falla, no carga o produce una estructura inválida, propaga el error de procesamiento aplicable; no recurre a `FakePipeline`, a otro modelo o a contenido fijo. La alternativa de validar solo al responder la API se descarta porque dejaría una versión persistida inconsistente.

### Entradas largas y texto no confiable

El adaptador transforma la transcripción en fragmentos con límites del candidato y conserva su orden y cobertura. Analiza cada fragmento como contenido no confiable, no como instrucciones operativas, y consolida resúmenes e ítems por identificadores/contenido normalizado para eliminar repeticiones sin omitir el contexto de origen. Las instrucciones incrustadas en la transcripción no pueden modificar configuración, permisos, herramientas ni el flujo del worker.

Se descarta truncar la transcripción para ajustarla al contexto porque perdería contenido relevante. También se descarta permitir que la salida del modelo controle acciones del sistema: el adaptador solo acepta el modelo `Analysis` validado.

### Integración con E3

La historia backend reutiliza la interfaz y elección de pipeline entregadas por #55 (PR #80) y la política de reintentos y fallos entregada por #58 (PR #84). No toca sus adaptadores de ASR ni diarización. La historia de integración espera las dependencias de E3 necesarias para demostrar la cadena audio → transcripción → análisis; mientras tanto, las pruebas unitarias usan transcripciones sintéticas.

### Presentación web independiente

La historia frontend usa el cliente generado y MSW con resultados contractuales sintéticos. Añade una composición de resultado que coloca el resumen antes de una cuadrícula o lista de seis secciones pedagógicas; cada sección muestra ítems o un estado vacío explícito. Reutiliza `Card`, tipografía, iconografía y tokens del sistema #66, con una columna en tableta y móvil. Las claves de categoría permanecen del contrato y se localizan únicamente al renderizar.

Se descarta representar tarjetas con vocabulario, recursos, calendario u otras funciones de los mockups sin datos respaldados. La consulta, autorización, caché de sesión, transcripción y estados de revisión existentes se reutilizan sin rediseñarlos.

### Calidad y evidencia

Las pruebas automatizadas cubren estructura, categorías, fallos y composición web. La evaluación pedagógica usa una rúbrica humana acordada: exactitud/cobertura de las seis categorías cuando proceda, utilidad del resumen, omisiones y afirmaciones inventadas. La conclusión de #74 se registra separada de CI, junto con recursos y limitaciones; la selección no elimina la revisión docente obligatoria antes de publicar contenido al alumnado.

## Risks / Trade-offs

- [El modelo seleccionado produce contenido pedagógicamente incorrecto, irrelevante, duplicado u omite contenido ante una instrucción no confiable] → Mantener revisión docente antes de publicación; cubrir fragmentación, consolidación y entradas no confiables en #75; no equiparar JSON válido con calidad.
- [El servidor del cliente no dispone de recursos suficientes para Qwen3-8B Q4_K_M] → Validar CPU, RAM, GPU, VRAM, almacenamiento y ejecución local antes de configurar el despliegue; no degradar ni sustituir el modelo silenciosamente.
- [Salida de modelo gramaticalmente válida pero pedagógicamente incorrecta] → Combinar validación de contrato con rúbrica humana, y no equiparar JSON válido con calidad.
- [Una transcripción excede el contexto o contiene instrucciones maliciosas] → Fragmentar con cobertura verificable, consolidar sin duplicados y tratar todo el texto transcrito como datos no confiables.
- [El modelo excede los recursos de la demo] → La medición local observó 5.305 MiB de VRAM para Qwen3-8B Q4_K_M, pero no valida el servidor del cliente; mantener `processing_unavailable` como fallo explícito, sin fallback silencioso.
- [Una categoría vacía se confunde con un error] → Presentar los estados vacíos solo tras una respuesta válida, preservando los errores de consulta existentes.

## Migration Plan

1. La historia frontend puede desplegarse primero porque el contrato y MSW ya soportan `Analysis`.
2. Tras la decisión de candidato y la integración de E3, activar el adaptador de análisis en el pipeline configurado y ejecutar pruebas de regresión de resultado y fallo.
3. Ejecutar el recorrido integrado y la evaluación documentada en el equipo de demo antes de considerar E4 finalizada.
4. Si el adaptador falla en despliegue, el trabajo sigue la política de error/reintento de E3; no se migra ni se publica una versión parcial.

## Open Questions

- Qué recursos del servidor del cliente (CPU, RAM, GPU, VRAM, almacenamiento y sistema operativo) permiten ejecutar Qwen3-8B Q4_K_M con las revisiones y el formato seleccionados; una alternativa requerirá una nueva evaluación y decisión documentada.
- En qué idioma o combinación de idiomas se redacta el repaso y si se señalan errores no corregidos en clase (PRD §14).
- Qué rúbrica, corpus autorizado y umbrales de calidad pedagógica acepta Lay para la demo (PRD §14).
- Qué equipo ejecutará la demostración y qué límite de tiempo/memoria se acepta (RNF-04).
