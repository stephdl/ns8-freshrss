# Guide de l'administrateur

[English](../admin-guide.md) · **Français** · [Español](../es/admin-guide.md) · [Italiano](../it/admin-guide.md) · [Deutsch](../de/admin-guide.md)

Ce guide s'adresse à l'administrateur NS8 qui installe et exploite FreshRSS.

## Installation

```sh
add-module ghcr.io/stephdl/freshrss:latest 1
```

Le module nécessite un domaine utilisateur sur le cluster, OpenLDAP ou Samba. Créez-en d'abord
un dans **Domains and users** (Domaines et utilisateurs).

### Disque supplémentaire

Les articles peuvent résider sur un disque supplémentaire du nœud. Quand le nœud en a un, la
fenêtre d'installation permet de choisir un disque pour le volume `mysql-data`. Ce volume
contient la base de données MariaDB : les flux et les articles de tous les utilisateurs. Il
grossit avec le nombre de flux et la durée de conservation des articles.

En ligne de commande, indiquez le point de montage du disque :

```sh
api-cli run cluster/add-module --data '{"image":"ghcr.io/stephdl/freshrss:latest","node":1,"volumes":{"mysql-data":"/srv/pool0"}}'
```

Le choix se fait à la création de l'instance. Pour passer une instance sur un autre disque,
déplacez-la depuis le Software center (centre logiciel) et choisissez le disque.

## Avant la première configuration

FreshRSS a besoin d'un nom d'hôte qui pointe vers le nœud, par exemple `rss.example.org`. Dex
utilise le même nom d'hôte, sous `/dex`.

Créez l'enregistrement DNS avant d'enregistrer avec Let's Encrypt. Une requête en échec est
gardée en cache comme `NXDOMAIN` par les résolveurs publics pendant 30 minutes au maximum.
Let's Encrypt bloque aussi un nom d'hôte pendant une heure après 5 demandes en échec. Quand le
certificat est refusé, rien n'est enregistré : l'instance conserve son nom d'hôte et ses
paramètres actuels.

Sans Let's Encrypt, Traefik fournit un certificat auto-signé. FreshRSS ignore alors la
vérification du certificat quand il dialogue avec Dex. La connexion fonctionne donc quand même.
Le navigateur affiche un avertissement.

## Paramètres

| Champ | Signification |
| --- | --- |
| Nom d'hôte | L'adresse que les utilisateurs ouvrent. Dex répond sur le même hôte, sous `/dex`. |
| Let's Encrypt | Demander un certificat pour le nom d'hôte. |
| Domaine utilisateur | Le domaine utilisateur NS8 avec lequel les utilisateurs se connectent. Obligatoire. |
| Groupe d'accès | Seuls les membres de ce groupe peuvent se connecter. Vide signifie tous les utilisateurs du domaine. |
| Groupe des administrateurs | Les membres de ce groupe sont administrateurs de FreshRSS. Vide signifie aucun administrateur. |
| Rafraîchissement des flux | Nombre de minutes entre deux rafraîchissements des flux : 15, 30 ou 60. |
| Applications mobiles | Autoriser les applications via les API Google Reader et Fever. |

Les mêmes champs en ligne de commande :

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

Tous les champs sont obligatoires. Lisez les valeurs actuelles avec :

```sh
api-cli run module/freshrss1/get-configuration
```

Erreurs de validation :

- `domain_already_used_in_traefik` : une autre route utilise déjà ce nouveau nom d'hôte.
- `user_domain_not_found` : ce nouveau domaine utilisateur n'existe pas sur le cluster.

Le nom d'hôte et le domaine utilisateur déjà enregistrés dans l'instance sont toujours
acceptés.

## Utilisateurs et groupes

Le compte FreshRSS d'un utilisateur est créé à sa première connexion. Son nom est
l'identifiant de connexion dans le domaine utilisateur : `uid` sur OpenLDAP, `sAMAccountName`
sur Active Directory.

FreshRSS n'accepte que les lettres, les chiffres et `_ . @ -` dans un nom de compte, jusqu'à
39 caractères, et le premier caractère ne peut pas être `.`, `@` ou `-`. Un identifiant qui ne
respecte pas ces règles ne peut pas obtenir de compte FreshRSS.

Une minuterie relit les groupes toutes les 5 minutes et les applique à Dex et à FreshRSS. Un
changement dans un groupe prend jusqu'à 5 minutes pour s'appliquer.

- Sur Active Directory, les membres des groupes imbriqués comptent. Sur OpenLDAP, seuls les
  membres directs du groupe comptent.
- Un groupe d'accès absent ou vide ne laisse entrer personne.
- Un utilisateur qui quitte le groupe d'accès, ou le domaine utilisateur, est désactivé dans
  FreshRSS au rafraîchissement suivant. La session ouverte et les applications mobiles cessent
  de fonctionner. Le compte et ses flux sont conservés, et reviennent avec l'utilisateur.
- Quand le domaine utilisateur est retiré du cluster, personne ne peut se connecter et tous les
  comptes sont désactivés. Les données et les paramètres restent. Quand le domaine revient, les
  utilisateurs se reconnectent sans rien avoir à faire.
- Quand le domaine utilisateur est injoignable, rien ne change. Les derniers membres connus
  sont conservés, pour l'accès comme pour les administrateurs.

### Administrateurs

Les membres du groupe des administrateurs gèrent les utilisateurs FreshRSS et les paramètres
système dans FreshRSS.

- Un utilisateur ajouté au groupe obtient les droits d'administration au rafraîchissement
  suivant. Un nouveau membre qui se connecte pour la première fois attend lui aussi le
  rafraîchissement suivant.
- Un utilisateur retiré du groupe perd les droits d'administration au rafraîchissement suivant.
- Un groupe des administrateurs absent conserve les administrateurs actuels. Il s'agit souvent
  d'une faute de frappe ou d'un groupe renommé.
- Sans groupe des administrateurs, personne n'est administrateur. Les utilisateurs lisent
  toujours leurs propres flux.

Ne modifiez pas les droits d'administration dans FreshRSS : le rafraîchissement suivant remet
ceux du groupe.

## Applications mobiles

Les applications comme NetNewsWire, Reeder ou ReadYou ne peuvent pas utiliser la connexion du
domaine. Activez **Applications mobiles** dans Paramètres. Ensuite, chaque utilisateur ouvre
**Configuration**, puis **Profil** dans FreshRSS, et définit un mot de passe API. Les
applications utilisent l'identifiant et ce mot de passe API avec l'une de ces adresses :

- Google Reader API : `https://<host>/api/greader.php`
- Fever API : `https://<host>/api/fever.php`

Un utilisateur désactivé perd l'accès API au rafraîchissement suivant, comme la session web.

## Email

FreshRSS envoie les emails par le relais email du cluster quand celui-ci est activé, depuis
`noreply@<host>`. Les réglages suivent le relais. Il n'y a aucun champ dans le module.
Configurez le relais dans **Settings** (Paramètres), **Email notifications** (Notifications par
email).

FreshRSS n'utilise l'email que pour valider une adresse, et cette vérification est désactivée.
En pratique, il n'envoie rien.

## Sauvegarde, restauration, clonage et déplacement

La sauvegarde contient :

- un export de la base de données MariaDB, réalisé avant chaque sauvegarde. Le module le fait
  même quand il est arrêté.
- le volume `freshrss-data` : `config.php`, les réglages des utilisateurs et les favicons.
- le volume `freshrss-extensions`.
- les mots de passe de la base de données et les secrets OpenID Connect.

Les sessions Dex et les clés de signature ne sont pas sauvegardées. Les utilisateurs doivent se
reconnecter après une restauration.

Une restauration, un clonage et un déplacement donnent une copie identique : mêmes nom d'hôte,
paramètres et données. Seul Let's Encrypt est désactivé, car le DNS peut encore pointer vers
l'ancien nœud. Réactivez-le dans Paramètres une fois que le DNS pointe vers le nouveau.

Un domaine utilisateur absent du cluster est aussi conservé. Personne ne peut se connecter tant
qu'il n'est pas revenu.

Un clone, ou une restauration à côté d'un original en fonctionnement, partage le nom d'hôte
avec lui, et l'un ou l'autre peut répondre. Supprimez l'un des deux, ou définissez un nouveau
nom d'hôte sur l'un d'eux dans Paramètres.

Une restauration qui remplace l'instance source retire celle-ci des plans de sauvegarde.
Ajoutez la nouvelle instance à un plan de sauvegarde.

## Extensions

Le volume `freshrss-extensions` contient les extensions de FreshRSS et fait partie de la
sauvegarde. Pour en ajouter une, copiez son dossier dans le conteneur, puis activez-la dans
FreshRSS en tant qu'administrateur :

```sh
runagent -m freshrss1 podman cp ./xExtension-Example freshrss-app:/var/www/FreshRSS/extensions/
```

### Articles complets avec af_readability

[af_readability](https://github.com/Niehztog/freshrss-af-readability) récupère le texte complet
d'un article sur son site, sans aucun sélecteur CSS à écrire. Elle trouve le texte principal de
la même manière que le mode lecture de Firefox. Elle n'a besoin d'aucun autre service.

Le module ne la fournit pas : le dépôt n'a pas de licence. L'image ne peut donc pas l'inclure.
FreshRSS ne permet pas d'envoyer une extension depuis son interface web. Installez-la
manuellement sur le nœud.

Le projet n'a ni tags ni releases. Fixez un commit précis. Prenez le dernier dans la
[liste des commits](https://github.com/Niehztog/freshrss-af-readability/commits/master), puis
exécutez en tant que root sur le nœud :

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

Activez-la ensuite dans FreshRSS. Vous devez être administrateur de FreshRSS, c'est-à-dire
membre du groupe des administrateurs défini dans les Paramètres du module :

1. Ouvrez **Configuration**, puis **Extensions**, et activez **Af_Readability**.
2. Cliquez sur sa roue dentée et cochez les flux ou les catégories à traiter. Laissez de côté
   les flux de messages courts, comme les pouets Mastodon ou les messages de forum.
3. Enregistrez.

Seuls les nouveaux articles reçoivent le texte complet. Pour traiter les articles déjà
présents, ouvrez les paramètres du flux, cliquez sur **Supprimer tous les articles**, puis sur
**Actualiser flux**. L'état de lecture et les favoris de ce flux sont perdus.

#### Mettre à jour af_readability

Exécutez les mêmes commandes avec le nouveau commit. Elles remplacent le dossier. Les fichiers
supprimés en amont ne restent donc pas. La liste des flux cochés par chaque utilisateur est
conservée : elle est stockée dans les réglages de l'utilisateur, pas dans le dossier de
l'extension.

Lisez la version installée :

```sh
runagent -m freshrss1 podman exec freshrss-app \
  cat /var/www/FreshRSS/extensions/af_readability/metadata.json
```

Pour être informé des nouvelles versions, abonnez-vous dans FreshRSS au flux des commits du
projet :

```
https://github.com/Niehztog/freshrss-af-readability/commits/master.atom
```

La page **Extensions** affiche aussi la version du catalogue officiel à côté de la version
installée.

## Désinstallation

```sh
remove-module --no-preserve freshrss1
```

Cette commande supprime les flux, les articles et les réglages de tous les utilisateurs.

## Dépannage

Lire les journaux de l'instance :

```sh
api-server-logs logs -e module -n freshrss1
```

Vérifier les services :

```sh
runagent -m freshrss1 systemctl --user status freshrss.service mariadb-app.service dex-app.service freshrss-app.service
runagent -m freshrss1 systemctl --user list-timers freshrss-ldap-group.timer
```

Appliquer les groupes maintenant, sans attendre la minuterie :

```sh
runagent -m freshrss1 freshrss-apply-config
```

Cas courants :

- Dex refuse un mot de passe correct : l'utilisateur n'est pas dans le groupe d'accès, ou le
  rafraîchissement des groupes n'a pas encore eu lieu. Attendez 5 minutes ou appliquez les
  groupes maintenant.
- La page de connexion de Dex ne se charge pas : vérifiez que la route `freshrss1-dex` existe
  dans Traefik et que `dex-app.service` est en cours d'exécution.
- Un administrateur a perdu les droits d'administration : vérifiez le groupe des
  administrateurs dans le domaine utilisateur. FreshRSS le suit à chaque rafraîchissement.
