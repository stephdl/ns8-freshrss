# ns8-freshrss

[English](README.md) · [Français](README.fr.md) · [Español](README.es.md) · [Italiano](README.it.md) · **Deutsch**

[FreshRSS](https://freshrss.org) für [NethServer 8](https://github.com/NethServer/ns8-core).
FreshRSS ist ein selbst gehosteter Reader für RSS- und Atom-Feeds. Mobile und Desktop-Apps
verbinden sich über die Google-Reader- und die Fever-API.

Die Benutzer melden sich mit ihrem Konto aus der NS8-Benutzerdomäne an, OpenLDAP oder Active
Directory. FreshRSS hat kein lokales Passwort: das Modul betreibt [Dex](https://dexidp.io),
einen OpenID-Connect-Anbieter, der an die Benutzerdomäne angebunden ist, und FreshRSS vertraut
ihm.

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

FreshRSS und Dex teilen sich einen Hostnamen. Dex antwortet unter `/dex`.

## Dokumentation

- [Administrationshandbuch](docs/de/admin-guide.md): Installation, Konfiguration, Gruppen,
  Administratoren, mobile Apps, E-Mail, Backup und Wiederherstellung, Fehlerbehebung.
- [Benutzerhandbuch](docs/de/user-guide.md): für die Personen, die ihre Feeds lesen. Anmelden,
  Feeds hinzufügen, vollständige Artikel lesen, mobile Apps.
- [Architektur](docs/de/architecture.md): Container, Units, Anmeldeablauf, Aktualisierung der
  Gruppen, Konfigurationsdateien, Backup, Aktionen.

Um vollständige Artikel ohne CSS-Selektor für jeden Feed zu erhalten, installieren Sie die
Erweiterung af_readability von Hand: siehe
[Vollständige Artikel mit af_readability](docs/de/admin-guide.md#vollständige-artikel-mit-af_readability).

## Schnellstart

```sh
add-module ghcr.io/stephdl/freshrss:latest 1
```

Die Artikel können auf einer zusätzlichen Festplatte des Knotens liegen, die bei der
Installation gewählt wird: siehe das
[Administrationshandbuch](docs/de/admin-guide.md#zusätzliche-festplatte).

Der Befehl gibt den Namen der Instanz aus, zum Beispiel `freshrss1`. Legen Sie zuerst einen
DNS-Eintrag für den Hostnamen an und füllen Sie dann die Seite Einstellungen aus, oder führen
Sie aus:

```sh
api-cli run module/freshrss1/configure-module --data '{"host": "rss.example.org", "lets_encrypt": true, "user_domain": "example.org", "access_group": "", "admin_group": "rss-admins", "api_enabled": true, "refresh_minutes": 30}'
```

Das FreshRSS-Konto eines Benutzers wird bei der ersten Anmeldung erstellt. Sein Name ist der
Anmeldename in der Benutzerdomäne.

## Bekannte Einschränkungen

- Eine Gruppenänderung braucht bis zu 5 Minuten, bis sie wirkt. Ein Timer liest die Gruppen
  alle 5 Minuten neu ein.
- FreshRSS akzeptiert in einem Kontonamen nur Buchstaben, Ziffern und `_ . @ -`, bis zu 39
  Zeichen. Ein Anmeldename mit anderen Zeichen kann kein FreshRSS-Konto erhalten.
- Dex benötigt das Attribut `displayName`. Das integrierte Konto `Administrator` einer
  Samba-Domäne hat keines und kann sich nicht anmelden. Verwenden Sie ein normales Konto.
- Apps können die Domänenanmeldung nicht verwenden. Jeder Benutzer legt in FreshRSS ein
  API-Passwort fest.
- Die Dex-Sitzungen sind nicht im Backup enthalten. Nach einer Wiederherstellung melden sich
  die Benutzer erneut an.

## Tests

Die Robot-Framework-Tests in [tests/](tests/) laufen in der CI auf einem frischen NS8-Knoten mit
einer OpenLDAP-Benutzerdomäne. Sie decken die Installation, die Anmeldung, die Zugriffs- und
Administratorengruppe, einen Client, der den Benutzer-Header fälscht, die mobile API, Backup und
Wiederherstellung und schließlich das Entfernen ab. Active Directory und Let's Encrypt werden in
der CI nicht abgedeckt.

Führen Sie die Testsuite gegen Ihren eigenen Knoten aus mit:

```sh
./test-module.sh <NODE_ADDR> ghcr.io/stephdl/freshrss:latest
```

Die Unit-Tests von `freshrss-apply-config` benötigen nur podman. Sie laufen mit Python 3.11 und
3.13, den Versionen des NS8-Core, und die CI führt sie aus, bevor sie die Images baut:

```sh
tests/unit/run.sh
```

## Übersetzungen

Die Oberfläche ist ins Englische, Französische, Italienische, Deutsche, Spanische,
Portugiesische, brasilianische Portugiesisch und Baskische übersetzt, in
`ui/public/i18n/<lang>/translation.json`. Diese README und die Seiten in `docs/` sind ins
Französische, Spanische, Italienische und Deutsche übersetzt, in `README.<lang>.md` und
`docs/<lang>/`.
