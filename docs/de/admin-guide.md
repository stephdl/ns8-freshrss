# Administrationshandbuch

[English](../admin-guide.md) · [Français](../fr/admin-guide.md) · [Español](../es/admin-guide.md) · [Italiano](../it/admin-guide.md) · **Deutsch**

Dieses Handbuch ist für den NS8-Administrator, der FreshRSS installiert und betreibt.

## Installation

```sh
add-module ghcr.io/stephdl/freshrss:latest 1
```

Das Modul benötigt eine Benutzerdomäne im Cluster, OpenLDAP oder Samba. Legen Sie zuerst eine
unter **Domänen und Benutzer** an.

### Zusätzliche Festplatte

Die Artikel können auf einer zusätzlichen Festplatte des Knotens liegen. Wenn der Knoten eine
hat, lässt Sie der Installationsdialog eine Festplatte für das Volume `mysql-data` wählen. Es
enthält die MariaDB-Datenbank: die Feeds und die Artikel aller Benutzer. Es wächst mit der
Anzahl der Feeds und der Aufbewahrungsdauer der Artikel.

Auf der Befehlszeile geben Sie den Einhängepunkt der Festplatte an:

```sh
api-cli run cluster/add-module --data '{"image":"ghcr.io/stephdl/freshrss:latest","node":1,"volumes":{"mysql-data":"/srv/pool0"}}'
```

Die Wahl wird beim Erstellen der Instanz getroffen. Um eine Instanz auf eine andere Festplatte
zu verlegen, verschieben Sie sie im SoftwareCenter und wählen Sie die Festplatte aus.

## Vor der ersten Konfiguration

FreshRSS benötigt einen Hostnamen, der auf den Knoten zeigt, zum Beispiel `rss.example.org`.
Dex verwendet denselben Hostnamen, unter `/dex`.

Legen Sie den DNS-Eintrag an, bevor Sie mit Let's Encrypt speichern. Eine fehlgeschlagene
Anfrage wird von öffentlichen Resolvern bis zu 30 Minuten lang als `NXDOMAIN`
zwischengespeichert. Let's Encrypt sperrt einen Hostnamen außerdem für eine Stunde nach 5
fehlgeschlagenen Anforderungen. Wenn das Zertifikat abgelehnt wird, wird nichts gespeichert:
die Instanz behält ihren aktuellen Hostnamen und ihre Einstellungen.

Ohne Let's Encrypt liefert Traefik ein selbstsigniertes Zertifikat aus. FreshRSS überspringt
dann die Zertifikatsprüfung, wenn es mit Dex kommuniziert, sodass die Anmeldung weiterhin
funktioniert. Der Browser zeigt eine Warnung an.

## Einstellungen

| Feld | Bedeutung |
| --- | --- |
| Hostname | Die Adresse, die die Benutzer öffnen. Dex antwortet auf demselben Host, unter `/dex`. |
| Let's Encrypt | Ein Zertifikat für den Hostnamen anfordern. |
| Benutzerdomäne | Die NS8-Benutzerdomäne, mit der sich die Benutzer anmelden. Erforderlich. |
| Zugriffsgruppe | Nur Mitglieder dieser Gruppe können sich anmelden. Leer bedeutet jeden Benutzer der Domäne. |
| Administratorengruppe | Mitglieder dieser Gruppe sind FreshRSS-Administratoren. Leer bedeutet kein Administrator. |
| Feed-Aktualisierung | Minuten zwischen zwei Aktualisierungen der Feeds: 15, 30 oder 60. |
| Mobile Apps | Apps über die Google-Reader- und die Fever-API zulassen. |

Dieselben Felder auf der Befehlszeile:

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

Jedes Feld ist erforderlich. Lesen Sie die aktuellen Werte mit:

```sh
api-cli run module/freshrss1/get-configuration
```

Validierungsfehler:

- `domain_already_used_in_traefik`: eine andere Route verwendet diesen neuen Hostnamen bereits.
- `user_domain_not_found`: diese neue Benutzerdomäne existiert nicht im Cluster.

Der Hostname und die Benutzerdomäne, die bereits in der Instanz gespeichert sind, werden immer
akzeptiert.

## Benutzer und Gruppen

Das FreshRSS-Konto eines Benutzers wird bei der ersten Anmeldung erstellt. Sein Name ist der
Anmeldename in der Benutzerdomäne: `uid` bei OpenLDAP, `sAMAccountName` bei Active Directory.

FreshRSS akzeptiert in einem Kontonamen nur Buchstaben, Ziffern und `_ . @ -`, bis zu 39
Zeichen, und das erste Zeichen darf nicht `.`, `@` oder `-` sein. Ein Anmeldename, der diese
Regeln nicht erfüllt, kann kein FreshRSS-Konto erhalten.

Ein Timer liest die Gruppen alle 5 Minuten und wendet sie auf Dex und auf FreshRSS an. Eine
Änderung in einer Gruppe braucht bis zu 5 Minuten, bis sie wirkt.

- Bei Active Directory zählen die Mitglieder verschachtelter Gruppen. Bei OpenLDAP zählen nur
  die direkten Mitglieder der Gruppe.
- Eine fehlende oder leere Zugriffsgruppe lässt niemanden hinein.
- Ein Benutzer, der die Zugriffsgruppe oder die Benutzerdomäne verlässt, wird bei der nächsten
  Aktualisierung in FreshRSS deaktiviert. Die offene Sitzung und die mobilen Apps
  funktionieren nicht mehr. Das Konto und seine Feeds bleiben erhalten und kommen mit dem
  Benutzer zurück.
- Wenn die Benutzerdomäne aus dem Cluster entfernt wird, kann sich niemand anmelden und jedes
  Konto wird deaktiviert. Die Daten und die Einstellungen bleiben. Wenn die Domäne zurückkommt,
  melden sich die Benutzer wieder an, ohne dass etwas zu tun ist.
- Wenn die Benutzerdomäne nicht erreichbar ist, ändert sich nichts. Die zuletzt bekannten
  Mitglieder bleiben erhalten, für den Zugriff und für die Administratoren.

### Administratoren

Mitglieder der Administratorengruppe verwalten die FreshRSS-Benutzer und die
Systemeinstellungen in FreshRSS.

- Ein zur Gruppe hinzugefügter Benutzer erhält die Administratorrechte bei der nächsten
  Aktualisierung. Ein neues Mitglied, das sich zum ersten Mal anmeldet, muss ebenfalls auf die
  nächste Aktualisierung warten.
- Ein aus der Gruppe entfernter Benutzer verliert die Administratorrechte bei der nächsten
  Aktualisierung.
- Bei einer fehlenden Administratorengruppe bleiben die aktuellen Administratoren erhalten.
  Oft ist es ein Tippfehler oder eine umbenannte Gruppe.
- Ohne Administratorengruppe ist niemand Administrator. Die Benutzer lesen weiterhin ihre
  eigenen Feeds.

Ändern Sie die Administratorrechte nicht innerhalb von FreshRSS: die nächste Aktualisierung
stellt die Rechte der Gruppe wieder her.

## Mobile Apps

Apps wie NetNewsWire, Reeder oder ReadYou können die Domänenanmeldung nicht verwenden.
Schalten Sie in den Einstellungen **Mobile Apps** ein. Dann öffnet jeder Benutzer in FreshRSS
**Konfiguration**, dann **Profil**, und legt ein API-Passwort fest. Die Apps verwenden den
Anmeldenamen und dieses API-Passwort mit einer dieser Adressen:

- Google-Reader-API: `https://<host>/api/greader.php`
- Fever-API: `https://<host>/api/fever.php`

Ein deaktivierter Benutzer verliert den API-Zugriff bei der nächsten Aktualisierung, ebenso wie
die Web-Sitzung.

## E-Mail

FreshRSS sendet E-Mails über das E-Mail-Relay des Clusters, wenn dieses aktiviert ist, mit dem
Absender `noreply@<host>`. Die Einstellungen folgen dem Relay, es gibt kein Feld im Modul. Konfigurieren
Sie das Relay unter **Einstellungen**, **E-Mail Benachrichtigungen**.

FreshRSS verwendet E-Mail nur zur Bestätigung einer Adresse, und diese Prüfung ist
ausgeschaltet. In der Praxis wird nichts gesendet.

## Backup, Wiederherstellung, Klonen und Verschieben

Das Backup enthält:

- einen Dump der MariaDB-Datenbank, der vor jedem Backup erstellt wird. Das Modul tut dies auch,
  wenn es gestoppt ist.
- das Volume `freshrss-data`: `config.php`, die Benutzereinstellungen und die Favicons.
- das Volume `freshrss-extensions`.
- die Datenbankpasswörter und die OpenID-Connect-Geheimnisse.

Die Dex-Sitzungen und Signaturschlüssel werden nicht gesichert. Nach einer Wiederherstellung
melden sich die Benutzer erneut an.

Eine Wiederherstellung, ein Klonen und ein Verschieben ergeben eine identische Kopie: derselbe
Hostname, dieselben Einstellungen und Daten. Nur Let's Encrypt wird ausgeschaltet, weil das DNS
möglicherweise noch auf den alten Knoten zeigt. Schalten Sie es in den Einstellungen wieder
ein, sobald das DNS auf den neuen zeigt.

Auch eine Benutzerdomäne, die nicht im Cluster ist, bleibt erhalten. Niemand kann sich
anmelden, bis sie zurückkommt.

Ein Klon, oder eine Wiederherstellung neben einem laufenden Original, teilt sich den Hostnamen
mit diesem, und jede der beiden Instanzen kann antworten. Entfernen Sie eine davon, oder legen
Sie in den Einstellungen für eine davon einen neuen Hostnamen fest.

Eine Wiederherstellung, die die Quellinstanz ersetzt, entfernt diese aus den Backup-Plänen.
Fügen Sie die neue Instanz einem Backup-Plan hinzu.

## Erweiterungen

Das Volume `freshrss-extensions` enthält die FreshRSS-Erweiterungen und ist im Backup
enthalten. Um eine hinzuzufügen, kopieren Sie ihren Ordner in den Container und aktivieren Sie
sie dann in FreshRSS als Administrator:

```sh
runagent -m freshrss1 podman cp ./xExtension-Example freshrss-app:/var/www/FreshRSS/extensions/
```

### Vollständige Artikel mit af_readability

[af_readability](https://github.com/Niehztog/freshrss-af-readability) holt den vollständigen
Text eines Artikels von dessen Website, ohne dass ein CSS-Selektor geschrieben werden muss. Die
Erweiterung findet den Haupttext so, wie es die Leseansicht von Firefox tut. Sie benötigt
keinen weiteren Dienst.

Das Modul liefert sie nicht mit: das Repository hat keine Lizenz, daher kann das Image sie
nicht enthalten. FreshRSS kann keine Erweiterung über seine Weboberfläche hochladen.
Installieren Sie sie von Hand auf dem Knoten.

Das Projekt hat keine Tags und keine Releases. Legen Sie einen Commit fest. Nehmen Sie den
letzten aus der
[Commit-Liste](https://github.com/Niehztog/freshrss-af-readability/commits/master) und führen
Sie dann als root auf dem Knoten aus:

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

Aktivieren Sie sie dann in FreshRSS. Sie müssen FreshRSS-Administrator sein, also Mitglied der
Administratorengruppe, die in den Einstellungen des Moduls festgelegt ist:

1. Öffnen Sie **Konfiguration**, dann **Erweiterungen**, und schalten Sie **Af_Readability**
   ein.
2. Klicken Sie auf das Zahnrad der Erweiterung und haken Sie die Feeds oder Kategorien an, die
   verarbeitet werden sollen. Lassen Sie Feeds mit kurzen Beiträgen aus, etwa Mastodon-Toots
   oder Forumsnachrichten.
3. Speichern Sie.

Nur neue Artikel erhalten den vollständigen Text. Um die bereits vorhandenen Artikel zu
verarbeiten, öffnen Sie die Einstellungen des Feeds, klicken Sie auf **Alle Artikel löschen**
und dann auf **Feeds aktualisieren**. Der Lesestatus und die Favoriten dieses Feeds gehen
verloren.

#### af_readability aktualisieren

Führen Sie dieselben Befehle mit dem neuen Commit aus. Sie ersetzen den Ordner, sodass im
Ursprungsprojekt entfernte Dateien nicht zurückbleiben. Die Liste der Feeds, die jeder Benutzer
angehakt hat, bleibt erhalten: sie wird in den Benutzereinstellungen gespeichert, nicht im
Ordner der Erweiterung.

Die installierte Version auslesen:

```sh
runagent -m freshrss1 podman exec freshrss-app \
  cat /var/www/FreshRSS/extensions/af_readability/metadata.json
```

Um von neuen Versionen zu erfahren, abonnieren Sie in FreshRSS den Commit-Feed des Projekts:

```
https://github.com/Niehztog/freshrss-af-readability/commits/master.atom
```

Die Seite **Erweiterungen** führt neben der installierten Version auch die Version aus dem
offiziellen Katalog auf.

## Deinstallation

```sh
remove-module --no-preserve freshrss1
```

Dadurch werden die Feeds, die Artikel und die Einstellungen aller Benutzer gelöscht.

## Fehlerbehebung

Die Logs der Instanz lesen:

```sh
api-server-logs logs -e module -n freshrss1
```

Die Dienste prüfen:

```sh
runagent -m freshrss1 systemctl --user status freshrss.service mariadb-app.service dex-app.service freshrss-app.service
runagent -m freshrss1 systemctl --user list-timers freshrss-ldap-group.timer
```

Die Gruppen sofort anwenden, ohne auf den Timer zu warten:

```sh
runagent -m freshrss1 freshrss-apply-config
```

Häufige Fälle:

- Dex lehnt ein korrektes Passwort ab: der Benutzer ist nicht in der Zugriffsgruppe, oder die
  Gruppen wurden noch nicht aktualisiert. Warten Sie 5 Minuten oder wenden Sie die Gruppen
  sofort an.
- Die Anmeldeseite von Dex lädt nicht: prüfen Sie, ob die Route `freshrss1-dex` in Traefik
  existiert und ob `dex-app.service` läuft.
- Ein Administrator hat die Administratorrechte verloren: prüfen Sie die Administratorengruppe
  in der Benutzerdomäne. FreshRSS folgt ihr bei jeder Aktualisierung.
