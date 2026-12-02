# frontend-experience Specification

## Purpose

Que las pantallas existentes de CoTeach-AI mantengan una experiencia visual coherente, accesible y responsive sin trasladar decisiones de autorización al cliente.

## Requirements

### Requirement: Identidad visual consistente de la interfaz
La interfaz web SHALL aplicar una identidad visual fiel a los mockups aprobados de CoTeach-AI: marca gráfica, iconografía coherente, jerarquía tipográfica contenida, texto e iconografía de alto contraste sobre superficies claras, acción principal azul/turquesa y estados semánticos distinguibles. La presentación SHALL usar elementos reutilizables para los controles y superficies equivalentes del flujo existente.

#### Scenario: Una pantalla del flujo existente se muestra
- **WHEN** una persona abre una pantalla ya implementada de la interfaz
- **THEN** los controles, tarjetas, marca, mensajes y acciones equivalentes comparten los tokens visuales y los estados definidos por la experiencia de frontend.

#### Scenario: Selector de audio en pantalla estrecha
- **WHEN** el ancho móvil no permite una línea legible para el nombre de grabación y la acción de exploración
- **THEN** el selector reorganiza sus elementos sin comprimir innecesariamente el texto y conserva su etiqueta y foco accesibles.

#### Scenario: Se comunica un estado semántico
- **WHEN** la interfaz muestra éxito, aviso, error o información de procesamiento
- **THEN** el estado se distingue por texto e iconografía además de por color.

#### Scenario: La marca recibe foco de teclado
- **WHEN** una persona alcanza el logotipo CoTeach-AI con teclado
- **THEN** la marca muestra un anillo azul redondeado limitado a su propio contenido, visible tanto en la vista pública como autenticada.

### Requirement: Presentación accesible y responsive
La interfaz web SHALL conservar una experiencia utilizable con teclado y lector de pantalla, contraste WCAG AA para texto y controles, y una disposición que se adapte a escritorio, tableta y móvil (RNF-01).

#### Scenario: Una persona navega solo con teclado
- **WHEN** recorre los controles interactivos de una pantalla
- **THEN** el foco es visible, el orden de tabulación es lógico y cada control tiene un nombre accesible.

#### Scenario: La interfaz se ve en una pantalla estrecha
- **WHEN** el ancho disponible no permite dos columnas legibles
- **THEN** los paneles se reorganizan en una columna sin ocultar acciones ni información disponibles.

#### Scenario: Vista de escritorio
- **WHEN** la interfaz se muestra con espacio de escritorio
- **THEN** la cabecera, navegación lateral y contenido mantienen una jerarquía visual integrada sin ocultar acciones disponibles ni provocar desplazamiento horizontal.

#### Scenario: Vista de tableta
- **WHEN** la interfaz se muestra con ancho de tableta
- **THEN** el shell conserva acceso a las acciones disponibles y ajusta sus columnas sin solapamientos.

#### Scenario: Vista móvil
- **WHEN** la interfaz se muestra con ancho móvil
- **THEN** los paneles y la navegación se reorganizan en una columna sin ocultar acciones ni información disponibles.

### Requirement: Navegación visual acorde con el rol sin autorización cliente
La interfaz SHALL poder mostrar navegación configurada para profesorado y alumnado solo hacia rutas que estén implementadas y disponibles para la sesión. La interfaz SHALL dejar la decisión de acceso y permisos a la API (RNF-01).

#### Scenario: Una ruta futura no está implementada
- **WHEN** el modelo visual del rol incluye una sección que aún no tiene una ruta funcional
- **THEN** la interfaz no la presenta como un enlace o acción disponible.

#### Scenario: Alumno ante la subida docente
- **WHEN** una persona autenticada con rol de alumnado inicia sesión, abre directamente `/upload` o activa la marca de cabecera
- **THEN** la interfaz no muestra el formulario de subida y la dirige a su vista disponible sin concederle permisos de cliente.

#### Scenario: Alumno ante un resultado publicado autorizado
- **WHEN** una persona autenticada con rol de alumnado abre un resultado que la API autoriza por estar publicado
- **THEN** la interfaz conserva el acceso al resultado y no muestra controles docentes de aprobación.

#### Scenario: La API rechaza una acción
- **WHEN** una persona intenta una acción que el servidor no autoriza
- **THEN** la interfaz muestra el error recibido y no interpreta la navegación visual como concesión de permiso.

#### Scenario: Resultado ya publicado
- **WHEN** la API devuelve un resultado con `publication.status` igual a `published`
- **THEN** la interfaz confirma que está publicado y no muestra ni envía una aprobación redundante.

#### Scenario: Cierre y cambio de sesión
- **WHEN** una persona cierra sesión desde una pantalla que consulta datos protegidos y otra persona inicia una sesión
- **THEN** la interfaz cancela y elimina las consultas de la sesión anterior, no emite solicitudes sin credencial y separa la caché por identidad sin usar el token como clave.

#### Scenario: Inicio de alumnado sin resultado abierto
- **WHEN** una persona de alumnado inicia sesión en su vista inicial
- **THEN** la interfaz no consulta resultados hasta que la persona abre una ruta de resultado autorizada.

### Requirement: Sin contenido simulado para capacidades no implementadas
La interfaz SHALL no presentar datos sintéticos, contadores, calendarios, recursos o acciones que hagan parecer disponible una capacidad fuera del MVP o aún no implementada.

#### Scenario: Un mockup ilustra una capacidad futura
- **WHEN** una sección de un mockup no corresponde a una ruta y datos reales o sintéticos ya soportados por el flujo del MVP
- **THEN** se limita a orientar el diseño y no se incorpora como contenido funcional o decorativo en la interfaz.

### Requirement: Presentación localizada de valores de procesamiento
La interfaz SHALL presentar en castellano las etapas y categorías recibidas del contrato API, sin transformar los valores enviados o recibidos por dicho contrato (RF-01, RF-04).

#### Scenario: Etapa de procesamiento visible
- **WHEN** la API devuelve una etapa de trabajo conocida
- **THEN** la interfaz muestra su etiqueta localizada y usa un indicador indeterminado mientras el contrato no aporte un porcentaje real.

#### Scenario: Categoría pedagógica visible
- **WHEN** el resultado contiene una categoría pedagógica del contrato
- **THEN** la interfaz muestra una etiqueta localizada sin modificar el valor original ni el contenido pedagógico.

### Requirement: Repaso pedagógico estructurado visible
La interfaz SHALL presentar, junto a la transcripción ya disponible, el resumen general y los elementos de análisis recibidos de la API, agrupados visualmente en las seis categorías del contrato y sin transformar los valores ni el contenido recibidos (RF-03, RF-04, RNF-01).

#### Scenario: Resultado con resumen y varias categorías
- **WHEN** la API devuelve un análisis con resumen y elementos de varias categorías
- **THEN** la interfaz muestra primero el resumen general y agrupa los elementos por su categoría pedagógica localizada.

#### Scenario: Categoría sin elementos
- **WHEN** la API devuelve un análisis sin elementos para una de las seis categorías
- **THEN** la interfaz comunica que esa categoría no contiene hallazgos sin inventar elementos ni ocultar las demás categorías.

### Requirement: Diseño accesible del repaso pedagógico
La presentación del repaso SHALL reutilizar el sistema de diseño de CoTeach-AI, conservar contraste WCAG AA, nombres accesibles y navegación por teclado, y reorganizar resumen y categorías para escritorio, tableta y móvil sin perder información (RF-03, RF-04, RNF-01).

#### Scenario: Pantalla estrecha
- **WHEN** la vista de resultado se muestra en una tableta o móvil
- **THEN** el resumen y las categorías se disponen en una sola columna legible, sin desplazamiento horizontal ni acciones inaccesibles.

#### Scenario: Navegación por teclado
- **WHEN** una persona recorre la vista de análisis con teclado o lector de pantalla
- **THEN** puede identificar el resumen, cada encabezado de categoría y sus contenidos en un orden lógico.

### Requirement: Estado de análisis vacío claro
La interfaz SHALL diferenciar un análisis válido sin contenidos pedagógicos de un resultado que todavía no está disponible o que la API rechaza, conservando el tratamiento existente de errores y autorización (RF-03, RF-04, RNF-01).

#### Scenario: Análisis válido sin hallazgos
- **WHEN** la API devuelve un resumen y una lista vacía de elementos de análisis
- **THEN** la interfaz muestra un estado vacío claro y no presenta datos simulados.

#### Scenario: Resultado no disponible o no autorizado
- **WHEN** la consulta de resultado falla conforme al contrato
- **THEN** la interfaz conserva el mensaje de estado o error aplicable y no lo sustituye por un estado vacío de análisis.

### Requirement: Revisión docente en la web
La interfaz SHALL permitir a la docente de la clase corregir un resultado sin publicar (el resumen, los elementos del repaso con su categoría, el texto de cada intervención y la asignación de cada voz a un participante), guardar cada corrección con la versión que ha leído y aprobarlo, mostrando su estado de revisión y su plazo. La interfaz SHALL dejar a la API la decisión de los permisos y de la versión vigente (RF-05, RF-02, RNF-01).

#### Scenario: Estado y plazo visibles
- **WHEN** la docente abre un resultado sin publicar
- **THEN** ve si está pendiente de revisión o en revisión y la fecha y la hora en que se publicará si no lo aprueba antes.

#### Scenario: Guardar una corrección
- **WHEN** la docente corrige el resumen o un elemento del repaso y guarda
- **THEN** la interfaz muestra la versión que devuelve la API, con su número y su estado de revisión.

#### Scenario: Asignar una voz
- **WHEN** la docente asigna una voz a un participante de la clase y guarda
- **THEN** la transcripción muestra el nombre del participante, o su identificador si no tiene nombre, en lugar de la etiqueta de la voz.

#### Scenario: Conflicto de versión
- **WHEN** la API responde 409 `result_version_conflict` al guardar o al aprobar
- **THEN** la interfaz avisa de que el resultado ha cambiado, no sobrescribe nada y permite cargar la versión vigente.

#### Scenario: Corrección rechazada
- **WHEN** la API rechaza una corrección con 422 `invalid_review_changes`
- **THEN** la interfaz muestra el error y conserva lo que la docente estaba editando.

#### Scenario: Aprobar
- **WHEN** la docente confirma la aprobación de un resultado
- **THEN** la interfaz muestra que está publicado y deja de ofrecer la edición y la aprobación.

#### Scenario: Publicado al vencer el plazo
- **WHEN** la API devuelve un resultado publicado con el modo `automatic`
- **THEN** la interfaz indica que se publicó al vencer el plazo y lo muestra solo para lectura.

#### Scenario: Alumno ante un resultado publicado
- **WHEN** una persona de alumnado abre un resultado publicado
- **THEN** lo ve solo para lectura, sin controles de edición ni de aprobación.

### Requirement: Lista de clases según el rol
La interfaz SHALL mostrar a la docente sus clases con el estado de cada una (en proceso, en espera de reintento, fallida, caducada, pendiente de revisión con su plazo, en revisión o publicada) y al alumnado sus clases publicadas, tal como las devuelve la API, y SHALL abrir desde la lista el progreso o el resultado de cada clase (RF-05, RNF-01).

#### Scenario: Docente con clases en distintos estados
- **WHEN** la docente abre su lista de clases
- **THEN** distingue las pendientes de revisión, con su plazo, de las que están en revisión y de las publicadas, y abre cada una en su progreso o en su resultado.

#### Scenario: Alumno con clases publicadas
- **WHEN** una persona de alumnado abre su espacio
- **THEN** ve sus clases publicadas y abre el resultado de cada una solo para lectura.

#### Scenario: Lista vacía
- **WHEN** la API devuelve una lista sin clases
- **THEN** la interfaz muestra un estado vacío claro, sin datos simulados.
