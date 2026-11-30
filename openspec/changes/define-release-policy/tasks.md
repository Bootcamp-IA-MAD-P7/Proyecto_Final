# Tasks

## 1. Publicar una release al cerrar cada funcionalidad y permitir la 1.0.0 (docs) · #96

**Criterios de aceptación:**

- CONTRIBUTING §9 dice cuándo se publica: una release por cada funcionalidad del ROADMAP cerrada en `dev` (su PR de integración mergeado), que la IA propone y la persona aprueba. Épicas e hitos se cierran con la release de su última funcionalidad, y las historias sueltas salen con la siguiente, salvo las correcciones urgentes (§7).
- CONTRIBUTING §9 explica con tags completos cómo sube cada número, y que la versión se calcula por release, no por commit.
- Un commit con el pie `Release-As: X.Y.Z` fija la versión de la siguiente release si es mayor que la última estable: el CI crea `vX.Y.Z-beta.N` aunque el tipo del commit no cambie la versión, y la promoción publica `vX.Y.Z`. Lo comprueba un test que corre en `make ci`.
- WORKFLOW §6 y §7, AGENTS §1 y las skills `release`, `pull-requests`, `story`, `feature-planning` y `commits` aplican la regla: la IA propone la release al cerrarse la funcionalidad y, al empezar una historia o una planificación, avisa si hay una funcionalidad cerrada sin publicar.

**Requisitos:** ninguno del PRD; es una regla del flujo de trabajo y del CI.

**Depende de:** —

- [ ] 1.1 Escribir `.github/scripts/test-version.sh` con los casos de las betas y del pie `Release-As`, y su objetivo `ci-version-regression` en el `Makefile`, dentro de `make ci`; comprobar que falla sin el soporte del pie.
- [ ] 1.2 Añadir el pie `Release-As` a `.github/scripts/version.sh` hasta que el test pase.
- [ ] 1.3 CONTRIBUTING §5 y §9: cuándo se publica, cómo sube cada número con tags completos y el pie `Release-As`.
- [ ] 1.4 WORKFLOW §6 y §7 y AGENTS §1: la IA propone la release al cerrarse una funcionalidad del ROADMAP.
- [ ] 1.5 Skills `release`, `pull-requests`, `story`, `feature-planning` y `commits`: proponer la release al cerrar la funcionalidad, avisar al empezar si hay una sin publicar y el pie `Release-As`.
- [ ] 1.6 Ejecutar `openspec validate define-release-policy --strict`, `make ci-version-regression` y `git diff --check`.
