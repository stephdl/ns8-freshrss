# Guide de l'utilisateur

[English](../user-guide.md) · **Français** · [Español](../es/user-guide.md) · [Italiano](../it/user-guide.md) · [Deutsch](../de/user-guide.md)

Ce guide s'adresse aux personnes qui lisent leurs flux dans FreshRSS. Votre administrateur vous
donne son adresse.

FreshRSS rassemble les actualités des sites que vous suivez, au moyen de leur flux RSS ou Atom.
Vous lisez tout au même endroit, dans le navigateur ou dans une application.

## Se connecter

Ouvrez l'adresse que votre administrateur vous a donnée. Vous arrivez sur la page de connexion
de votre entreprise. Utilisez votre compte d'entreprise et votre mot de passe habituels.

FreshRSS n'a pas de mot de passe propre pour le navigateur. Quand le mot de passe de votre
entreprise change, rien ne change dans FreshRSS : vos flux restent en place.

Votre compte est créé à la première connexion. Après 8 heures sans activité, vous devez vous
reconnecter. Après 7 jours, vous devez vous reconnecter dans tous les cas.

Si la page de connexion refuse un mot de passe correct, il est possible que votre compte ne
soit pas autorisé. Demandez à votre administrateur. Un nouvel accès peut prendre jusqu'à 5
minutes pour fonctionner.

## Ajouter un flux

Cliquez sur **Gestion des abonnements**, puis sur **Ajouter un flux/une catégorie**. Collez
l'adresse du site ou celle de son flux. FreshRSS trouve le flux sur la plupart des sites.

Regroupez vos flux dans des catégories. Une catégorie affiche ensemble les articles de tous ses
flux.

FreshRSS recherche de nouveaux articles dans vos flux à l'intervalle défini par votre
administrateur : toutes les 15, 30 ou 60 minutes.

## Lire l'article complet

Certains sites ne mettent que le début de l'article dans leur flux. Vous pouvez demander à
FreshRSS de récupérer le texte complet sur le site :

1. Ouvrez **Gestion des abonnements** et cliquez sur la roue dentée du flux.
2. Ouvrez **Avancé**.
3. Dans **Sélecteur CSS des articles sur le site d’origine**, saisissez le sélecteur CSS du
   texte de l'article sur ce site. Le bouton d'aperçu à côté du champ montre le résultat.
4. Enregistrez.

Le sélecteur est différent pour chaque site. Votre navigateur vous le montre : faites un clic
droit sur le texte de l'article, choisissez **Inspecter**, et cherchez le bloc qui contient
tout le texte.

Votre administrateur FreshRSS peut aussi installer et activer l'extension
**Af_Readability**. Elle récupère le texte complet sans sélecteur. Demandez-lui de l'activer
pour le flux.

Les nouveaux articles arrivent alors en entier. Pour les articles déjà reçus, ouvrez les
paramètres du flux et rechargez le flux.

## Applications mobiles et de bureau

Les applications comme NetNewsWire, Reeder ou ReadYou ne peuvent pas utiliser la page de
connexion de l'entreprise. Elles utilisent à la place un mot de passe API :

1. Dans FreshRSS, ouvrez **Configuration**, puis **Profil**.
2. Définissez un **Mot de passe API** et enregistrez.
3. Dans l'application, choisissez FreshRSS ou Google Reader API. Indiquez l'adresse
   ci-dessous, votre identifiant et le mot de passe API.

- Google Reader API : `https://<address>/api/greader.php`
- Fever API : `https://<address>/api/fever.php`

Si le profil n'a pas de champ pour le mot de passe API, votre administrateur a désactivé les
applications.

Quand votre accès à FreshRSS est retiré, les applications cessent aussi de fonctionner.

## Confidentialité

Vos flux et les articles que vous lisez sont stockés sur le serveur de votre entreprise. Les
administrateurs de FreshRSS peuvent voir la liste des utilisateurs. Chaque utilisateur ne voit
que ses propres flux.
