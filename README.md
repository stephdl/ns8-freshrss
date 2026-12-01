# ns8-freshrss

[FreshRSS](https://freshrss.org) for NethServer 8: a self-hosted RSS and Atom feed reader.

People sign in with their account of an NS8 user domain (OpenLDAP or Active Directory). There is no local password: the module runs [Dex](https://dexidp.io), an OpenID Connect provider wired to the user domain, and FreshRSS trusts it.

## Install

    add-module ghcr.io/stephdl/freshrss:latest 1

The output gives the instance name, for example `freshrss1`.

## Configure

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

- `host`: host name of FreshRSS. Dex answers on the same host, under `/dex`.
- `lets_encrypt`: request a Let's Encrypt certificate.
- `user_domain`: the NS8 user domain people sign in with. Required.
- `access_group`: only members of this group can sign in. Empty means every user of the domain.
- `admin_group`: members of this group are FreshRSS administrators. Empty means no administrator.
- `api_enabled`: allow mobile and desktop apps through the Google Reader and Fever APIs.
- `refresh_minutes`: minutes between two refreshes of the feeds: 15, 30 or 60.

Validation errors: `domain_already_used_in_traefik`, `user_domain_not_found`.

The FreshRSS account is created at the first sign-in. Its name is the login name in the user domain.

## Groups

OpenLDAP has no `memberOf`, so the module reads the members of the groups and writes them in the Dex configuration and in FreshRSS. A timer does it again every 5 minutes: a change in a group takes up to 5 minutes to apply.

- A missing or empty access group lets nobody in.
- A user who leaves the access group, or the user domain, is disabled in FreshRSS at the next refresh: the open session and the mobile apps stop working. The account and its feeds are kept, and come back with the user.
- A user removed from the admin group loses the admin rights. A user added to it gets them at the next refresh. A new member who signs in for the first time waits for the next refresh too.
- A missing admin group keeps the current administrators: it is often a typo or a renamed group.
- When the user domain cannot be reached, nothing changes: the last known members are kept, for access and for administrators.

## Mobile apps

Apps cannot use the domain sign-in. Each user opens Settings, then Profile, in FreshRSS and sets an API password. The apps use the login name and this API password, with the Google Reader API at `https://<host>/api/greader.php` or the Fever API at `https://<host>/api/fever.php`.

## Email

FreshRSS sends email through the cluster smarthost when it is enabled, from `noreply@<host>`. The settings follow the smarthost, with no field in the module. FreshRSS uses email only to validate an address, which is turned off: in practice it sends nothing.

## Backup and restore

The backup holds the MariaDB dump, the `freshrss-data` and `freshrss-extensions` volumes and the secrets. The Dex sessions and signing keys are not saved: people sign in again after a restore.

A restore or a move keeps the settings. When the user domain does not exist on the target cluster, the instance stays stopped: choose a user domain in Settings.

A clone keeps the host name of its source and has no web route. Set a new host name in Settings.

## Volumes

`mysql-data` can be placed on an additional disk at install time: it holds the articles of every user.

## Uninstall

    remove-module --no-preserve freshrss1

## Testing

Test the module with `test-module.sh`, which runs the Robot Framework tests in `tests/` against a real NS8 node:

    ./test-module.sh <NODE_ADDR> ghcr.io/stephdl/freshrss:latest

## UI translation

Translated with [Weblate](https://hosted.weblate.org/projects/ns8/).
