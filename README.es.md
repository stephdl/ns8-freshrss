# ns8-freshrss

[English](README.md) · [Français](README.fr.md) · **Español** · [Italiano](README.it.md) · [Deutsch](README.de.md)

[FreshRSS](https://freshrss.org) para [NethServer 8](https://github.com/NethServer/ns8-core).
FreshRSS es un lector de feeds RSS y Atom que usted aloja en su propio servidor. Las
aplicaciones móviles y de escritorio se conectan mediante las API de Google Reader y Fever.

Los usuarios inician sesión con su cuenta del dominio de usuarios de NS8, OpenLDAP o Active
Directory. FreshRSS no tiene contraseñas locales: el módulo ejecuta [Dex](https://dexidp.io),
un proveedor OpenID Connect conectado al dominio de usuarios, y FreshRSS confía en él.

```mermaid
flowchart LR
    B[Browser or app] -- "https://host/" --> T["Traefik :443"]
    subgraph NS8["NS8 node"]
        T --> F["freshrss-app<br/>FreshRSS + mod_auth_openidc"]
        T -- "/dex" --> D["dex-app<br/>OpenID Connect"]
        F -- "OIDC" --> D
        F --> M[("mariadb-app<br/>feeds and articles")]
        D -- "LDAP" --> L["ldapproxy<br/>user domain"]
    end
```

FreshRSS y Dex comparten un nombre de host. Dex responde bajo `/dex`.

## Documentación

- [Guía del administrador](docs/es/admin-guide.md): instalación, configuración, grupos,
  administradores, aplicaciones móviles, correo, copia de seguridad y restauración, resolución
  de problemas.
- [Guía del usuario](docs/es/user-guide.md): para las personas que leen sus feeds. Iniciar sesión,
  añadir feeds, leer artículos completos, aplicaciones móviles.
- [Arquitectura](docs/es/architecture.md): contenedores, unidades, flujo de inicio de sesión,
  actualización de los grupos, archivos de configuración, copia de seguridad, acciones.

Para obtener los artículos completos sin un selector CSS para cada feed, instale a mano la
extensión af_readability: consulte
[Artículos completos con af_readability](docs/es/admin-guide.md#artículos-completos-con-af_readability).

## Inicio rápido

```sh
add-module ghcr.io/stephdl/freshrss:latest 1
```

Los artículos se pueden colocar en un disco adicional del nodo, que se elige durante la
instalación: consulte la [Guía del administrador](docs/es/admin-guide.md#disco-adicional).

El comando muestra el nombre de la instancia, por ejemplo `freshrss1`. Cree primero un registro
DNS para el nombre de host y después rellene la página Configuración, o bien:

```sh
api-cli run module/freshrss1/configure-module --data '{"host": "rss.example.org", "lets_encrypt": true, "user_domain": "example.org", "access_group": "", "admin_group": "rss-admins", "api_enabled": true, "refresh_minutes": 30}'
```

La cuenta de FreshRSS de un usuario se crea en su primer inicio de sesión. Su nombre es el
nombre de inicio de sesión en el dominio de usuarios.

## Limitaciones conocidas

- Un cambio en un grupo tarda hasta 5 minutos en aplicarse. Un temporizador vuelve a leer los
  grupos cada 5 minutos.
- FreshRSS solo acepta letras, dígitos y `_ . @ -` en un nombre de cuenta, hasta 39
  caracteres. Un nombre de inicio de sesión con otros caracteres no puede obtener una cuenta de
  FreshRSS.
- Dex necesita el atributo `displayName`. La cuenta integrada `Administrator` de un dominio
  Samba no lo tiene y no puede iniciar sesión. Use una cuenta normal.
- Las aplicaciones no pueden usar el inicio de sesión del dominio. Cada usuario define una
  contraseña API en FreshRSS.
- Las sesiones de Dex no se incluyen en la copia de seguridad. Los usuarios vuelven a iniciar
  sesión después de una restauración.

## Pruebas

Las pruebas de Robot Framework de [tests/](tests/) se ejecutan en la CI en un nodo NS8 nuevo
con un dominio de usuarios OpenLDAP. Cubren la instalación, el inicio de sesión, los grupos de
acceso y de administradores, un cliente que falsifica la cabecera de usuario, la API móvil, la
copia de seguridad y la restauración, y por último la eliminación. Active Directory y Let's
Encrypt no se cubren en la CI.

Ejecute la batería de pruebas contra su propio nodo con:

```sh
./test-module.sh <NODE_ADDR> ghcr.io/stephdl/freshrss:latest
```

Las pruebas unitarias de `freshrss-apply-config` solo necesitan podman. Se ejecutan con Python
3.11 y 3.13, las versiones del core de NS8, y la CI las ejecuta antes de compilar las imágenes:

```sh
tests/unit/run.sh
```

## Traducciones

La interfaz está traducida al inglés, francés, italiano, alemán, español, portugués, portugués
de Brasil y euskera, en `ui/public/i18n/<lang>/translation.json`. Este README y las páginas de
`docs/` están traducidos al francés, español, italiano y alemán, en `README.<lang>.md` y
`docs/<lang>/`.
