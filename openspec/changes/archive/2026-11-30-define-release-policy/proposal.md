# Proposal

## Why

La Issue [#96](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/96): no había una regla de cuándo publicar. Sin promociones a `main`, todo lo hecho seguía siendo una vista previa de la primera versión: 21 tags `v0.1.0-beta.N` con tres épicas cerradas. Además, el CI no sabe generar `1.0.0`: con el primer número a 0, hasta un cambio incompatible sube solo el segundo.

## What Changes

- CONTRIBUTING §9 añade cuándo se publica una release: al mergearse en `dev` el PR de integración de cada funcionalidad del ROADMAP, a propuesta de la IA y con la aprobación de la persona. Épicas e hitos se cierran con la release de su última funcionalidad, y las historias sueltas salen con la siguiente, aunque archiven su propio cambio, salvo las correcciones urgentes (§7). Explica que la versión se calcula por release, no por commit, con un ejemplo de tags completos.
- CONTRIBUTING §5 y §9 documentan el pie `Release-As: X.Y.Z`, para publicar la `1.0.0` u otra versión que decida la persona. CONTRIBUTING §7, WORKFLOW §7 y la plantilla de PR añaden al PR de promoción las épicas o el hito que completa.
- `.github/scripts/version.sh` entiende el pie, que solo sube la versión: si un commit desde el último tag estable lo lleva con una versión mayor que la que dan los tipos de commit (o que la última estable, si los tipos no dan ninguna), esa es la versión de las betas y de la release, salvo que los tipos den después una mayor. Un pie nuevo crea una beta aunque el tipo del commit no cambie la versión; uno que no sea mayor se ignora, con varios cuenta el mayor y solo vale `X.Y.Z` sin `v` ni ceros a la izquierda. Un test nuevo (`make ci-version-regression`, dentro de `make ci`) cubre el cálculo de las betas y el pie. El comentario de versión prevista de `ci.yml` menciona el pie cuando no hay tag.
- WORKFLOW §6 y §7, AGENTS §1 y las skills `release`, `pull-requests`, `story`, `feature-planning` y `commits` aplican la regla: la IA propone la release al cerrarse la funcionalidad y, al empezar una historia o una planificación, avisa si hay una funcionalidad del ROADMAP en `dev` que aún no está en `main`.

## Capabilities

### New Capabilities

- Ninguna.

### Modified Capabilities

- Ninguna: cambia el flujo de trabajo y el cálculo de versiones del CI, no el comportamiento del producto. Se archiva con `--skip-specs`.

## Impact

- Documentación: CONTRIBUTING, WORKFLOW, AGENTS, la plantilla de PR y las skills `release`, `pull-requests`, `story`, `feature-planning` y `commits`.
- CI: `.github/scripts/version.sh`, su test en `.github/scripts/test-version.sh`, el objetivo `ci-version-regression` del `Makefile` y el texto del comentario sin tag de `ci.yml`. `tags.yml` no cambia: sigue usando `next_beta`, que sin pie da los mismos tags que antes.
- No cambia el código de los servicios, OpenAPI ni el contrato API. No aplica ningún requisito del PRD (es una regla de proceso).
