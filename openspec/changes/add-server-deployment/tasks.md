# Tasks

## 1. Demo pública en Azure (operación) · #181

**Criterios de aceptación:**

- En una máquina Linux con Docker, un comando levanta la web, la API, el worker simulado y la base en una dirección HTTPS, sin modelos.
- La web muestra los mockups y las clases de ejemplo; una subida termina con un resultado sintético y `make demo-reset` borra los audios y devuelve el estado inicial.
- `make up` y `make up-prod` se comportan igual que antes, y la demo no usa sus datos.

**Depende de:** —

- [x] 1.1 Escribir el ADR-0007, que reemplaza al ADR-0005, y actualizar el índice; verificar enlaces.
- [x] 1.2 Comprobar con un test que la web funciona con `VITE_API_URL` vacío, contra su propio origen.
- [x] 1.3 Añadir Caddy y `compose.demo.yaml`: un solo origen, sin más puertos publicados que los de Caddy, límite de tamaño de subida, worker en modo simulado con la imagen `prod`, contenido demostrativo activo y emisor de pruebas encendido; verificar que el worker arranca sin las dependencias de inferencia y la configuración resuelta.
- [x] 1.4 Avisar en la pantalla de subida, solo cuando el procesamiento es simulado, de que el procesamiento es simulado y no se suban grabaciones de personas; verificar con un test.
- [x] 1.5 Añadir `make up-demo`, `make down-demo` y `make demo-reset FILE=<copia>`, con un proyecto de Compose propio y el rechazo de la contraseña de ejemplo; verificar el arranque, el rechazo, la restauración y que los volúmenes de `make up-prod` no cambian.
- [x] 1.6 Probar la demo completa en local con la copia de las ocho clases: los tres usuarios, una corrección, una subida simulada y el restablecimiento.
- [x] 1.7 Documentar en OPERATIONS el despliegue en Azure: crear la máquina con el crédito de estudiante, abrir solo 80 y 443, SSH limitado, copiar la base fuera de Git, encender, apagar y borrar.
- [ ] 1.8 Desplegar en Azure con la persona y comprobar la dirección pública desde otro equipo.

## 2. Servicio sin web para un servidor (operación) · #182

**Criterios de aceptación:**

- `make up-server` levanta API, worker, maintenance y base de datos, y nada más.
- La API solo responde en la dirección configurada y el emisor de pruebas no existe.
- No arranca con la contraseña de ejemplo.
- Dos construcciones de las imágenes instalan las mismas versiones de Python.

**Depende de:** 1

- [ ] 2.1 Añadir `compose.server.yaml` y `API_BIND_ADDRESS`; verificar la configuración resuelta con y sin la variable, y con el emisor activado en `backend/.env`.
- [ ] 2.2 Añadir `make up-server` y `make down-server`, con la comprobación de la contraseña, y `make secret`, `make jobs` y `make doctor`; adaptar `make db-restore` y `make rehearse` a `API_BIND_ADDRESS`; verificar cada uno.
- [ ] 2.3 Fijar las dependencias indirectas de Python y usarlas en las imágenes; verificar con `make ci`.
- [ ] 2.4 Añadir al CI una regresión de los servicios, los puertos, el emisor y el rechazo de la contraseña de ejemplo de las dos configuraciones nuevas.

## 3. Guía de integración para CoTeach (contrato) · #183

**Criterios de aceptación:**

- Quien integre Odoo puede firmar un token y completar una clase solo con la guía.
- El cliente de ejemplo funciona contra el servicio sin importar código del backend.

**Depende de:** —

- [x] 3.1 Describir en el contrato el token: algoritmo, campos, roles y cómo se relaciona `sub` con los participantes.
- [x] 3.2 Añadir un cliente de ejemplo que envía una clase, sigue su estado, la corrige, la aprueba y recoge el resultado; verificarlo con `INFERENCE_PIPELINE=fake`.
- [x] 3.3 Documentar el recorrido, los errores que hay que reintentar y qué pasa si nadie revisa.

## 4. Comprobación en un servidor en la nube (integración) · #184

**Criterios de aceptación:**

- En un servidor Ubuntu recién creado en Azure o en otro proveedor, siguiendo solo la guía, el servicio sin la web completa una clase sintética con procesamiento simulado.
- Lo que queda por comprobar con los modelos reales al instalarlo en el servidor de CoTeach está escrito en la guía.
- El cambio completo pasa `verify`, las specs están sincronizadas y el cambio queda archivado.

**Depende de:** 1, 2, 3

- [ ] 4.1 Escribir en OPERATIONS la instalación en un servidor: requisitos, red según dónde esté Odoo, copias programadas, actualización y vuelta atrás; actualizar ARCHITECTURE §7, §9 y §11.
- [ ] 4.2 Ejecutar la guía en el servidor con `INFERENCE_PIPELINE=fake`; registrar tiempos y memoria.
- [ ] 4.3 Desde otro equipo, recorrer una clase con el cliente de ejemplo, comprobar los tokens inválidos y que solo se alcanza la API.
- [ ] 4.4 Reiniciar la máquina, hacer y restaurar una copia y actualizar de versión.
- [ ] 4.5 Ejecutar `verify` del cambio completo, `sync` y `archive`.
