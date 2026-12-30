# Arquitectura

[English](../architecture.md) · [Français](../fr/architecture.md) · **Español** · [Italiano](../it/architecture.md) · [Deutsch](../de/architecture.md)

Esta página es para los desarrolladores y para los administradores que depuran el módulo.

## Red

El módulo es rootless y pide dos puertos TCP. Traefik dirige el nombre de host hacia ellos:

| Ruta | Destino | Camino |
| --- | --- | --- |
| `freshrss1` | FreshRSS, primer puerto | `/` |
| `freshrss1-dex` | Dex, segundo puerto | `/dex`, se conserva el prefijo |

Los puertos escuchan solo en `127.0.0.1`. El pod usa pasta con `--map-gw`: desde dentro del
pod, `10.0.2.2` lleva al loopback del nodo, donde escuchan ldapproxy, el relay de correo y
Traefik. El pod asocia `accountprovider` y el nombre de host a `10.0.2.2`. FreshRSS llama a Dex
a través de su URL pública, así que el nombre de host debe llegar a Traefik.

## Componentes

| Contenedor | Imagen | Función |
| --- | --- | --- |
| `mariadb-app` | `docker.io/mariadb` | Base de datos de FreshRSS |
| `dex-app` | `ghcr.io/dexidp/dex` | Proveedor OpenID Connect, conector LDAP |
| `freshrss-app` | `docker.io/freshrss/freshrss` | FreshRSS detrás de Apache y `mod_auth_openidc` |

### Unidades de systemd

| Unidad | Función |
| --- | --- |
| `freshrss.service` | El pod. Requiere los tres contenedores. |
| `mariadb-app.service` | Espera a que MariaDB responda antes de que arranque FreshRSS. |
| `dex-app.service` | Dex. |
| `freshrss-app.service` | FreshRSS. El primer arranque instala la base de datos, hasta 300 segundos. |
| `freshrss-ldap-group.timer` | Ejecuta `freshrss-ldap-group.service` cada 5 minutos. |
| `freshrss-ldap-group.service` | Ejecuta `freshrss-apply-config` para aplicar los grupos. |

### Volúmenes

| Volumen | Contenido | Copia de seguridad |
| --- | --- | --- |
| `mysql-data` | La base de datos: feeds y artículos. Puede ir en un disco adicional. | Mediante un volcado |
| `freshrss-data` | `config.php`, ajustes de los usuarios, favicons | Sí |
| `freshrss-extensions` | Extensiones de FreshRSS | Sí |
| `dex-data` | Sesiones y claves de firma de Dex | No |

## Inicio de sesión

```mermaid
sequenceDiagram
    participant B as Browser
    participant F as FreshRSS (mod_auth_openidc)
    participant D as Dex
    participant L as ldapproxy
    B->>F: GET https://host/
    F->>B: redirect to https://host/dex/auth
    B->>D: login and password
    D->>L: bind and search the user with the access filter
    D->>B: redirect to https://host/i/oidc/ with a code
    F->>D: exchange the code
    F->>F: Remote-User = preferred_username
```

1. FreshRSS funciona con `http_auth`. `mod_auth_openidc` inicia la sesión del usuario a través
   de Dex y entrega a FreshRSS el claim `preferred_username` como nombre de inicio de sesión.
2. Dex lee el usuario en el dominio de usuarios. El atributo de inicio de sesión es `uid` en
   OpenLDAP y `sAMAccountName` en Active Directory. También es el identificador de usuario de
   Dex: FreshRSS identifica sus cuentas por el nombre de inicio de sesión.
3. Apache elimina las cabeceras `Remote-User` y `X-WebAuth-User` enviadas por el cliente. Solo
   `mod_auth_openidc` define el usuario.
4. Sin Let's Encrypt, `mod_auth_openidc` omite la comprobación del certificado de Dex, que
   tiene un certificado autofirmado.
5. La sesión web dura 8 horas sin actividad y 7 días como máximo.

Las aplicaciones usan las API de Google Reader y Fever con una contraseña API que guarda
FreshRSS. No pasan por Dex.

## Actualización de los grupos

`freshrss-apply-config` escribe la configuración y aplica los grupos. Se ejecuta desde
`configure-module`, desde la actualización, desde los eventos y desde el temporizador. Un
bloqueo evita que dos ejecuciones se solapen.

1. Lee los miembros del grupo de acceso. En Active Directory, una regla de coincidencia en
   cadena incluye los grupos anidados. En OpenLDAP, lee `memberUid` del `posixGroup`.
2. Escribe en la configuración de Dex un filtro LDAP con los nombres de inicio de sesión
   permitidos. Un grupo inexistente o vacío da un filtro que no coincide con nadie.
3. Lee los miembros del grupo de administradores.
4. Define `enabled` e `is_admin` en cada usuario de FreshRSS mediante `apply-settings.php`,
   ejecutado con el PHP del contenedor de FreshRSS.

Cuando no se puede leer el directorio, se conservan el último filtro de acceso y los últimos
administradores conocidos. Cuando el dominio de usuarios no está en el clúster, Dex recibe un
conector que no llega a ningún directorio y un filtro que no coincide con nadie, y todos los
usuarios se desactivan.

`freshrss-domain-changed` gestiona `user-domain-changed` y `service-ldap-changed`. Un dominio
interno que vuelve envía solo el segundo. El script vincula el dominio, porque el core se niega
a vincular uno que no existe, espera a que el proxy LDAP le asigne un puerto y después ejecuta
`freshrss-apply-config`. Solo vincula cuando es necesario: una vinculación hace que los
proveedores de cuentas vuelvan a enviar `service-ldap-changed`.

FreshRSS necesita un usuario predeterminado, que es su primer administrador. El módulo lo
define como el primer miembro del grupo de administradores, o como el marcador `_ns8_no_admin`
cuando el grupo está vacío.

## Archivos de configuración

Todas las rutas son relativas al directorio de estado de la instancia.

| Archivo | Lo escribe | Contenido |
| --- | --- | --- |
| `environment` | `configure-module` | Nombre de host, dominio de usuarios, grupos, API, intervalo de actualización |
| `secrets/oidc.env` | `create-module` | Secreto de cliente OIDC y clave de cifrado de sesión. Nunca se vuelven a generar. |
| `secrets/mariadb.env` | `create-module` | Contraseñas de la base de datos de root y FreshRSS. Nunca se vuelven a generar. |
| `secrets/dex.env` | `freshrss-apply-config` | Secreto de cliente y contraseña de enlace LDAP para Dex |
| `secrets/freshrss.env` | `freshrss-apply-config` | Entorno del contenedor de FreshRSS |
| `dex/config.yaml` | `freshrss-apply-config` | Configuración de Dex |
| `dex/access-clause` | `freshrss-apply-config` | Último grupo de acceso y su filtro LDAP |
| `freshrss/admins` | `freshrss-apply-config` | Últimos administradores conocidos |
| `freshrss/ns8.conf` | `freshrss-apply-config` | Ajustes de Apache para las cabeceras y la comprobación TLS |

`secrets/freshrss.env` contiene `FRESHRSS_INSTALL`, que solo se lee en el primer arranque. Los
cambios posteriores pasan por `apply-settings.php`: URL base, API, usuario predeterminado,
relay de correo, opciones de los usuarios.

## Estado de Let's Encrypt

`configure-module` define las rutas antes de guardar cualquier ajuste: un certificado rechazado
detiene el guardado, y la instancia conserva su nombre de host y sus rutas.
`get-configuration` indica que Let's Encrypt está activado solo cuando el entorno lo pide y las
dos rutas lo tienen. Una restauración y una clonación lo desactivan.

## Copia de seguridad y restauración

`state-include.conf` incluye `state/freshrss.sql`, `secrets/mariadb.env`, `secrets/oidc.env` y
los volúmenes `freshrss-data` y `freshrss-extensions`.

- `module-dump-state` vuelca la base de datos antes de la copia de seguridad. Cuando el módulo
  está parado, inicia un servidor MariaDB privado sobre el volumen, sin red, solo para el
  volcado. Un módulo que nunca ha arrancado no tiene volcado.
- `module-cleanup-state` elimina el volcado después de la copia de seguridad.
- `restore-module/06copyenv` copia los ajustes y desactiva Let's Encrypt.
- `restore-module/40restore_database` carga el volcado en `mysql-data` con el entrypoint de
  MariaDB. Las contraseñas restauradas coinciden con `config.php` en `freshrss-data`.
- `restore-module/50configure` y `clone-module/50configure` ejecutan `configure-module` con los
  ajustes del origen. La petición procede de `freshrss_copy.py`, siempre con Let's Encrypt
  desactivado.

`configure-module` acepta sin comprobación el host y el dominio de usuarios ya guardados: una
copia puede compartir el host de su origen, y su dominio puede no existir. Se rechaza un host
nuevo que ya se use en otra parte, o un dominio nuevo que no esté en el clúster.

## Acciones

| Acción | Función |
| --- | --- |
| `create-module` | Crea los secretos una sola vez. |
| `configure-module` | Valida, guarda el entorno, define las rutas, vincula el dominio de usuarios, escribe la configuración, inicia los servicios. |
| `get-configuration` | Devuelve los ajustes, los dominios de usuarios, el estado de las rutas y el estado del relay de correo. |
| `restore-module` | Restaura los ajustes y la base de datos, y después configura. |
| `clone-module` | Configura con los ajustes del origen, para una clonación y para un traslado. |
| `destroy-module` | Libera el dominio de usuarios. |

`update-module.d/20restart` escribe la configuración, reinicia los servicios y vuelve a aplicar
los ajustes.

## Versiones

Las imágenes están fijadas en [build-images.sh](../../build-images.sh) y las actualiza Renovate:

- FreshRSS `1.31.1`
- MariaDB `12.3.4`
- Dex `v2.46.1`
