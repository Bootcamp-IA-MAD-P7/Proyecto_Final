# Sistema de diseño del frontend

## Principios

La interfaz toma de las referencias Persimmon una composición editorial, cálida y serena: papel marfil, tinta casi negra, superficies blancas, una acción terracota y estados distinguibles. Profesorado y alumnado comparten esos fundamentos; solo cambiarán navegación y contenido cuando existan rutas funcionales. La navegación nunca concede permisos: los decide la API.

## Tokens

Los tokens viven en `frontend/src/styles/tokens.css`. La escala de espacio usa 4 px como unidad; los tamaños habituales son 8, 12, 16, 24, 32 y 48 px. Los controles usan radio de 10 px y las tarjetas, 16 px. Las sombras son amplias y de baja opacidad.

| Grupo | Valores |
| --- | --- |
| Texto y superficie | tinta `#1A1815`, secundaria `#4A443C`, fondo `#FAF6F0`, superficie suave `#F3ECE1`, tarjeta `#FFFFFF`, borde `#E7DFD2` |
| Acción | terracota `#B5452E`, terracota profunda `#96381F`, tinte `#F6E2D9` |
| Estados | éxito `#2E7D5B`, aviso legible, error con tinte `#E05445` y texto accesible |

No se usan gradientes como segunda identidad de acción. La acción principal es terracota y los estados siempre combinan color, texto e icono.

## Tipografía

Fraunces se autoaloja para marca y jerarquía display, sin titulares en cursiva. Schibsted Grotesk se autoaloja para interfaz y contenido. Ambas tienen `font-display: swap`, fallbacks del sistema, licencia OFL-1.1 y procedencia verificable en [`persimmon-assets.md`](persimmon-assets.md); no se carga ninguna hoja ni fuente de terceros en ejecución.

Los títulos usan peso 700–800 y espaciado ligeramente compacto; cuerpo y metadatos priorizan legibilidad. Los tamaños deben usar los tokens tipográficos y no valores arbitrarios.

## Accesibilidad y responsive

- Texto, iconos y controles interactivos tienen contraste WCAG AA; `frontend/src/styles/contrast.test.ts` verifica los pares de tokens y los extremos del gradiente.
- El foco usa un anillo terracota de 2 px, con offset de 2 px y color visible sobre las superficies claras.
- Los avisos exponen un rol accesible y las insignias incluyen texto explícito.
- Los componentes no fijan anchos: el futuro layout pasa de varias columnas a una sola cuando el espacio deja de ser legible.
- Se respeta `prefers-reduced-motion` para las transiciones de progreso.
