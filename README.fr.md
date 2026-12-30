# ns8-freshrss

[English](README.md) · **Français** · [Español](README.es.md) · [Italiano](README.it.md) · [Deutsch](README.de.md)

[FreshRSS](https://freshrss.org) pour [NethServer 8](https://github.com/NethServer/ns8-core).
FreshRSS est un lecteur de flux RSS et Atom auto-hébergé. Les applications mobiles et de bureau
se connectent via les API Google Reader et Fever.

Les utilisateurs se connectent avec leur compte du domaine utilisateur NS8, OpenLDAP ou Active
Directory. FreshRSS n'a pas de mot de passe local : le module exécute [Dex](https://dexidp.io),
un fournisseur OpenID Connect relié au domaine utilisateur, et FreshRSS lui fait confiance.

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

FreshRSS et Dex partagent un même nom d'hôte. Dex répond sous `/dex`.

## Documentation

- [Guide de l'administrateur](docs/fr/admin-guide.md) : installation, configuration, groupes,
  administrateurs, applications mobiles, email, sauvegarde et restauration, dépannage.
- [Guide de l'utilisateur](docs/fr/user-guide.md) : pour les personnes qui lisent leurs flux.
  Se connecter, ajouter des flux, lire les articles complets, applications mobiles.
- [Architecture](docs/fr/architecture.md) : conteneurs, unités, processus de connexion,
  rafraîchissement des groupes, fichiers de configuration, sauvegarde, actions.

Pour obtenir les articles complets sans sélecteur CSS pour chaque flux, installez
manuellement l'extension af_readability : voir
[Articles complets avec af_readability](docs/fr/admin-guide.md#articles-complets-avec-af_readability).

## Démarrage rapide

```sh
add-module ghcr.io/stephdl/freshrss:latest 1
```

Les articles peuvent être placés sur un disque supplémentaire du nœud, choisi à
l'installation : voir le [Guide de l'administrateur](docs/fr/admin-guide.md#disque-supplémentaire).

La commande affiche le nom de l'instance, par exemple `freshrss1`. Créez d'abord un
enregistrement DNS pour le nom d'hôte, puis remplissez la page Paramètres, ou exécutez :

```sh
api-cli run module/freshrss1/configure-module --data '{"host": "rss.example.org", "lets_encrypt": true, "user_domain": "example.org", "access_group": "", "admin_group": "rss-admins", "api_enabled": true, "refresh_minutes": 30}'
```

Le compte FreshRSS d'un utilisateur est créé à sa première connexion. Son nom est
l'identifiant de connexion dans le domaine utilisateur.

## Limites connues

- Un changement de groupe prend jusqu'à 5 minutes pour s'appliquer. Une minuterie relit les
  groupes toutes les 5 minutes.
- FreshRSS n'accepte que les lettres, les chiffres et `_ . @ -` dans un nom de compte, jusqu'à
  39 caractères. Un identifiant contenant d'autres caractères ne peut pas obtenir de compte
  FreshRSS.
- Dex a besoin de l'attribut `displayName`. Le compte intégré `Administrator` d'un domaine
  Samba n'en a pas et ne peut pas se connecter. Utilisez un compte ordinaire.
- Les applications ne peuvent pas utiliser la connexion du domaine. Chaque utilisateur définit
  un mot de passe API dans FreshRSS.
- Les sessions Dex ne sont pas dans la sauvegarde. Les utilisateurs doivent se reconnecter
  après une restauration.

## Tests

Les tests Robot Framework de [tests/](tests/) s'exécutent dans la CI sur un nœud NS8 vierge
avec un domaine utilisateur OpenLDAP. Ils couvrent l'installation, la connexion, les groupes
d'accès et d'administration, un client qui falsifie l'en-tête utilisateur, l'API mobile, la
sauvegarde et la restauration, puis la suppression. Active Directory et Let's Encrypt ne sont
pas couverts dans la CI.

Lancez la suite de tests sur votre propre nœud avec :

```sh
./test-module.sh <NODE_ADDR> ghcr.io/stephdl/freshrss:latest
```

Les tests unitaires de `freshrss-apply-config` ne nécessitent que podman. Ils s'exécutent avec
Python 3.11 et 3.13, les versions du core NS8, et la CI les lance avant de construire les
images :

```sh
tests/unit/run.sh
```

## Traductions

L'interface est traduite en anglais, français, italien, allemand, espagnol, portugais,
portugais du Brésil et basque, dans `ui/public/i18n/<lang>/translation.json`. Ce README et les
pages de `docs/` sont traduits en français, espagnol, italien et allemand, dans
`README.<lang>.md` et `docs/<lang>/`.
