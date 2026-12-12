# Spec Delta

## MODIFIED Requirements

### Requirement: Identidad visual consistente de la interfaz
La interfaz web SHALL aplicar una identidad visual Persimmon fiel a las referencias aprobadas: marca gráfica CoTeach-AI adaptada, iconografía SVG coherente, jerarquía tipográfica Fraunces y Schibsted Grotesk, texto e iconografía de alto contraste sobre superficies claras, acción principal terracota y estados semánticos distinguibles. Fraunces y Schibsted Grotesk SHALL servirse localmente con licencia y procedencia trazables, sin solicitudes a proveedores de fuentes durante la ejecución. La presentación SHALL usar elementos reutilizables para los controles y superficies equivalentes del flujo existente (RF-01, RF-02, RF-03, RF-04, RF-05, RNF-01, RNF-03).

#### Scenario: Una pantalla del flujo existente se muestra
- **WHEN** una persona abre una pantalla ya implementada de la interfaz
- **THEN** los controles, tarjetas, marca, mensajes y acciones equivalentes comparten los tokens Persimmon y los estados definidos por la experiencia de frontend.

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

## ADDED Requirements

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
