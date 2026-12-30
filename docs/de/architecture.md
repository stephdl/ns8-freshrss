# Architektur

[English](../architecture.md) · [Français](../fr/architecture.md) · [Español](../es/architecture.md) · [Italiano](../it/architecture.md) · **Deutsch**

Diese Seite ist für Entwickler und für Administratoren, die Fehler im Modul suchen.

## Netzwerk

Das Modul ist rootless und fordert zwei TCP-Ports an. Traefik leitet den Hostnamen an sie
weiter:

| Route | Ziel | Pfad |
| --- | --- | --- |
| `freshrss1` | FreshRSS, erster Port | `/` |
| `freshrss1-dex` | Dex, zweiter Port | `/dex`, Präfix bleibt erhalten |

Die Ports lauschen nur auf `127.0.0.1`. Der Pod verwendet pasta mit `--map-gw`: aus dem Pod
heraus führt `10.0.2.2` zum Loopback des Knotens, wo ldapproxy, das E-Mail-Relay und Traefik
lauschen. Der Pod bildet `accountprovider` und den Hostnamen auf `10.0.2.2` ab. FreshRSS ruft
Dex über seine öffentliche URL auf, daher muss der Hostname Traefik erreichen.

## Komponenten

| Container | Image | Rolle |
| --- | --- | --- |
| `mariadb-app` | `docker.io/mariadb` | Datenbank von FreshRSS |
| `dex-app` | `ghcr.io/dexidp/dex` | OpenID-Connect-Anbieter, LDAP-Connector |
| `freshrss-app` | `docker.io/freshrss/freshrss` | FreshRSS hinter Apache und `mod_auth_openidc` |

### Systemd-Units

| Unit | Rolle |
| --- | --- |
| `freshrss.service` | Der Pod. Benötigt die drei Container. |
| `mariadb-app.service` | Wartet, bis MariaDB antwortet, bevor FreshRSS startet. |
| `dex-app.service` | Dex. |
| `freshrss-app.service` | FreshRSS. Der erste Start installiert die Datenbank, bis zu 300 Sekunden. |
| `freshrss-ldap-group.timer` | Führt `freshrss-ldap-group.service` alle 5 Minuten aus. |
| `freshrss-ldap-group.service` | Führt `freshrss-apply-config` aus, um die Gruppen anzuwenden. |

### Volumes

| Volume | Inhalt | Backup |
| --- | --- | --- |
| `mysql-data` | Die Datenbank: Feeds und Artikel. Kann auf einer zusätzlichen Festplatte liegen. | Über einen Dump |
| `freshrss-data` | `config.php`, Benutzereinstellungen, Favicons | Ja |
| `freshrss-extensions` | FreshRSS-Erweiterungen | Ja |
| `dex-data` | Dex-Sitzungen und Signaturschlüssel | Nein |

## Anmeldung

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

1. FreshRSS läuft mit `http_auth`. `mod_auth_openidc` meldet den Benutzer über Dex an und
   übergibt FreshRSS den Claim `preferred_username` als Anmeldenamen.
2. Dex liest den Benutzer in der Benutzerdomäne. Das Anmeldeattribut ist `uid` bei OpenLDAP und
   `sAMAccountName` bei Active Directory. Es ist auch die Dex-Benutzer-ID: FreshRSS ordnet seine
   Konten nach dem Anmeldenamen zu.
3. Apache entfernt die vom Client gesendeten Header `Remote-User` und `X-WebAuth-User`. Nur
   `mod_auth_openidc` setzt den Benutzer.
4. Ohne Let's Encrypt überspringt `mod_auth_openidc` die Zertifikatsprüfung von Dex, das ein
   selbstsigniertes Zertifikat hat.
5. Die Web-Sitzung dauert 8 Stunden ohne Aktivität und höchstens 7 Tage.

Die Apps verwenden die Google-Reader- und die Fever-API mit einem API-Passwort, das FreshRSS
speichert. Sie laufen nicht über Dex.

## Aktualisierung der Gruppen

`freshrss-apply-config` schreibt die Konfiguration und wendet die Gruppen an. Es läuft bei
`configure-module`, beim Update, bei den Events und durch den Timer. Eine Sperre hält zwei
Läufe auseinander.

1. Es liest die Mitglieder der Zugriffsgruppe. Bei Active Directory bezieht eine Matching-Regel
   „in chain“ verschachtelte Gruppen ein. Bei OpenLDAP liest es `memberUid` der `posixGroup`.
2. Es schreibt einen LDAP-Filter mit den zugelassenen Anmeldenamen in die Dex-Konfiguration.
   Eine fehlende oder leere Gruppe ergibt einen Filter, auf den niemand passt.
3. Es liest die Mitglieder der Administratorengruppe.
4. Es setzt `enabled` und `is_admin` bei jedem FreshRSS-Benutzer über `apply-settings.php`, das
   mit dem PHP des FreshRSS-Containers ausgeführt wird.

Wenn das Verzeichnis nicht gelesen werden kann, bleiben der zuletzt bekannte Zugriffsfilter und
die Administratoren erhalten. Wenn die Benutzerdomäne nicht im Cluster ist, erhält Dex einen
Connector, der kein Verzeichnis erreicht, und einen Filter, auf den niemand passt, und jeder
Benutzer wird deaktiviert.

`freshrss-domain-changed` behandelt `user-domain-changed` und `service-ldap-changed`. Eine
interne Domäne, die zurückkommt, sendet nur das zweite. Das Skript bindet die Domäne, weil der
Core es ablehnt, eine fehlende zu binden, wartet darauf, dass der LDAP-Proxy ihr einen Port
gibt, und führt dann `freshrss-apply-config` aus. Es bindet nur bei Bedarf: eine Bindung
veranlasst die Account-Provider, erneut `service-ldap-changed` zu senden.

FreshRSS benötigt einen Standardbenutzer, der sein erster Administrator ist. Das Modul setzt
ihn auf das erste Mitglied der Administratorengruppe, oder auf den Platzhalter `_ns8_no_admin`,
wenn die Gruppe leer ist.

## Konfigurationsdateien

Alle Pfade sind relativ zum State-Verzeichnis der Instanz.

| Datei | Geschrieben von | Inhalt |
| --- | --- | --- |
| `environment` | `configure-module` | Hostname, Benutzerdomäne, Gruppen, API, Aktualisierungsintervall |
| `secrets/oidc.env` | `create-module` | OIDC-Client-Secret und Schlüssel für die Sitzungsverschlüsselung. Wird nie neu erzeugt. |
| `secrets/mariadb.env` | `create-module` | Passwörter für root und die FreshRSS-Datenbank. Werden nie neu erzeugt. |
| `secrets/dex.env` | `freshrss-apply-config` | Client-Secret und LDAP-Bind-Passwort für Dex |
| `secrets/freshrss.env` | `freshrss-apply-config` | Umgebung des FreshRSS-Containers |
| `dex/config.yaml` | `freshrss-apply-config` | Dex-Konfiguration |
| `dex/access-clause` | `freshrss-apply-config` | Letzte Zugriffsgruppe und ihr LDAP-Filter |
| `freshrss/admins` | `freshrss-apply-config` | Zuletzt bekannte Administratoren |
| `freshrss/ns8.conf` | `freshrss-apply-config` | Apache-Einstellungen für die Header und die TLS-Prüfung |

`secrets/freshrss.env` enthält `FRESHRSS_INSTALL`, das nur beim ersten Start gelesen wird.
Spätere Änderungen laufen über `apply-settings.php`: Basis-URL, API, Standardbenutzer,
E-Mail-Relay, Benutzer-Flags.

## Zustand von Let's Encrypt

`configure-module` setzt die Routen, bevor es eine Einstellung speichert: ein abgelehntes
Zertifikat stoppt das Speichern, und die Instanz behält ihren Hostnamen und ihre Routen.
`get-configuration` meldet Let's Encrypt nur dann als eingeschaltet, wenn die Umgebung es
verlangt und beide Routen es haben. Eine Wiederherstellung und ein Klon schalten es aus.

## Backup und Wiederherstellung

`state-include.conf` führt `state/freshrss.sql`, `secrets/mariadb.env`, `secrets/oidc.env` und
die Volumes `freshrss-data` und `freshrss-extensions` auf.

- `module-dump-state` erstellt vor dem Backup einen Dump der Datenbank. Wenn das Modul gestoppt
  ist, startet es nur für den Dump einen privaten MariaDB-Server auf dem Volume, ohne
  Netzwerk. Ein Modul, das nie gestartet wurde, hat keinen Dump.
- `module-cleanup-state` entfernt den Dump nach dem Backup.
- `restore-module/06copyenv` kopiert die Einstellungen und schaltet Let's Encrypt aus.
- `restore-module/40restore_database` lädt den Dump mit dem MariaDB-Entrypoint in `mysql-data`.
  Die wiederhergestellten Passwörter passen zu `config.php` in `freshrss-data`.
- `restore-module/50configure` und `clone-module/50configure` führen `configure-module` mit den
  Einstellungen der Quelle aus. Die Anfrage stammt von `freshrss_copy.py`, immer mit
  ausgeschaltetem Let's Encrypt.

`configure-module` akzeptiert den bereits gespeicherten Host und die bereits gespeicherte
Benutzerdomäne ohne Prüfung: eine Kopie kann sich den Host ihrer Quelle teilen, und ihre Domäne
kann fehlen. Ein anderswo verwendeter neuer Host oder eine neue Domäne, die nicht im Cluster
ist, wird abgelehnt.

## Aktionen

| Aktion | Rolle |
| --- | --- |
| `create-module` | Erzeugt die Geheimnisse einmalig. |
| `configure-module` | Validiert, speichert die Umgebung, setzt die Routen, bindet die Benutzerdomäne, schreibt die Konfiguration, startet die Dienste. |
| `get-configuration` | Gibt die Einstellungen, die Benutzerdomänen, den Zustand der Route und den Zustand des E-Mail-Relays zurück. |
| `restore-module` | Stellt die Einstellungen und die Datenbank wieder her und konfiguriert dann. |
| `clone-module` | Konfiguriert mit den Einstellungen der Quelle, für das Klonen und für das Verschieben. |
| `destroy-module` | Gibt die Benutzerdomäne frei. |

`update-module.d/20restart` schreibt die Konfiguration, startet die Dienste neu und wendet die
Einstellungen erneut an.

## Versionen

Die Images sind in [build-images.sh](../../build-images.sh) festgelegt und werden von Renovate
aktualisiert:

- FreshRSS `1.31.1`
- MariaDB `12.3.4`
- Dex `v2.46.1`
