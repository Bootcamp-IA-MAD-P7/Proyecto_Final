# ADR-0006: Select Qwen3-8B for pedagogical analysis

- **Estado:** Aceptado
- **Fecha:** 2026-11-30
- **Decisores:** Responsable delegada de la evaluación de modelos de la issue #74.
- **Relacionado:** RF-03, RF-04, RNF-01, RNF-04; #74, #75; ADR-0003.

## Contexto

ADR-0003 estableció inferencia privada por etapas y propuso Qwen3-8B con llama.cpp como candidato, sin seleccionar un modelo. La evaluación formal de #74 comparó Qwen3-4B y Qwen3-8B, ambos Q4_K_M, con tres repeticiones secuenciales sobre el mismo corpus exclusivamente sintético, perfil pedagógico v2, parámetros, binario llama.cpp b9879 y equipo local.

Ambos candidatos cubrieron las seis categorías en el caso `all-categories` y ambos excedieron el mismo caso largo sin truncarlo ni reintentarlo. Qwen3-8B mostró mayor fidelidad pedagógica en `all-categories` y mantuvo vacías las categorías justificadamente vacías. Qwen3-4B introdujo en las repeticiones 2 y 3 una regla incorrecta que atribuye a `por` tanto causa como finalidad. Qwen3-8B también mostró duplicación, contenido irrelevante, falsos aciertos y omisión de contenido pedagógico ante una instrucción no confiable.

La revisión se asistió con IA y la responsable delegada de #74 aprobó la decisión. No sustituye la revisión docente de resultados de clase ni acredita la disponibilidad de recursos en el servidor del cliente.

## Decisión

Seleccionar Qwen3-8B Q4_K_M, servido localmente con llama.cpp sin razonamiento extendido y salida validada como `Analysis`, como candidato de integración para el MVP. La decisión prioriza la fidelidad pedagógica observada frente al menor tiempo y VRAM de Qwen3-4B; es un criterio de esta decisión concreta, no una ponderación permanente de la rúbrica.

La integración en el worker corresponde a #75. Debe fragmentar entradas largas, consolidar resultados sin duplicados, tratar la transcripción como datos no confiables y conservar la revisión docente obligatoria antes de publicar para alumnado. Antes de configurar el despliegue se validarán los recursos del servidor del cliente; no habrá sustitución ni degradación silenciosa del modelo.

## Alternativas consideradas

- **Qwen3-4B Q4_K_M:** menor latencia media y 3.201 MiB de VRAM observada frente a 5.305 MiB del 8B, pero se descarta para el MVP por la menor fidelidad observada en la revisión formal, incluida la regla incorrecta sobre `por` en dos repeticiones.
- **No seleccionar candidato todavía:** se descarta porque la responsable delegada de #74 aprobó una selección basada en la evidencia formal; los riesgos restantes se controlan con revisión docente y el alcance de #75.
- **Servicio externo de inferencia:** se descarta como base del MVP por soberanía de datos, privacidad y dependencia de proveedor, conforme a ADR-0003.

## Consecuencias

- #75 puede preparar el adaptador contra una revisión y cuantización concretas, sin descargar ni llamar servicios externos durante una clase.
- La validación contractual no basta: el worker no publica contenido sin la revisión docente existente y #75 debe cubrir los fallos semánticos y de contexto observados.
- La medición local no constituye dimensionamiento del cliente. La configuración de servidor espera evidencia de CPU, RAM, GPU, VRAM, almacenamiento y sistema operativo.
- Los informes, respuestas sintéticas, hashes y observaciones de entorno permanecen fuera de Git; el repositorio conserva solo la trazabilidad y decisión documental.
