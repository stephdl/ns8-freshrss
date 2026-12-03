# Admin guide

This guide is for the NS8 administrator who installs and runs FreshRSS.

## Install

```sh
add-module ghcr.io/stephdl/freshrss:latest 1
```

The module needs a user domain on the cluster, OpenLDAP or Samba. Create one first in
**Domains and users**.

### Additional disk

The articles can live on an additional disk of the node. When the node has one, the install
dialog lets you choose a disk for the `mysql-data` volume. It holds the MariaDB database: the
feeds and the articles of every user. It grows with the number of feeds and the article
retention.

From the command line, give the mount point of the disk:

```sh
api-cli run cluster/add-module --data '{"image":"ghcr.io/stephdl/freshrss:latest","node":1,"volumes":{"mysql-data":"/srv/pool0"}}'
```

The choice is made when the instance is created. To move an instance to another disk, move it
in the software center and pick the disk.

## Before the first configuration

FreshRSS needs one host name that points to the node, for example `rss.example.org`. Dex uses
the same host name, under `/dex`.

Create the DNS record before you save with Let's Encrypt. A failed request is cached as
`NXDOMAIN` by public resolvers for up to 30 minutes. Let's Encrypt also blocks a host name for
an hour after 5 failed requests.

Without Let's Encrypt, Traefik serves a self-signed certificate. FreshRSS then skips the
certificate check when it talks to Dex, so the sign-in still works. The browser shows a
warning.

## Settings

| Field | Meaning |
| --- | --- |
| Host name | The address people open. Dex answers on the same host, under `/dex`. |
| Let's Encrypt | Request a certificate for the host name. |
| User domain | The NS8 user domain people sign in with. Required. |
| Access group | Only members of this group can sign in. Empty means every user of the domain. |
| Administrators group | Members of this group are FreshRSS administrators. Empty means no administrator. |
| Feed refresh | Minutes between two refreshes of the feeds: 15, 30 or 60. |
| Mobile apps | Allow apps through the Google Reader and Fever APIs. |

The same fields from the command line:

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

Every field is required. Read the current values with:

```sh
api-cli run module/freshrss1/get-configuration
```

Validation errors:

- `domain_already_used_in_traefik`: another route already uses this host name.
- `user_domain_not_found`: the user domain does not exist on the cluster.

## Users and groups

The FreshRSS account of a user is created at the first sign-in. Its name is the login name in
the user domain: `uid` on OpenLDAP, `sAMAccountName` on Active Directory.

FreshRSS accepts only letters, digits and `_ . @ -` in an account name, up to 39 characters,
and the first character cannot be `.`, `@` or `-`. A login name outside these rules cannot get
a FreshRSS account.

A timer reads the groups every 5 minutes and applies them to Dex and to FreshRSS. A change in a
group takes up to 5 minutes to apply.

- On Active Directory, members of nested groups count. On OpenLDAP, only the direct members of
  the group count.
- A missing or empty access group lets nobody in.
- A user who leaves the access group, or the user domain, is disabled in FreshRSS at the next
  refresh. The open session and the mobile apps stop working. The account and its feeds are
  kept, and come back with the user.
- When the user domain is removed from the cluster, nobody can sign in and every account is
  disabled. The data stays.
- When the user domain cannot be reached, nothing changes. The last known members are kept,
  for access and for administrators.

### Administrators

Members of the administrators group manage the FreshRSS users and the system settings in
FreshRSS.

- A user added to the group gets the admin rights at the next refresh. A new member who signs
  in for the first time waits for the next refresh too.
- A user removed from the group loses the admin rights at the next refresh.
- A missing administrators group keeps the current administrators. It is often a typo or a
  renamed group.
- Without an administrators group, nobody is administrator. People still read their own feeds.

Do not change the admin rights inside FreshRSS: the next refresh puts back the ones of the
group.

## Mobile apps

Apps like NetNewsWire, Reeder or ReadYou cannot use the domain sign-in. Turn on **Mobile apps**
in Settings. Then each user opens **Settings**, then **Profile** in FreshRSS, and sets an API
password. The apps use the login name and this API password with one of these addresses:

- Google Reader API: `https://<host>/api/greader.php`
- Fever API: `https://<host>/api/fever.php`

A disabled user loses the API access at the next refresh, like the web session.

## Email

FreshRSS sends email through the cluster email relay when it is enabled, from
`noreply@<host>`. The settings follow the relay, there is no field in the module. Configure the
relay in **Settings**, **Email notifications**.

FreshRSS uses email only to validate an address, and this check is turned off. In practice it
sends nothing.

The email of a FreshRSS user comes from the email of the account in the user domain. Set it in
**Domains and users**. The module copies it every 5 minutes and at each configuration change. A
user without a valid email in the domain keeps the address already in FreshRSS. The module never
clears an address, even when the email is removed from the domain.

## Backup, restore, clone and move

The backup holds:

- a dump of the MariaDB database, made before each backup. The module does it even when it is
  stopped.
- the `freshrss-data` volume: `config.php`, the user settings and the favicons.
- the `freshrss-extensions` volume.
- the database passwords and the OpenID Connect secrets.

The Dex sessions and signing keys are not saved. People sign in again after a restore.

### Restore

A restore keeps the settings, with Let's Encrypt turned off. Turn it on again in Settings once
the DNS points to the node.

When the user domain does not exist on the target cluster, the instance stays stopped. Choose a
user domain in Settings to start it.

A restore that replaces the source instance removes it from the backup plans. Add the new
instance to a backup plan.

### Clone and move

A clone keeps the host name of its source and has no web route, because a host name cannot be
routed twice. Set a new host name in Settings. Let's Encrypt is off on the clone.

A move is a clone that replaces the source. It keeps the host name and the settings, with Let's
Encrypt turned off.

## Extensions

The `freshrss-extensions` volume holds the FreshRSS extensions and is in the backup. To add
one, copy its folder into the container, then enable it in FreshRSS as an administrator:

```sh
runagent -m freshrss1 podman cp ./xExtension-Example freshrss-app:/var/www/FreshRSS/extensions/
```

### Full articles with af_readability

[af_readability](https://github.com/Niehztog/freshrss-af-readability) fetches the full text of
an article from its website, with no CSS selector to write. It finds the main text the way the
reader view of Firefox does. It needs no other service.

The module does not ship it: the repository has no license, so the image cannot include it.
FreshRSS cannot upload an extension from its web interface. Install it by hand on the node.

The project has no tags and no releases. Pin a commit. Take the last one from the
[commit list](https://github.com/Niehztog/freshrss-af-readability/commits/master), then run as
root on the node:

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

Then enable it in FreshRSS. You must be a FreshRSS administrator, a member of the admin group
set in the module Settings:

1. Open **Settings**, then **Extensions**, and turn on **Af_Readability**.
2. Click its gear and check the feeds or categories to process. Leave out feeds of short
   posts, such as Mastodon toots or forum messages.
3. Save.

Only new articles get the full text. To process the articles already there, open the feed
settings, click **Delete all articles**, then **Update feeds**. Read state and favorites of
that feed are lost.

#### Update af_readability

Run the same commands with the new commit. They replace the folder, so files removed upstream
do not stay behind. The list of feeds checked by each user is kept: it is stored in the user
settings, not in the extension folder.

Read the installed version:

```sh
runagent -m freshrss1 podman exec freshrss-app \
  cat /var/www/FreshRSS/extensions/af_readability/metadata.json
```

To hear about new versions, subscribe in FreshRSS to the commit feed of the project:

```
https://github.com/Niehztog/freshrss-af-readability/commits/master.atom
```

The **Extensions** page also lists the version of the official catalog next to the installed
one.

## Uninstall

```sh
remove-module --no-preserve freshrss1
```

This deletes the feeds, the articles and the settings of every user.

## Troubleshooting

Read the logs of the instance:

```sh
api-server-logs logs -e module -n freshrss1
```

Check the services:

```sh
runagent -m freshrss1 systemctl --user status freshrss.service mariadb-app.service dex-app.service freshrss-app.service
runagent -m freshrss1 systemctl --user list-timers freshrss-ldap-group.timer
```

Apply the groups now, without waiting for the timer:

```sh
runagent -m freshrss1 freshrss-apply-config
```

Common cases:

- Dex refuses a correct password: the user is not in the access group, or the group refresh
  has not run yet. Wait 5 minutes or apply the groups now.
- The sign-in page of Dex does not load: check that the `freshrss1-dex` route exists in Traefik
  and that `dex-app.service` runs.
- An administrator has lost the admin rights: check the administrators group in the user
  domain. FreshRSS follows it at every refresh.
