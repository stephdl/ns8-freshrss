# ns8-freshrss

**English** · [Français](README.fr.md) · [Español](README.es.md) · [Italiano](README.it.md) · [Deutsch](README.de.md)

[FreshRSS](https://freshrss.org) for [NethServer 8](https://github.com/NethServer/ns8-core).
FreshRSS is a self-hosted RSS and Atom feed reader. Mobile and desktop apps connect through the
Google Reader and Fever APIs.

People sign in with their NS8 user domain account, OpenLDAP or Active Directory. FreshRSS has
no local password: the module runs [Dex](https://dexidp.io), an OpenID Connect provider wired
to the user domain, and FreshRSS trusts it.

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

FreshRSS and Dex share one host name. Dex answers under `/dex`.

## Documentation

- [Admin guide](docs/admin-guide.md): install, configure, groups, administrators, mobile apps,
  email, backup and restore, troubleshooting.
- [User guide](docs/user-guide.md): for the people who read their feeds. Sign in, add feeds,
  read full articles, mobile apps.
- [Architecture](docs/architecture.md): containers, units, sign-in flow, group refresh,
  configuration files, backup, actions.

To get full articles without a CSS selector for each feed, install the af_readability extension
by hand: see [Full articles with af_readability](docs/admin-guide.md#full-articles-with-af_readability).

## Quick start

```sh
add-module ghcr.io/stephdl/freshrss:latest 1
```

The articles can go on an additional disk of the node, chosen at install: see the
[Admin guide](docs/admin-guide.md#additional-disk).

The command prints the instance name, for example `freshrss1`. Create a DNS record for the host
name first, then fill in the Settings page, or:

```sh
api-cli run module/freshrss1/configure-module --data '{"host": "rss.example.org", "lets_encrypt": true, "user_domain": "example.org", "access_group": "", "admin_group": "rss-admins", "api_enabled": true, "refresh_minutes": 30}'
```

The FreshRSS account of a user is created at the first sign-in. Its name is the login name in
the user domain.

## Known limits

- A group change takes up to 5 minutes to apply. A timer reads the groups again every 5
  minutes.
- FreshRSS accepts only letters, digits and `_ . @ -` in an account name, up to 39 characters.
  A login name with other characters cannot get a FreshRSS account.
- Dex needs the `displayName` attribute. The built-in `Administrator` account of a Samba domain
  has none and cannot sign in. Use a regular account.
- Apps cannot use the domain sign-in. Each user sets an API password in FreshRSS.
- The Dex sessions are not in the backup. People sign in again after a restore.

## Testing

The Robot Framework tests in [tests/](tests/) run in CI on a fresh NS8 node with an OpenLDAP
user domain. They cover the install, the sign-in, the access and admin groups, a client that
forges the user header, the mobile API, backup and restore, then the removal. Active Directory
and Let's Encrypt are not covered in CI.

Run the suite against your own node with:

```sh
./test-module.sh <NODE_ADDR> ghcr.io/stephdl/freshrss:latest
```

The unit tests of `freshrss-apply-config` need only podman. They run on Python 3.11 and 3.13,
the versions of the NS8 core, and CI runs them before it builds the images:

```sh
tests/unit/run.sh
```

## Translations

The UI is translated into English, French, Italian, German, Spanish, Portuguese, Brazilian
Portuguese and Basque, in `ui/public/i18n/<lang>/translation.json`. This README and the pages
of `docs/` are translated into French, Spanish, Italian and German, in `README.<lang>.md` and
`docs/<lang>/`.
