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

## ADDED Requirements

### Requirement: Fidelidad visual a las referencias aprobadas
La interfaz SHALL conservar la estructura y experiencia de los mockups originales y trasladar la identidad Persimmon de los mockups adaptados. Ante discrepancia SHALL prevalecer `design.md` de Lai, sin presentar capacidades no soportadas por el MVP.

#### Scenario: Una referencia muestra una capacidad futura
- **WHEN** un mockup muestra agenda, calendario, recursos, audio, métricas, imágenes o controles sin datos y ruta disponibles
- **THEN** la interfaz solo adopta el patrón de composición aplicable y no muestra contenido ni acciones simuladas.

#### Scenario: Una pantalla existente se adapta
- **WHEN** se rediseña una ruta de acceso, clases, subida, procesamiento o resultado
- **THEN** su composición, proporciones, jerarquía, alineación, espaciado, tarjetas, navegación e iconografía se ajustan a las referencias concretas de esa pantalla sin alterar su comportamiento.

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
