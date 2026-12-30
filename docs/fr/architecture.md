# Architecture

[English](../architecture.md) · **Français** · [Español](../es/architecture.md) · [Italiano](../it/architecture.md) · [Deutsch](../de/architecture.md)

Cette page s'adresse aux développeurs et aux administrateurs qui déboguent le module.

## Réseau

Le module est rootless et demande deux ports TCP. Traefik route le nom d'hôte vers eux :

| Route | Cible | Chemin |
| --- | --- | --- |
| `freshrss1` | FreshRSS, premier port | `/` |
| `freshrss1-dex` | Dex, second port | `/dex`, préfixe conservé |

Les ports écoutent uniquement sur `127.0.0.1`. Le pod utilise pasta avec `--map-gw` : depuis
l'intérieur du pod, `10.0.2.2` mène à la boucle locale du nœud, où écoutent ldapproxy, le
relais email et Traefik. Le pod associe `accountprovider` et le nom d'hôte à `10.0.2.2`.
FreshRSS appelle Dex par son URL publique. Le nom d'hôte doit donc atteindre Traefik.

## Composants

| Conteneur | Image | Rôle |
| --- | --- | --- |
| `mariadb-app` | `docker.io/mariadb` | Base de données de FreshRSS |
| `dex-app` | `ghcr.io/dexidp/dex` | Fournisseur OpenID Connect, connecteur LDAP |
| `freshrss-app` | `docker.io/freshrss/freshrss` | FreshRSS derrière Apache et `mod_auth_openidc` |

### Unités systemd

| Unité | Rôle |
| --- | --- |
| `freshrss.service` | Le pod. Requiert les trois conteneurs. |
| `mariadb-app.service` | Attend que MariaDB réponde avant le démarrage de FreshRSS. |
| `dex-app.service` | Dex. |
| `freshrss-app.service` | FreshRSS. Le premier démarrage installe la base de données, jusqu'à 300 secondes. |
| `freshrss-ldap-group.timer` | Lance `freshrss-ldap-group.service` toutes les 5 minutes. |
| `freshrss-ldap-group.service` | Lance `freshrss-apply-config` pour appliquer les groupes. |

### Volumes

| Volume | Contenu | Sauvegarde |
| --- | --- | --- |
| `mysql-data` | La base de données : flux et articles. Peut être placé sur un disque supplémentaire. | Au moyen d'un export |
| `freshrss-data` | `config.php`, réglages des utilisateurs, favicons | Oui |
| `freshrss-extensions` | Extensions de FreshRSS | Oui |
| `dex-data` | Sessions Dex et clés de signature | Non |

## Connexion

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

1. FreshRSS fonctionne avec `http_auth`. `mod_auth_openidc` connecte l'utilisateur via Dex et
   transmet à FreshRSS la revendication `preferred_username` comme identifiant de connexion.
2. Dex lit l'utilisateur dans le domaine utilisateur. L'attribut de connexion est `uid` sur
   OpenLDAP et `sAMAccountName` sur Active Directory. C'est aussi l'identifiant d'utilisateur
   Dex : FreshRSS indexe ses comptes sur l'identifiant de connexion.
3. Apache supprime les en-têtes `Remote-User` et `X-WebAuth-User` envoyés par le client. Seul
   `mod_auth_openidc` définit l'utilisateur.
4. Sans Let's Encrypt, `mod_auth_openidc` ignore la vérification du certificat de Dex, qui a un
   certificat auto-signé.
5. La session web dure 8 heures sans activité et 7 jours au maximum.

Les applications utilisent les API Google Reader et Fever avec un mot de passe API stocké par
FreshRSS. Elles ne passent pas par Dex.

## Rafraîchissement des groupes

`freshrss-apply-config` écrit la configuration et applique les groupes. Il s'exécute depuis
`configure-module`, depuis la mise à jour, depuis les événements et depuis la minuterie. Un
verrou empêche deux exécutions simultanées.

1. Il lit les membres du groupe d'accès. Sur Active Directory, une règle de correspondance en
   chaîne inclut les groupes imbriqués. Sur OpenLDAP, il lit `memberUid` du `posixGroup`.
2. Il écrit dans la configuration de Dex un filtre LDAP contenant les identifiants autorisés.
   Un groupe absent ou vide donne un filtre qui ne correspond à personne.
3. Il lit les membres du groupe des administrateurs.
4. Il définit `enabled` et `is_admin` sur chaque utilisateur FreshRSS au moyen de
   `apply-settings.php`, exécuté avec le PHP du conteneur FreshRSS.

Quand l'annuaire ne peut pas être lu, le dernier filtre d'accès et les derniers
administrateurs connus sont conservés. Quand le domaine utilisateur n'est pas dans le cluster,
Dex reçoit un connecteur qui n'atteint aucun annuaire et un filtre qui ne correspond à
personne, et tous les utilisateurs sont désactivés.

`freshrss-domain-changed` traite `user-domain-changed` et `service-ldap-changed`. Un domaine
interne qui revient n'envoie que le second. Le script lie le domaine, car le core refuse de
lier un domaine absent, attend que le proxy LDAP lui attribue un port, puis lance
`freshrss-apply-config`. Il ne lie le domaine que si nécessaire : une liaison fait renvoyer
`service-ldap-changed` par les fournisseurs de comptes.

FreshRSS a besoin d'un utilisateur par défaut, qui est son premier administrateur. Le module le
définit sur le premier membre du groupe des administrateurs, ou sur la valeur de remplacement
`_ns8_no_admin` quand le groupe est vide.

## Fichiers de configuration

Tous les chemins sont relatifs au répertoire d'état de l'instance.

| Fichier | Écrit par | Contenu |
| --- | --- | --- |
| `environment` | `configure-module` | Nom d'hôte, domaine utilisateur, groupes, API, intervalle de rafraîchissement |
| `secrets/oidc.env` | `create-module` | Secret client OIDC et clé de chiffrement de session. Jamais régénéré. |
| `secrets/mariadb.env` | `create-module` | Mots de passe root et FreshRSS de la base de données. Jamais régénéré. |
| `secrets/dex.env` | `freshrss-apply-config` | Secret client et mot de passe de liaison LDAP pour Dex |
| `secrets/freshrss.env` | `freshrss-apply-config` | Environnement du conteneur FreshRSS |
| `dex/config.yaml` | `freshrss-apply-config` | Configuration de Dex |
| `dex/access-clause` | `freshrss-apply-config` | Dernier groupe d'accès et son filtre LDAP |
| `freshrss/admins` | `freshrss-apply-config` | Derniers administrateurs connus |
| `freshrss/ns8.conf` | `freshrss-apply-config` | Réglages Apache pour les en-têtes et la vérification TLS |

`secrets/freshrss.env` contient `FRESHRSS_INSTALL`, lu uniquement au premier démarrage. Les
changements ultérieurs passent par `apply-settings.php` : URL de base, API, utilisateur par
défaut, relais email, indicateurs des utilisateurs.

## État de Let's Encrypt

`configure-module` définit les routes avant d'enregistrer le moindre paramètre : un certificat
refusé arrête l'enregistrement, et l'instance conserve son nom d'hôte et ses routes.
`get-configuration` indique Let's Encrypt comme activé uniquement quand l'environnement le
demande et que les deux routes l'ont. Une restauration et un clonage le désactivent.

## Sauvegarde et restauration

`state-include.conf` liste `state/freshrss.sql`, `secrets/mariadb.env`, `secrets/oidc.env`,
ainsi que les volumes `freshrss-data` et `freshrss-extensions`.

- `module-dump-state` exporte la base de données avant la sauvegarde. Quand le module est
  arrêté, il démarre sur le volume un serveur MariaDB privé, sans réseau, uniquement pour
  l'export. Un module qui n'a jamais démarré n'a pas d'export.
- `module-cleanup-state` supprime l'export après la sauvegarde.
- `restore-module/06copyenv` copie les paramètres et désactive Let's Encrypt.
- `restore-module/40restore_database` charge l'export dans `mysql-data` avec le point d'entrée
  MariaDB. Les mots de passe restaurés correspondent à `config.php` dans `freshrss-data`.
- `restore-module/50configure` et `clone-module/50configure` lancent `configure-module` avec
  les paramètres de la source. La requête vient de `freshrss_copy.py`, toujours avec Let's
  Encrypt désactivé.

`configure-module` accepte sans vérification l'hôte et le domaine utilisateur déjà
enregistrés : une copie peut partager l'hôte de sa source, et son domaine peut être absent. Un
nouvel hôte utilisé ailleurs, ou un nouveau domaine absent du cluster, est refusé.

## Actions

| Action | Rôle |
| --- | --- |
| `create-module` | Crée les secrets une seule fois. |
| `configure-module` | Valide, enregistre l'environnement, définit les routes, lie le domaine utilisateur, écrit la configuration, démarre les services. |
| `get-configuration` | Renvoie les paramètres, les domaines utilisateur, l'état des routes et l'état du relais email. |
| `restore-module` | Restaure les paramètres et la base de données, puis configure. |
| `clone-module` | Configure avec les paramètres de la source, pour un clonage et pour un déplacement. |
| `destroy-module` | Libère le domaine utilisateur. |

`update-module.d/20restart` écrit la configuration, redémarre les services et applique de
nouveau les paramètres.

## Versions

Les images sont épinglées dans [build-images.sh](../../build-images.sh) et mises à jour par
Renovate :

- FreshRSS `1.31.1`
- MariaDB `12.3.4`
- Dex `v2.46.1`
