# Benutzerhandbuch

[English](../user-guide.md) · [Français](../fr/user-guide.md) · [Español](../es/user-guide.md) · [Italiano](../it/user-guide.md) · **Deutsch**

Dieses Handbuch ist für die Personen, die ihre Feeds in FreshRSS lesen. Ihr Administrator gibt
Ihnen die Adresse.

FreshRSS sammelt die Neuigkeiten der Websites, denen Sie folgen, über deren RSS- oder
Atom-Feed. Sie lesen alles an einem Ort, im Browser oder in einer App.

## Anmelden

Öffnen Sie die Adresse, die Ihr Administrator Ihnen gegeben hat. Sie gelangen auf die
Anmeldeseite Ihrer Firma. Verwenden Sie Ihr übliches Firmenkonto und Passwort.

FreshRSS hat für den Browser kein eigenes Passwort. Wenn sich Ihr Firmenpasswort ändert, ändert
sich in FreshRSS nichts: Ihre Feeds bleiben, wo sie sind.

Ihr Konto wird bei der ersten Anmeldung erstellt. Nach 8 Stunden ohne Aktivität melden Sie sich
erneut an. Nach 7 Tagen melden Sie sich in jedem Fall erneut an.

Wenn die Anmeldeseite ein korrektes Passwort ablehnt, ist Ihr Konto möglicherweise nicht
zugelassen. Fragen Sie Ihren Administrator. Ein neuer Zugriff kann bis zu 5 Minuten brauchen,
bis er funktioniert.

## Einen Feed hinzufügen

Klicken Sie auf **Abonnementverwaltung**, dann auf **Feed oder Kategorie hinzufügen**. Fügen
Sie die Adresse der Website oder ihres Feeds ein. Bei den meisten Websites findet FreshRSS den
Feed.

Gruppieren Sie Ihre Feeds in Kategorien. Eine Kategorie zeigt die Artikel all ihrer Feeds
zusammen.

FreshRSS prüft Ihre Feeds in einem Intervall, das Ihr Administrator festlegt, auf neue Artikel:
alle 15, 30 oder 60 Minuten.

## Den vollständigen Artikel lesen

Manche Websites stellen nur den Anfang eines Artikels in ihren Feed. Sie können FreshRSS
anweisen, den vollständigen Text von der Website zu holen:

1. Öffnen Sie **Abonnementverwaltung** und klicken Sie auf das Zahnrad des Feeds.
2. Öffnen Sie **Erweitert**.
3. Geben Sie unter **CSS-Selektor des Artikelinhalts auf der Original-Website** den
   CSS-Selektor des Artikeltextes auf dieser Website ein. Die Vorschau-Schaltfläche neben dem
   Feld zeigt das Ergebnis.
4. Speichern Sie.

Der Selektor ist für jede Website anders. Ihr Browser zeigt ihn an: klicken Sie mit der rechten
Maustaste auf den Artikeltext, wählen Sie **Inspect** (Untersuchen) und suchen Sie den Block,
der den gesamten Text enthält.

Ihr FreshRSS-Administrator kann auch die Erweiterung **Af_Readability** installieren und
aktivieren. Sie holt den vollständigen Text ohne Selektor. Bitten Sie ihn, sie für den Feed
einzuschalten.

Neue Artikel kommen dann vollständig an. Für die bereits empfangenen Artikel öffnen Sie die
Einstellungen des Feeds und laden den Feed neu.

## Mobile und Desktop-Apps

Apps wie NetNewsWire, Reeder oder ReadYou können die Anmeldeseite der Firma nicht verwenden.
Stattdessen verwenden sie ein API-Passwort:

1. Öffnen Sie in FreshRSS **Konfiguration**, dann **Profil**.
2. Legen Sie ein **API-Passwort** fest und speichern Sie.
3. Wählen Sie in der App FreshRSS oder Google Reader API. Geben Sie die unten stehende Adresse,
   Ihren Anmeldenamen und das API-Passwort an.

- Google-Reader-API: `https://<address>/api/greader.php`
- Fever-API: `https://<address>/api/fever.php`

Wenn das Profil kein Feld für das API-Passwort hat, hat Ihr Administrator die Apps
ausgeschaltet.

Wenn Ihnen der Zugriff auf FreshRSS entzogen wird, funktionieren auch die Apps nicht mehr.

## Datenschutz

Ihre Feeds und die gelesenen Artikel werden auf dem Server Ihrer Firma gespeichert. Die
FreshRSS-Administratoren können die Liste der Benutzer sehen. Jeder Benutzer sieht nur seine
eigenen Feeds.
