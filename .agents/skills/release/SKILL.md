---
name: release
description: Cómo detectar que toca una versión estable, prepararla, abrir el PR de promoción de dev a main y comprobar el tag y la release que crea el CI. Úsala al cerrarse en dev una funcionalidad del ROADMAP, cuando la persona pida publicar, tras una corrección urgente y para publicar la 1.0.0.
---

# Release

Cuándo se publica y cómo se calcula la versión, en [CONTRIBUTING §9](../../../CONTRIBUTING.md#9-versiones-y-releases); el flujo, en [WORKFLOW §7](../../../WORKFLOW.md#7-fase-4--release). Trabaja sobre `dev` actualizada y con los tags (`git switch dev && git pull --tags`).

## ¿Toca release?

Toca cuando en `dev` hay alguna funcionalidad del ROADMAP cerrada que aún no está en `main`: un cambio de la lista «Funcionalidades» de una épica de `docs/ROADMAP.md`, archivado en `dev` y sin promocionar. Este comando las lista; si no escribe nada, no toca:

```bash
git fetch origin
git log --format= --name-only --diff-filter=A origin/main..origin/dev -- openspec/changes/archive/ \
  | cut -d/ -f4 | grep . | sed -E 's/^[0-9]{4}-[0-9]{2}-[0-9]{2}-//' | sort -u \
  | while read -r change; do grep -qE "^- \*\*Funcionalidades:\*\*.*\`$change\`" docs/ROADMAP.md && echo "$change"; done
```

Además, tiene que haber un tag beta posterior a la última versión estable (paso 1); si no lo hay, la funcionalidad ya no cambia la versión y sale con la siguiente release. Los cambios de las historias sueltas no cuentan: salen en la siguiente release. Las skills `story` y `feature-planning` hacen esta comprobación al empezar y, si toca, proponen la release a la persona.

## Preparar la versión

1. **Versión:** la del último tag beta sin el sufijo (`git tag --list 'v*-beta.*' --sort=-v:refname | head -n 1`). Si no hay un tag beta posterior a la última versión estable, no hay versión nueva: dilo y para.
2. **Historias incluidas:** las mergeadas en `dev` desde el último tag estable (`git log <último-estable>..origin/dev`), con su `#N`. Di también qué épicas cierra (las del `Closes #E` de sus PRs de integración) y si con ellas termina un hito del ROADMAP.
3. **Funcionalidades a medias:** `openspec list` muestra los cambios sin archivar y sus tareas hechas. Un cambio con parte de sus tareas hechas es una funcionalidad a medias que llegaría así a producción: nómbralo, con lo que ya está hecho.
4. ⏸ Presenta la versión, las historias, las épicas o el hito que completa y las funcionalidades a medias, y espera la aprobación.
5. **PR `dev` → `main`**, en español: título con la versión, la lista de historias con `Refs #N` (no `Closes`, ya están cerradas) y las épicas o el hito que completa.
6. Espera al CI y avisa. La persona mergea con **Create a merge commit**.
7. Tras el merge, comprueba que el workflow `Tags` creó el tag `vX.Y.Z` y la GitHub Release. Si falló, informa; no crees el tag a mano.

**Corrección urgente:** cuando su `fix` ya está en `dev`, la promoción se hace enseguida con estos mismos pasos. Si hay funcionalidades a medias, la persona decide en el paso 4 entre publicarlas ya o esperar a terminarlas ([CONTRIBUTING §7](../../../CONTRIBUTING.md#correcciones-urgentes)).

**`1.0.0` u otra versión que decida la persona** ([CONTRIBUTING §9](../../../CONTRIBUTING.md#versión-forzada-release-as)): antes del paso 1, el pie `Release-As: X.Y.Z` tiene que estar en `dev`. Si la versión la completa una funcionalidad en curso, va en el commit del archive de su PR de integración (skill `pull-requests`). Si no, abre un PR a `dev` desde `chore/release-<versión con guiones>` (por ejemplo, `chore/release-1-0-0`) con un commit `chore: release X.Y.Z` cuyo pie sea `Release-As: X.Y.Z`. El commit tiene que cambiar algún archivo, por ejemplo las versiones de `frontend/package.json` y su lock: GitHub descarta los commits vacíos al mergear con rebase, y el pie se perdería. En los dos casos, el CI comenta `vX.Y.Z-beta.N` como versión prevista. Tras el merge, comprueba que el workflow `Tags` creó ese tag; si no, informa y para. El pie no se puede retirar una vez mergeado.
