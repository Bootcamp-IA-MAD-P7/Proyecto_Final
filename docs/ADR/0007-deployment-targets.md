# ADR-0007: Public demo and CoTeach server as deployment targets

- **Estado:** Aceptado
- **Fecha:** 2026-12-11
- **Decisores:** Glezino, por el equipo del proyecto
- **Relacionado:** RF-04, RNF-01, RNF-03; reemplaza a [ADR-0005](0005-local-only-environment.md); [ARCHITECTURE §9](../ARCHITECTURE.md#9-despliegue); E9 del [ROADMAP](../ROADMAP.md), [#180](https://github.com/Bootcamp-IA-MAD-P7/Proyecto_Final/issues/180).

## Contexto

ADR-0005 dejó todo en local mientras no hubiera servidor. Ahora hay dos necesidades distintas: enseñar el proyecto al público en una dirección abierta y que CoTeach use el servicio en su propio servidor, integrado por API con su plataforma. La web solo existe por el carácter pedagógico del proyecto: CoTeach no la usará.

## Decisión

Hay dos destinos, los dos con Docker Compose en una máquina Linux y con la configuración de producción como base:

- **Demo pública, en una máquina virtual de Azure.** Lleva la web, la API, la base de datos y un worker simulado, sin modelos, detrás de Caddy en una sola dirección HTTPS. Solo contiene debates públicos y clases sintéticas. Cualquiera entra con los usuarios de prueba. Se enciende para las presentaciones y se restablece con un comando.
- **Servidor de CoTeach, para el uso real.** Lleva la API, el worker, maintenance y la base de datos, sin la web ni el emisor de pruebas. La API queda cerrada a la propia máquina salvo que se configure otra dirección.

Las clases reales solo se procesan en infraestructura de CoTeach, nunca en la demo. El desarrollo y las pruebas siguen en local y en el CI: no hay un entorno de pruebas para `dev`.

## Alternativas consideradas

- **Seguir solo en local (ADR-0005):** la demo depende del equipo de una persona y el servicio no se prueba fuera de él.
- **Servicios gestionados de Azure para los contenedores y la base de datos:** piden otra configuración, que CoTeach no reutilizaría.
- **Publicar solo la web con la API simulada en el navegador:** es más barato, pero no enseña las clases ya procesadas ni el servicio real.
- **Procesar con los modelos en Azure:** necesita una máquina mucho mayor y no aporta nada a una demo.

## Consecuencias

- Desplegar la demo ensaya el procedimiento que seguirá el servidor de CoTeach.
- La demo muestra un resultado de ejemplo en cada subida: no prueba los modelos ni su rendimiento.
- La demo está abierta a quien tenga la dirección, y los audios que se suban llegan a la máquina hasta que se restablece. Por eso la web lo avisa y la máquina no se deja encendida. Se limita el tamaño de cada subida, pero no cuántas se envían: un abuso se corta apagando la máquina y, según el daño, restableciendo la demo o creando otra máquina.
- Hay otra configuración de Compose que mantener por cada destino, y un coste de Azure.
- El servidor de CoTeach necesita que confirmen sus recursos y dónde corre su plataforma.
