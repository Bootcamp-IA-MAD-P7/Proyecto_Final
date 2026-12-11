# Design

## Context

`compose.production.yaml` publica la API y la web solo en `127.0.0.1`, construye la web con `VITE_API_URL=http://localhost:…` y limita CORS a ese origen. Además, `make up-prod` levanta siempre los cinco servicios. Los dos destinos reutilizan esa configuración y añaden un archivo cada uno, sin cambiar `make up` ni `make up-prod`.

| | Demo en Azure | Servidor de CoTeach |
|---|---|---|
| Para qué | Que el público vea el proyecto | Uso real por la API |
| Servicios | `frontend`, `backend`, `worker` simulado, `db`, proxy | `backend`, `worker`, `maintenance`, `db` |
| Modelos | No | Sí |
| Datos | Copia con debates públicos y clases sintéticas | Clases reales |
| Usuarios | Emisor de pruebas encendido | Tokens firmados por CoTeach |
| Memoria | 4 GB: sin modelos, pero con la construcción de las imágenes | 8 GB para Docker, además de lo que use Odoo |

## Decisions

### Un servidor en la nube para la demo

La demo va en un servidor Linux con Docker Compose, en Azure o en cualquier proveedor que alquile uno con Ubuntu y 4 GB de memoria. Es el mismo procedimiento que en el servidor de CoTeach, así que ahí se comprueba también la instalación sin la web. Los modelos no caben en esa memoria: se prueban al instalar el servicio en el servidor de CoTeach. Alternativas descartadas: los servicios de contenedores y de base de datos gestionados de Azure, que piden otra configuración que CoTeach no reutilizaría.

Se paga con el crédito de [Azure for Students](https://azure.microsoft.com/free/students): 100 $ durante 12 meses, sin tarjeta. Las máquinas gratuitas de esa oferta (B1s, B2ats v2 y B2pts v2) tienen 1 GB de memoria, poco para construir y ejecutar cinco contenedores, así que se usa una de 4 GB con cargo al crédito. Apagarla desde Azure (*deallocate*) detiene el cobro del cálculo; el disco y la dirección IP siguen contando.

### Un solo origen con Caddy

Caddy, ya previsto en ARCHITECTURE §2, recibe el tráfico HTTPS, obtiene el certificado y envía `/v1` y `/dev` a la API y el resto a la web. La web se construye con `VITE_API_URL` vacío, para que llame a su propio origen: no hace falta CORS ni reconstruirla al cambiar de dominio.

El dominio es el nombre DNS que Azure da a la dirección pública de la máquina, sin comprar ninguno. En local, Caddy firma un certificado propio para `localhost` y la demo se prueba igual. La API y la base de datos no publican ningún puerto.

### La demo no toca los datos locales

`make up-demo` usa su propio nombre de proyecto de Compose, con sus volúmenes. Así, probarla en un equipo que ya tiene `make up-prod` no cambia su base de datos, y `make demo-reset` solo puede borrar los de la demo.

### Subida simulada, sin modelos ni maintenance

El worker arranca con `INFERENCE_PIPELINE=fake`, que ya existe: espera unos segundos en cada etapa y devuelve el resultado sintético de los ejemplos del contrato, sea cual sea el audio. Usa la imagen ligera del backend (`prod`) en lugar de la del worker, que compila llama.cpp e instala PyTorch; ningún módulo las importa al cargarse, y la historia lo comprueba al arrancar. Los límites de duración no cambian: el audio tiene que durar al menos un minuto. La alternativa, simular toda la API en el navegador con `VITE_API_MOCKS`, no usaría la base de datos preparada.

Sin `maintenance`, las clases pendientes no se publican al vencer su plazo y cada una conserva el estado que se quiere enseñar. A cambio, nadie purga los audios que suban las visitas: los borra `make demo-reset`, que se ejecuta después de cada presentación. Caddy y `UPLOAD_MAX_BYTES` limitan el tamaño, y la web avisa de que no se suban grabaciones de personas.

### Cualquiera puede entrar en la demo

El emisor de pruebas queda público: quien tenga la dirección puede entrar como docente y cambiar clases de ejemplo. Se acepta porque no hay datos reales y `make demo-reset` restaura la copia. La máquina se enciende solo para las presentaciones, lo que limita además el coste. La contraseña de la base y el `AUTH_SECRET` son propios de la demo.

### Servidor: solo la API, cerrada por defecto

`make up-server` nombra los cuatro servicios. `API_BIND_ADDRESS` (por defecto `127.0.0.1`) fija dónde escucha la API. Según dónde esté Odoo:

- **En la misma máquina, fuera de Docker:** no hay que cambiar nada.
- **En la misma máquina, en Docker:** una red de Docker compartida.
- **En otra máquina:** una red privada, o HTTPS con el Caddy de la demo.

El emisor de pruebas se fija apagado en `compose.server.yaml`, por encima de cualquier `.env`. `make db-restore` y `make rehearse` consultan la API dentro de su contenedor, para funcionar con cualquier dirección. Sin emisor de pruebas, `make rehearse` firma su token con el secreto del servicio.

### Contraseña de la base de datos

PostgreSQL solo aplica la contraseña al crear el volumen. Por eso se exige en los dos destinos nuevos, que parten de cero, y no en `make up-prod`, cuyas bases existentes dejarían de abrirse.

### Identidad

La API valida tokens HS256 con `sub`, `role`, `aud`, `iss` y `exp`. CoTeach puede emitirlos desde Odoo con el mismo `AUTH_SECRET`, sin cambiar código. Si prefiere firma asimétrica, será otro cambio.

### Dependencias de Python

Los archivos de requisitos dicen qué hace falta y `backend/constraints.txt`, generado a partir de ellos con uv, fija la versión de todo lo que arrastran. Es uno solo para todas las imágenes, así que la API y el worker no pueden llevar versiones distintas de lo mismo. Cada construcción comprueba que no se ha instalado nada fuera de él. Vale para x86 y ARM, porque no se conoce la arquitectura del servidor.

## Risks / Trade-offs

- **Debates públicos en internet:** ARCHITECTURE §6 avisa de que estar publicado no basta para reutilizar un audio. La demo no publica el audio, pero sí su transcripción y su análisis. La persona ha decidido mostrar los debates y las clases sintéticas; la máquina se enciende solo para las presentaciones.
- **Memoria compartida con Odoo:** el worker llega a unos 6,9 GiB. Si no hay margen, el sistema puede matar procesos. Se confirma antes de instalar.
- **Revisión docente:** sin la web, CoTeach tiene que ofrecerla en su plataforma. Si no, todo se publica al vencer el plazo.

## Open Questions

- Si la cuenta de estudiante da acceso a la oferta de Azure, y qué regiones y tamaños permite. Si no, la demo se queda en local hasta tener otra suscripción.
- Sistema, memoria libre y arquitectura del servidor de CoTeach, y dónde corre Odoo.
