# Guía del administrador

[English](../admin-guide.md) · [Français](../fr/admin-guide.md) · **Español** · [Italiano](../it/admin-guide.md) · [Deutsch](../de/admin-guide.md)

Esta guía es para el administrador de NS8 que instala y gestiona FreshRSS.

## Instalación

```sh
add-module ghcr.io/stephdl/freshrss:latest 1
```

El módulo necesita un dominio de usuarios en el clúster, OpenLDAP o Samba. Cree primero uno en
**Dominios y usuarios**.

### Disco adicional

Los artículos pueden residir en un disco adicional del nodo. Cuando el nodo tiene uno, el
cuadro de diálogo de instalación permite elegir un disco para el volumen `mysql-data`. Contiene
la base de datos MariaDB: los feeds y los artículos de todos los usuarios. Crece con el número
de feeds y el tiempo de conservación de los artículos.

Desde la línea de comandos, indique el punto de montaje del disco:

```sh
api-cli run cluster/add-module --data '{"image":"ghcr.io/stephdl/freshrss:latest","node":1,"volumes":{"mysql-data":"/srv/pool0"}}'
```

La elección se hace al crear la instancia. Para pasar una instancia a otro disco, muévala en el
centro de software y elija el disco.

## Antes de la primera configuración

FreshRSS necesita un nombre de host que apunte al nodo, por ejemplo `rss.example.org`. Dex usa
el mismo nombre de host, bajo `/dex`.

Cree el registro DNS antes de guardar con Let's Encrypt. Los resolutores públicos guardan en
caché una solicitud fallida como `NXDOMAIN` hasta 30 minutos. Además, Let's Encrypt bloquea un
nombre de host durante una hora después de 5 solicitudes fallidas. Cuando se rechaza el
certificado, no se guarda nada: la instancia conserva su nombre de host y sus ajustes actuales.

Sin Let's Encrypt, Traefik sirve un certificado autofirmado. En ese caso, FreshRSS omite la
comprobación del certificado cuando se comunica con Dex, así que el inicio de sesión sigue
funcionando. El navegador muestra una advertencia.

## Ajustes

| Campo | Significado |
| --- | --- |
| Nombre de host | La dirección que abren los usuarios. Dex responde en el mismo host, bajo `/dex`. |
| Let's Encrypt | Solicitar un certificado para el nombre de host. |
| Dominio de usuarios | El dominio de usuarios de NS8 con el que los usuarios inician sesión. Obligatorio. |
| Grupo de acceso | Solo los miembros de este grupo pueden iniciar sesión. Vacío significa todos los usuarios del dominio. |
| Grupo de administradores | Los miembros de este grupo son administradores de FreshRSS. Vacío significa que no hay ningún administrador. |
| Actualización de los feeds | Minutos entre dos actualizaciones de los feeds: 15, 30 o 60. |
| Aplicaciones móviles | Permitir aplicaciones mediante las API de Google Reader y Fever. |

Los mismos campos desde la línea de comandos:

```sh
api-cli run module/freshrss1/configure-module --data - <<EOF
{
  "host": "rss.example.org",
  "lets_encrypt": true,
  "user_domain": "example.org",
  "access_group": "",
  "admin_group": "rss-admins",
  "api_enabled": true,
  "refresh_minutes": 30
}
EOF
```

Todos los campos son obligatorios. Consulte los valores actuales con:

```sh
api-cli run module/freshrss1/get-configuration
```

Errores de validación:

- `domain_already_used_in_traefik`: otra ruta ya usa este nuevo nombre de host.
- `user_domain_not_found`: este nuevo dominio de usuarios no existe en el clúster.

El nombre de host y el dominio de usuarios ya guardados en la instancia siempre se aceptan.

## Usuarios y grupos

La cuenta de FreshRSS de un usuario se crea en su primer inicio de sesión. Su nombre es el
nombre de inicio de sesión en el dominio de usuarios: `uid` en OpenLDAP, `sAMAccountName` en
Active Directory.

FreshRSS solo acepta letras, dígitos y `_ . @ -` en un nombre de cuenta, hasta 39 caracteres, y
el primer carácter no puede ser `.`, `@` ni `-`. Un nombre de inicio de sesión que no cumpla
estas reglas no puede obtener una cuenta de FreshRSS.

Un temporizador lee los grupos cada 5 minutos y los aplica a Dex y a FreshRSS. Un cambio en un
grupo tarda hasta 5 minutos en aplicarse.

- En Active Directory, los miembros de grupos anidados cuentan. En OpenLDAP, solo cuentan los
  miembros directos del grupo.
- Un grupo de acceso inexistente o vacío no deja entrar a nadie.
- Un usuario que sale del grupo de acceso, o del dominio de usuarios, se desactiva en FreshRSS
  en la siguiente actualización. La sesión abierta y las aplicaciones móviles dejan de
  funcionar. La cuenta y sus feeds se conservan, y vuelven con el usuario.
- Cuando el dominio de usuarios se elimina del clúster, nadie puede iniciar sesión y todas las
  cuentas se desactivan. Los datos y los ajustes permanecen. Cuando el dominio vuelve, los
  usuarios inician sesión de nuevo sin tener que hacer nada.
- Cuando no se puede acceder al dominio de usuarios, no cambia nada. Se conservan los últimos
  miembros conocidos, para el acceso y para los administradores.

### Administradores

Los miembros del grupo de administradores gestionan los usuarios de FreshRSS y los ajustes del
sistema en FreshRSS.

- Un usuario añadido al grupo obtiene los derechos de administrador en la siguiente
  actualización. Un nuevo miembro que inicia sesión por primera vez también espera a la
  siguiente actualización.
- Un usuario eliminado del grupo pierde los derechos de administrador en la siguiente
  actualización.
- Si el grupo de administradores no existe, se conservan los administradores actuales. A menudo
  se trata de una errata o de un grupo que ha cambiado de nombre.
- Sin un grupo de administradores, nadie es administrador. Los usuarios siguen leyendo sus
  propios feeds.

No cambie los derechos de administrador dentro de FreshRSS: la siguiente actualización vuelve a
poner los del grupo.

## Aplicaciones móviles

Las aplicaciones como NetNewsWire, Reeder o ReadYou no pueden usar el inicio de sesión del
dominio. Active **Aplicaciones móviles** en Configuración. Después, cada usuario abre
**Configuración** y luego **Perfil** en FreshRSS, y define una contraseña API. Las aplicaciones
usan el nombre de inicio de sesión y esta contraseña API con una de estas direcciones:

- API de Google Reader: `https://<host>/api/greader.php`
- API de Fever: `https://<host>/api/fever.php`

Un usuario desactivado pierde el acceso a la API en la siguiente actualización, igual que la
sesión web.

## Correo

FreshRSS envía correo a través del relay de correo del clúster cuando está activado, desde
`noreply@<host>`. Los ajustes siguen los del relay. No hay ningún campo en el módulo. Configure
el relay en **Configuración**, **Notificaciones de correo electrónico**.

FreshRSS usa el correo solo para validar una dirección, y esta comprobación está desactivada.
En la práctica no envía nada.

## Copia de seguridad, restauración, clonación y traslado

La copia de seguridad contiene:

- un volcado de la base de datos MariaDB, que se hace antes de cada copia de seguridad. El
  módulo lo hace incluso cuando está parado.
- el volumen `freshrss-data`: `config.php`, los ajustes de los usuarios y los favicons.
- el volumen `freshrss-extensions`.
- las contraseñas de la base de datos y los secretos de OpenID Connect.

Las sesiones de Dex y las claves de firma no se guardan. Los usuarios vuelven a iniciar sesión
después de una restauración.

Una restauración, una clonación y un traslado dan una copia idéntica: mismo nombre de host,
ajustes y datos. Solo se desactiva Let's Encrypt, porque es posible que el DNS siga apuntando
al nodo antiguo. Vuelva a activarlo en Configuración cuando el DNS apunte al nuevo.

También se conserva un dominio de usuarios que no está en el clúster. Nadie puede iniciar
sesión hasta que vuelva.

Un clon, o una restauración junto a un original en funcionamiento, comparte el nombre de host
con él, y puede responder cualquiera de los dos. Elimine uno de ellos, o indique un nuevo
nombre de host a uno de ellos en Configuración.

Una restauración que sustituye a la instancia de origen la quita de los planes de copia de
seguridad. Añada la nueva instancia a un plan de copia de seguridad.

## Extensiones

El volumen `freshrss-extensions` contiene las extensiones de FreshRSS y está incluido en la
copia de seguridad. Para añadir una, copie su carpeta en el contenedor y después actívela en
FreshRSS como administrador:

```sh
runagent -m freshrss1 podman cp ./xExtension-Example freshrss-app:/var/www/FreshRSS/extensions/
```

### Artículos completos con af_readability

[af_readability](https://github.com/Niehztog/freshrss-af-readability) obtiene el texto completo
de un artículo desde su sitio web, sin tener que escribir ningún selector CSS. Encuentra el
texto principal como lo hace la vista de lectura de Firefox. No necesita ningún otro servicio.

El módulo no la incluye: el repositorio no tiene licencia, así que la imagen no puede
incorporarla. FreshRSS no puede subir una extensión desde su interfaz web. Instálela a mano en
el nodo.

El proyecto no tiene etiquetas ni versiones publicadas. Fije un commit. Tome el último de la
[lista de commits](https://github.com/Niehztog/freshrss-af-readability/commits/master) y
después ejecute como root en el nodo:

```sh
module=freshrss1
commit=082472c34368a564ee7efdde29124ff68b021903
tmp=$(mktemp -d)
curl -fsSL "https://codeload.github.com/Niehztog/freshrss-af-readability/tar.gz/${commit}" \
  | tar -xz -C "${tmp}"
mv "${tmp}/freshrss-af-readability-${commit}" "${tmp}/af_readability"
runagent -m "${module}" podman exec freshrss-app \
  rm -rf /var/www/FreshRSS/extensions/af_readability
tar -C "${tmp}" -cf - af_readability | runagent -m "${module}" podman exec -i freshrss-app \
  sh -c 'cd /var/www/FreshRSS/extensions && tar -xf - && chown -R root:www-data af_readability && chmod -R go-w af_readability'
rm -rf "${tmp}"
```

Después, actívela en FreshRSS. Debe ser administrador de FreshRSS, un miembro del grupo de
administradores definido en la Configuración del módulo:

1. Abra **Configuración**, después **Extensiones**, y active **Af_Readability**.
2. Haga clic en su rueda dentada y marque los feeds o las categorías que se deben procesar.
   Deje fuera los feeds de publicaciones cortas, como los toots de Mastodon o los mensajes de
   foros.
3. Guarde.

Solo los artículos nuevos obtienen el texto completo. Para procesar los artículos que ya están,
abra los ajustes del feed, haga clic en **Borrar todos los artículos** y después en
**Actualizar fuentes**. Se pierden el estado de lectura y los favoritos de ese feed.

#### Actualizar af_readability

Ejecute los mismos comandos con el nuevo commit. Sustituyen la carpeta, así que los archivos
eliminados en el proyecto original no se quedan. Se conserva la lista de feeds marcados por
cada usuario: se guarda en los ajustes del usuario, no en la carpeta de la extensión.

Consultar la versión instalada:

```sh
runagent -m freshrss1 podman exec freshrss-app \
  cat /var/www/FreshRSS/extensions/af_readability/metadata.json
```

Para enterarse de las nuevas versiones, suscríbase en FreshRSS al feed de commits del
proyecto:

```
https://github.com/Niehztog/freshrss-af-readability/commits/master.atom
```

La página **Extensiones** también muestra la versión del catálogo oficial junto a la
instalada.

## Desinstalación

```sh
remove-module --no-preserve freshrss1
```

Esto elimina los feeds, los artículos y los ajustes de todos los usuarios.

## Resolución de problemas

Leer los registros de la instancia:

```sh
api-server-logs logs -e module -n freshrss1
```

Comprobar los servicios:

```sh
runagent -m freshrss1 systemctl --user status freshrss.service mariadb-app.service dex-app.service freshrss-app.service
runagent -m freshrss1 systemctl --user list-timers freshrss-ldap-group.timer
```

Aplicar los grupos ahora, sin esperar al temporizador:

```sh
runagent -m freshrss1 freshrss-apply-config
```

Casos frecuentes:

- Dex rechaza una contraseña correcta: el usuario no está en el grupo de acceso, o la
  actualización de los grupos todavía no se ha ejecutado. Espere 5 minutos o aplique los grupos
  ahora.
- La página de inicio de sesión de Dex no se carga: compruebe que la ruta `freshrss1-dex`
  existe en Traefik y que `dex-app.service` está en ejecución.
- Un administrador ha perdido los derechos de administrador: compruebe el grupo de
  administradores en el dominio de usuarios. FreshRSS lo sigue en cada actualización.
