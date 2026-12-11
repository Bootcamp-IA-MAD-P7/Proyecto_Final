# Spec Delta

## ADDED Requirements

### Requirement: Demo pública con procesamiento simulado
La demo pública SHALL servir la web y la API desde una única dirección HTTPS y SHALL completar las clases enviadas con un resultado sintético, sin analizar el audio ni necesitar modelos (RNF-01).

#### Scenario: Visita a la demo
- **WHEN** una persona abre la dirección pública y elige un usuario de prueba
- **THEN** ve las clases de ejemplo y sus resultados según el rol elegido.

#### Scenario: Subida simulada
- **WHEN** la docente de prueba sube un audio válido
- **THEN** la clase aparece en su lista, avanza por las etapas y termina con un resultado sintético pendiente de revisión.

### Requirement: Datos de ejemplo recuperables
La demo pública SHALL partir de una copia de base de datos sin clases reales y SHALL poder volver a ese estado con un solo comando, que borra también los audios recibidos (RNF-01, RD-02).

#### Scenario: Una visita modifica una clase
- **WHEN** alguien sube, corrige o aprueba una clase de la demo y después se ejecuta el comando de restablecer
- **THEN** la demo vuelve a mostrar solo las clases de ejemplo, en su estado inicial, y no conserva ningún audio subido.

#### Scenario: El tiempo pasa
- **WHEN** vence el plazo de revisión de una clase de ejemplo
- **THEN** la clase conserva el estado con el que se preparó la demo.

### Requirement: Servicio desplegable sin la web
El servicio SHALL poder levantarse en un servidor solo con la API, el worker, el mantenimiento y la base de datos, y SHALL procesar, revisar y publicar clases por la API sin la web (RF-04, RNF-03).

#### Scenario: Recorrido por la API
- **WHEN** un cliente externo envía una clase con un token válido, sigue su trabajo y aprueba el resultado con un token de la docente
- **THEN** el alumno participante obtiene por la API la versión publicada.

#### Scenario: Reinicio del servidor
- **WHEN** el servidor se reinicia con el servicio levantado
- **THEN** los cuatro servicios vuelven a arrancar sin intervención y conservan sus datos.

### Requirement: Exposición mínima en el servidor
En el servidor, el servicio SHALL exponer solo la API, en la dirección configurada y por defecto únicamente dentro de la propia máquina. El emisor de pruebas SHALL estar apagado (RNF-01).

#### Scenario: Sin dirección configurada
- **WHEN** se levanta el servicio sin configurar la dirección de la API
- **THEN** la API solo responde desde el propio servidor.

#### Scenario: Petición de un token de prueba
- **WHEN** alguien solicita un token al emisor de pruebas en el servidor
- **THEN** recibe 404, aunque la configuración del backend lo active para desarrollo.

### Requirement: Arranque rechazado con credenciales de ejemplo
La demo pública y el servidor SHALL rechazar el arranque si la contraseña de la base de datos falta o es la del ejemplo, sin mostrar su valor (RNF-01).

#### Scenario: Contraseña de ejemplo
- **WHEN** se intenta levantar cualquiera de los dos con la contraseña de `.env.example`
- **THEN** no arranca ningún servicio y el error nombra la variable que hay que cambiar.
