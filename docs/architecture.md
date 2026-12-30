# Architecture

**English** · [Français](fr/architecture.md) · [Español](es/architecture.md) · [Italiano](it/architecture.md) · [Deutsch](de/architecture.md)

This page is for developers and for administrators who debug the module.

## Network

The module is rootless and asks for two TCP ports. Traefik routes the host name to them:

| Route | Target | Path |
| --- | --- | --- |
| `freshrss1` | FreshRSS, first port | `/` |
| `freshrss1-dex` | Dex, second port | `/dex`, prefix kept |

The ports listen on `127.0.0.1` only. The pod uses pasta with `--map-gw`: from inside the pod,
`10.0.2.2` leads to the node loopback, where ldapproxy, the email relay and Traefik listen.
The pod maps `accountprovider` and the host name to `10.0.2.2`. FreshRSS calls Dex through its
public URL, so the host name must reach Traefik.

## Components

| Container | Image | Role |
| --- | --- | --- |
| `mariadb-app` | `docker.io/mariadb` | Database of FreshRSS |
| `dex-app` | `ghcr.io/dexidp/dex` | OpenID Connect provider, LDAP connector |
| `freshrss-app` | `docker.io/freshrss/freshrss` | FreshRSS behind Apache and `mod_auth_openidc` |

### Systemd units

| Unit | Role |
| --- | --- |
| `freshrss.service` | The pod. Requires the three containers. |
| `mariadb-app.service` | Waits until MariaDB answers before FreshRSS starts. |
| `dex-app.service` | Dex. |
| `freshrss-app.service` | FreshRSS. The first start installs the database, up to 300 seconds. |
| `freshrss-ldap-group.timer` | Runs `freshrss-ldap-group.service` every 5 minutes. |
| `freshrss-ldap-group.service` | Runs `freshrss-apply-config` to apply the groups. |

### Volumes

| Volume | Content | Backup |
| --- | --- | --- |
| `mysql-data` | The database: feeds and articles. Can go on an additional disk. | Through a dump |
| `freshrss-data` | `config.php`, user settings, favicons | Yes |
| `freshrss-extensions` | FreshRSS extensions | Yes |
| `dex-data` | Dex sessions and signing keys | No |

## Sign-in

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

1. FreshRSS runs with `http_auth`. `mod_auth_openidc` signs the user in through Dex and gives
   FreshRSS the `preferred_username` claim as the login name.
2. Dex reads the user in the user domain. The login attribute is `uid` on OpenLDAP and
   `sAMAccountName` on Active Directory. It is also the Dex user id: FreshRSS keys its accounts
   on the login name.
3. Apache removes the `Remote-User` and `X-WebAuth-User` headers sent by the client. Only
   `mod_auth_openidc` sets the user.
4. Without Let's Encrypt, `mod_auth_openidc` skips the certificate check of Dex, which has a
   self-signed certificate.
5. The web session lasts 8 hours without activity and 7 days at most.

The apps use the Google Reader and Fever APIs with an API password stored by FreshRSS. They do
not go through Dex.

## Group refresh

`freshrss-apply-config` writes the configuration and applies the groups. It runs from
`configure-module`, from the update, from the events, and from the timer. A lock keeps two runs
apart.

1. It reads the members of the access group. On Active Directory, a matching rule in chain
   includes nested groups. On OpenLDAP, it reads `memberUid` of the `posixGroup`.
2. It writes an LDAP filter with the allowed login names into the Dex configuration. A missing
   or empty group gives a filter that matches nobody.
3. It reads the members of the administrators group.
4. It sets `enabled` and `is_admin` on every FreshRSS user through `apply-settings.php`, run with
   the PHP of the FreshRSS container.

When the directory cannot be read, the last known access filter and administrators are kept.
When the user domain is not in the cluster, Dex gets a connector that reaches no directory and a
filter that matches nobody, and every user is disabled.

`freshrss-domain-changed` handles `user-domain-changed` and `service-ldap-changed`. An internal
domain that comes back sends only the second one. The script binds the domain, because the core
refuses to bind a missing one, waits for the LDAP proxy to give it a port, then runs
`freshrss-apply-config`. It binds only when needed: a bind makes the account providers send
`service-ldap-changed` again.

FreshRSS needs a default user, which is its first administrator. The module sets it to the first
member of the administrators group, or to the placeholder `_ns8_no_admin` when the group is
empty.

## Configuration files

All paths are relative to the state directory of the instance.

| File | Written by | Content |
| --- | --- | --- |
| `environment` | `configure-module` | Host name, user domain, groups, API, refresh interval |
| `secrets/oidc.env` | `create-module` | OIDC client secret and session crypto key. Never regenerated. |
| `secrets/mariadb.env` | `create-module` | Root and FreshRSS database passwords. Never regenerated. |
| `secrets/dex.env` | `freshrss-apply-config` | Client secret and LDAP bind password for Dex |
| `secrets/freshrss.env` | `freshrss-apply-config` | Environment of the FreshRSS container |
| `dex/config.yaml` | `freshrss-apply-config` | Dex configuration |
| `dex/access-clause` | `freshrss-apply-config` | Last access group and its LDAP filter |
| `freshrss/admins` | `freshrss-apply-config` | Last known administrators |
| `freshrss/ns8.conf` | `freshrss-apply-config` | Apache settings for the headers and the TLS check |

`secrets/freshrss.env` holds `FRESHRSS_INSTALL`, read only at the first start. Later changes go
through `apply-settings.php`: base URL, API, default user, email relay, user flags.

## Let's Encrypt state

`configure-module` sets the routes before it saves any setting: a refused certificate stops the
save, and the instance keeps its host name and its routes.
`get-configuration` reports Let's Encrypt as on only when the environment asks for it and both
routes have it. A restore and a clone set it to off.

## Backup and restore

`state-include.conf` lists `state/freshrss.sql`, `secrets/mariadb.env`, `secrets/oidc.env`, and
the `freshrss-data` and `freshrss-extensions` volumes.

- `module-dump-state` dumps the database before the backup. When the module is stopped, it
  starts a private MariaDB server on the volume, with no network, just for the dump. A module
  that never started has no dump.
- `module-cleanup-state` removes the dump after the backup.
- `restore-module/06copyenv` copies the settings and sets Let's Encrypt to off.
- `restore-module/40restore_database` loads the dump into `mysql-data` with the MariaDB
  entrypoint. The restored passwords match `config.php` in `freshrss-data`.
- `restore-module/50configure` and `clone-module/50configure` run `configure-module` with the
  settings of the source. The request comes from `freshrss_copy.py`, always with Let's Encrypt
  off.

`configure-module` accepts the host and the user domain already saved, without a check: a copy
may share the host of its source, and its domain may be missing. A new host used elsewhere, or a
new domain that is not in the cluster, is refused.

## Actions

| Action | Role |
| --- | --- |
| `create-module` | Creates the secrets once. |
| `configure-module` | Validates, saves the environment, sets the routes, binds the user domain, writes the configuration, starts the services. |
| `get-configuration` | Returns the settings, the user domains, the route state and the email relay state. |
| `restore-module` | Restores the settings and the database, then configures. |
| `clone-module` | Configures with the settings of the source, for a clone and for a move. |
| `destroy-module` | Releases the user domain. |

`update-module.d/20restart` writes the configuration, restarts the services and applies the
settings again.

## Versions

The images are pinned in [build-images.sh](../build-images.sh) and updated by Renovate:

- FreshRSS `1.31.1`
- MariaDB `12.3.4`
- Dex `v2.46.1`
