# Activos Persimmon

Este inventario documenta los activos que puede reutilizar el frontend de CoTeach-AI para la experiencia Persimmon. Las referencias visuales son guía de composición e identidad; no aportan datos, imágenes ni controles funcionales reutilizables.

## Referencias por superficie

| Superficie | Estructura de CoTeach-AI | Identidad Persimmon | Límite de reutilización |
| --- | --- | --- | --- |
| Acceso | Ruta pública existente | `mockup-onboarding.html` | Mantiene las dos identidades sintéticas; no incorpora onboarding. |
| Shell y biblioteca docente | `Panel_docente_CoTeach-AI_en_espanol-1.png`, `Biblioteca_de_clases_CoTeach-AI-3.png` | `Panel CoTeach-AI para profesoras-2.png`, `Panel de CoTeach‑AI para profesores-4.png`, `Panel docente CoTeach-AI en terracota-3.png`, `mockup-teacher.html` | Solo rutas docentes y datos ya declarados. |
| Espacio de alumnado | `Panel_de_aprendizaje_CoTeach-AI_en_espanol-2.png`, `Panel_de_alumno_CoTeach-AI_en_espanol-4.png` | `mockup-student.html`, `mockup-transcript.html`, `mockup-debrief.html` | Solo resultados publicados autorizados. |
| Subida y procesamiento | CTA de biblioteca y estados existentes | `mockup-modals.html`, `mockup-lesson.html` | No añade metadatos, consentimiento, clase en vivo ni porcentajes sin API. |
| Revisión y publicación | Transcripción, análisis y editor existentes | `mockup-transcript.html`, `mockup-debrief.html`, `mockup-modals.html` | Conserva el flujo de revisión y publicación de E5. |

Los originales permanecen en [`mockups/`](mockups/). Las referencias Persimmon externas se conservan en `C:\devF5\projects\CoTeach-design-reference`; sus cuatro PNG se usan para contraste visual externo y no se versionan en este repositorio.

## Aprobación visual de fundamentos

La persona responsable revisó las capturas de escritorio de los fundamentos de la historia #140 y aprobó la base cromática, tipográfica y los componentes compartidos. Esta evidencia no aprueba la composición definitiva de acceso, biblioteca, subida, procesamiento, resultado, revisión o publicación, ni acredita su comportamiento responsive completo: esas capturas y validaciones corresponden a #141, #142, #143 y #144.

## Fuentes locales

Las fuentes se autoalojan en `frontend/src/assets/fonts/` y se cargan desde `frontend/src/styles/global.css`, por lo que la aplicación no solicita fuentes a terceros durante su ejecución.

| Familia | Uso | Activos | Procedencia y revisión | Licencia | SHA-256 |
| --- | --- | --- | --- | --- | --- |
| Fraunces | Marca y jerarquía display, sin cursiva | `Fraunces-Variable-latin.woff2`, `Fraunces-Variable-latin-ext.woff2` | [Google Fonts](https://github.com/google/fonts/tree/659809eda7ec80537c26fcc286990c183a71dab0/ofl/fraunces), distribución oficial `v38` | SIL Open Font License 1.1, [`OFL-Fraunces.txt`](../../frontend/src/assets/fonts/licenses/OFL-Fraunces.txt) | latin `7234ED860A9CC83045413C4FAEE63C960A8F2D1917ADCF728119307D56E0D783`; latin-ext `A2930B27D13A228BD9AB6A49269B5F800237892AD560CB9DD7FAB01B1620F88E` |
| Schibsted Grotesk | Interfaz y contenido | `SchibstedGrotesk-Variable-latin.woff2`, `SchibstedGrotesk-Variable-latin-ext.woff2` | [Google Fonts](https://github.com/google/fonts/tree/659809eda7ec80537c26fcc286990c183a71dab0/ofl/schibstedgrotesk), distribución oficial `v7` | SIL Open Font License 1.1, [`OFL-SchibstedGrotesk.txt`](../../frontend/src/assets/fonts/licenses/OFL-SchibstedGrotesk.txt) | latin `4C8B93F431D462C696E12B9D6A033FEB3394D36E66E781357C496B95D8A75E05`; latin-ext `EE9EEB232CC1FE7979DAD813A570F4B19F1EB4496DAF56C94EC9DE63ABDB2936` |

## Activos permitidos y restricciones

- El logotipo conserva la denominación CoTeach-AI y usa su SVG propio recoloreado con Persimmon.
- La iconografía es SVG de línea propia y solo representa acciones existentes. No se usan emojis ni caracteres como iconos.
- No se reutilizan fotografías, ilustraciones, nombres, métricas, agendas, recursos, audio ni controles de los mockups.
- `design.md` de Lai prevalece sobre otras referencias. `philosophy.md` no estaba en el ZIP corporativo; esta ausencia queda pendiente de contraste y no autoriza a inferir compromisos de producto.
