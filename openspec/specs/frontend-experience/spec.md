# frontend-experience Specification

## Purpose

Que las pantallas existentes de CoTeach-AI mantengan una experiencia visual coherente, accesible y responsive sin trasladar decisiones de autorización al cliente.

## Requirements

### Requirement: Identidad visual consistente de la interfaz
La interfaz web SHALL aplicar una identidad visual Persimmon fiel a las referencias aprobadas: marca gráfica CoTeach-AI adaptada, iconografía SVG coherente, jerarquía tipográfica Fraunces y Schibsted Grotesk, texto e iconografía de alto contraste sobre superficies claras, acción principal terracota y estados semánticos distinguibles (RF-01, RF-02, RF-03, RF-04, RF-05, RNF-01, RNF-03).

#### Scenario: Una pantalla del flujo existente se muestra
- **WHEN** una persona abre una pantalla ya implementada de la interfaz
- **THEN** los controles y superficies equivalentes usan elementos reutilizables, y las tarjetas, marca, mensajes y acciones comparten los tokens Persimmon y los estados definidos por la experiencia de frontend.

#### Scenario: Selector de audio en pantalla estrecha
- **WHEN** el ancho móvil no permite una línea legible para el nombre de grabación y la acción de exploración
- **THEN** el selector reorganiza sus elementos sin comprimir innecesariamente el texto y conserva su etiqueta y foco accesibles.

#### Scenario: Se comunica un estado semántico
- **WHEN** la interfaz muestra éxito, aviso, error o información de procesamiento
- **THEN** el estado se distingue por texto e iconografía además de por color.

#### Scenario: La marca recibe foco de teclado
- **WHEN** una persona alcanza el logotipo CoTeach-AI con teclado
- **THEN** la marca muestra un anillo Persimmon redondeado limitado a su propio contenido, visible tanto en la vista pública como autenticada.

#### Scenario: Carga local de fuentes
- **WHEN** una persona abre una ruta del frontend
- **THEN** Fraunces y Schibsted Grotesk se cargan desde activos locales con su licencia y procedencia documentadas, sin solicitar fuentes a terceros.

### Requirement: Presentación accesible y responsive
La interfaz web SHALL conservar una experiencia utilizable con teclado y lector de pantalla, contraste WCAG AA para texto y controles, movimiento reducido cuando lo solicita el sistema y una disposición que se adapte a escritorio, tableta y móvil (RNF-01).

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

#### Scenario: Resultado extenso en escritorio
- **WHEN** una persona consulta o corrige una transcripción y un repaso pedagógico extensos con ancho de escritorio
- **THEN** ambos paneles disponen de scroll vertical independiente, alcanzable con teclado, y las acciones docentes permanecen fuera de esas regiones.

#### Scenario: Resultado en tableta o móvil
- **WHEN** una persona consulta o corrige un resultado en tableta o móvil
- **THEN** la página conserva un único scroll natural sin regiones desplazables anidadas.

### Requirement: Navegación visual acorde con el rol sin autorización cliente
La interfaz SHALL mostrar las rutas funcionales disponibles para profesorado y alumnado sin decidir permisos en cliente. Cuando una referencia incluya destinos futuros, SHALL representarlos como elementos demostrativos no navegables, identificados y sin acciones, dejando siempre a la API la decisión de acceso y permisos (RNF-01).

#### Scenario: Una ruta futura no está implementada
- **WHEN** el modelo visual del rol incluye una sección que aún no tiene una ruta funcional
- **THEN** la interfaz no la presenta como un enlace o acción disponible.

#### Scenario: Un destino futuro forma parte de la composición aprobada
- **WHEN** una referencia aprobada muestra una entrada futura en la navegación lateral
- **THEN** la interfaz la representa sin destino, con una indicación accesible de que es demostrativa, y no emite solicitudes ni cambia estado al activarla.

#### Scenario: Alumno ante la subida docente
- **WHEN** una persona autenticada con rol de alumnado inicia sesión, abre directamente `/upload` o activa la marca de cabecera
- **THEN** la interfaz no muestra el formulario de subida y la dirige a su vista disponible sin concederle permisos de cliente.

#### Scenario: Alumno ante un resultado publicado autorizado
- **WHEN** una persona de alumnado abre un resultado que la API autoriza por estar publicado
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

### Requirement: Fidelidad visual a las referencias aprobadas
La interfaz SHALL conservar la estructura, jerarquía y riqueza visual de las cinco propuestas HTML aprobadas, trasladando la identidad Persimmon de los mockups adaptados. Ante discrepancia SHALL prevalecer `design.md` de Lai, sin ampliar las capacidades funcionales del MVP.

#### Scenario: Una referencia muestra una capacidad futura
- **WHEN** un mockup muestra agenda, calendario, recursos, audio, métricas, imágenes o controles sin datos y ruta disponibles
- **THEN** la interfaz conserva el bloque visual como superficie demostrativa claramente identificada, sin convertirlo en una acción ni una capacidad operativa.

#### Scenario: Una pantalla existente se adapta
- **WHEN** se rediseña una ruta de acceso, clases, subida, procesamiento o resultado
- **THEN** su composición, proporciones, jerarquía, alineación, espaciado, tarjetas, navegación e iconografía se ajustan a las referencias concretas de esa pantalla sin alterar su comportamiento.

### Requirement: Separación de contenido contractual y demostrativo
La interfaz SHALL diferenciar el contenido obtenido del contrato de las superficies demostrativas. Estas SHALL ser no operativas, no modificar permisos, no simular resultados reales y solo mostrar ejemplos sintéticos cuando el modo explícito de demostración del frontend esté activo (RF-01, RF-05, RNF-01).

#### Scenario: Una superficie muestra contenido contractual
- **WHEN** una clase, estado, fecha, progreso, resultado, transcripción, análisis, revisión o publicación está disponible mediante la API
- **THEN** la interfaz conserva ese dato y su flujo real, sin sustituirlo ni etiquetarlo como demostrativo.

#### Scenario: Una superficie representa una capacidad futura
- **WHEN** la interfaz muestra agenda, calendario, recursos, preparación, audio, participación, notas, filtros futuros o una pestaña sin soporte funcional
- **THEN** el bloque muestra una leyenda e indicador accesibles, no ofrece una operación ni emite solicitudes y no aparenta persistencia.

#### Scenario: El modo demostración no está activo
- **WHEN** una persona abre el frontend sin el modo explícito de demostración
- **THEN** las superficies futuras conservan su composición con copy neutral de disponibilidad futura y no muestran datos sintéticos.

#### Scenario: El modo demostración está activo
- **WHEN** una persona abre el frontend con el modo explícito de demostración
- **THEN** las superficies futuras pueden mostrar únicamente los ejemplos sintéticos aprobados junto con una leyenda global que los identifica como demostrativos.

### Requirement: Validación de fundamentos compartidos
La interfaz SHALL validar los fundamentos cromáticos, tipográficos y componentes compartidos con una captura de escritorio y aprobación humana, sin declarar por ello validada la composición definitiva de las pantallas.

#### Scenario: Validación de fundamentos compartidos
- **WHEN** se terminan las pruebas técnicas de los tokens, la tipografía y los componentes compartidos
- **THEN** se conserva fuera del repositorio una captura de escritorio junto con la aprobación humana de esos fundamentos, sin atribuirle aprobación de pantallas ni de responsive completo.

### Requirement: Validación visual de pantallas
Cada historia que adapte una pantalla SHALL validar el frontend real con datos sintéticos mediante capturas de escritorio, tableta y móvil comparadas con sus referencias aprobadas y sometidas a aprobación humana antes de cerrarla.

#### Scenario: Capturas de una pantalla adaptada
- **WHEN** se terminan las pruebas técnicas de una historia que adapta una pantalla
- **THEN** se conservan fuera del repositorio capturas de escritorio, tableta y móvil, junto con la referencia comparada y el resultado de la aprobación humana.

### Requirement: Validación responsive de integración
La historia de integración SHALL completar la matriz responsive transversal de la experiencia.

#### Scenario: Matriz responsive de integración
- **WHEN** se completa la historia de integración de la experiencia
- **THEN** se conserva y aprueba la matriz responsive transversal de las rutas y recorridos críticos en escritorio, tableta y móvil.

#### Scenario: Se detecta una discrepancia visual
- **WHEN** la comparación muestra una diferencia relevante de composición, proporción, alineación o densidad dentro del alcance de la historia
- **THEN** se ajusta la interfaz y se repite la validación visual antes de marcar las tareas como completadas.

### Requirement: Exploración local de clases visibles
La interfaz SHALL permitir filtrar por estado y ordenar por fecha las clases ya devueltas para la sesión, sin consultar datos, rutas o campos no declarados en el contrato (RF-05, RNF-01).

#### Scenario: Filtrado por estado
- **WHEN** una persona selecciona un estado disponible
- **THEN** la lista muestra únicamente clases visibles cuyo estado de trabajo, revisión o publicación coincide con ese estado.

#### Scenario: Ordenación por fecha
- **WHEN** una persona cambia el orden de fecha
- **THEN** la lista se reordena localmente por su fecha de envío sin ocultar clases recibidas.

#### Scenario: Filtro sin coincidencias
- **WHEN** ningún elemento visible cumple el filtro seleccionado
- **THEN** la interfaz muestra un estado vacío claro, sin datos simulados.
