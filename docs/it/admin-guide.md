# Guida per l'amministratore

[English](../admin-guide.md) · [Français](../fr/admin-guide.md) · [Español](../es/admin-guide.md) · **Italiano** · [Deutsch](../de/admin-guide.md)

Questa guida è per l'amministratore NS8 che installa e gestisce FreshRSS.

## Installazione

```sh
add-module ghcr.io/stephdl/freshrss:latest 1
```

Il modulo richiede un dominio utenti nel cluster, OpenLDAP o Samba. Crearne prima uno in
**Domini e utenti**.

### Disco aggiuntivo

Gli articoli possono risiedere su un disco aggiuntivo del nodo. Quando il nodo ne ha uno, la
finestra di installazione consente di scegliere un disco per il volume `mysql-data`. Il volume
contiene il database MariaDB: i feed e gli articoli di tutti gli utenti. Cresce con il numero
di feed e con il periodo di conservazione degli articoli.

Dalla riga di comando, indicare il punto di montaggio del disco:

```sh
api-cli run cluster/add-module --data '{"image":"ghcr.io/stephdl/freshrss:latest","node":1,"volumes":{"mysql-data":"/srv/pool0"}}'
```

La scelta si fa quando l'istanza viene creata. Per trasferire un'istanza su un altro disco,
spostarla dal Software center e scegliere il disco.

## Prima della prima configurazione

FreshRSS richiede un nome host che punti al nodo, per esempio `rss.example.org`. Dex usa lo
stesso nome host, sotto `/dex`.

Creare il record DNS prima di salvare con Let's Encrypt. Una richiesta fallita viene tenuta in
cache come `NXDOMAIN` dai resolver pubblici fino a 30 minuti. Inoltre Let's Encrypt blocca un
nome host per un'ora dopo 5 richieste fallite. Quando il certificato viene rifiutato, non viene
salvato nulla: l'istanza mantiene il nome host e le impostazioni attuali.

Senza Let's Encrypt, Traefik presenta un certificato autofirmato. FreshRSS salta allora la
verifica del certificato quando comunica con Dex, quindi l'accesso funziona comunque. Il
browser mostra un avviso.

## Impostazioni

| Campo | Significato |
| --- | --- |
| Nome host | L'indirizzo che gli utenti aprono. Dex risponde sullo stesso host, sotto `/dex`. |
| Let's Encrypt | Richiede un certificato per il nome host. |
| Dominio utenti | Il dominio utenti NS8 con cui si accede. Obbligatorio. |
| Gruppo di accesso | Possono accedere solo i membri di questo gruppo. Vuoto significa tutti gli utenti del dominio. |
| Gruppo degli amministratori | I membri di questo gruppo sono amministratori di FreshRSS. Vuoto significa nessun amministratore. |
| Aggiornamento dei feed | Minuti tra due aggiornamenti dei feed: 15, 30 o 60. |
| App mobili | Consente l'uso delle app tramite le API Google Reader e Fever. |

Gli stessi campi dalla riga di comando:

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

Tutti i campi sono obbligatori. Leggere i valori attuali con:

```sh
api-cli run module/freshrss1/get-configuration
```

Errori di validazione:

- `domain_already_used_in_traefik`: un'altra route usa già questo nuovo nome host.
- `user_domain_not_found`: questo nuovo dominio utenti non esiste nel cluster.

Il nome host e il dominio utenti già salvati nell'istanza sono sempre accettati.

## Utenti e gruppi

L'account FreshRSS di un utente viene creato al primo accesso. Il suo nome è il nome di accesso
nel dominio utenti: `uid` su OpenLDAP, `sAMAccountName` su Active Directory.

FreshRSS accetta solo lettere, cifre e `_ . @ -` nel nome di un account, fino a 39 caratteri, e
il primo carattere non può essere `.`, `@` o `-`. Un nome di accesso che non rispetta queste
regole non può ottenere un account FreshRSS.

Un timer legge i gruppi ogni 5 minuti e li applica a Dex e a FreshRSS. Una modifica in un
gruppo richiede fino a 5 minuti per essere applicata.

- Su Active Directory, contano i membri dei gruppi annidati. Su OpenLDAP, contano solo i membri
  diretti del gruppo.
- Un gruppo di accesso mancante o vuoto non lascia entrare nessuno.
- Un utente che esce dal gruppo di accesso, o dal dominio utenti, viene disabilitato in
  FreshRSS al successivo aggiornamento. La sessione aperta e le app mobili smettono di
  funzionare. L'account e i suoi feed vengono conservati, e tornano insieme all'utente.
- Quando il dominio utenti viene rimosso dal cluster, nessuno può accedere e tutti gli account
  sono disabilitati. I dati e le impostazioni restano. Quando il dominio torna, gli utenti
  accedono di nuovo senza dover fare nulla.
- Quando il dominio utenti non è raggiungibile, non cambia nulla. Gli ultimi membri noti
  vengono mantenuti, per l'accesso e per gli amministratori.

### Amministratori

I membri del gruppo degli amministratori gestiscono in FreshRSS gli utenti e le impostazioni di
sistema.

- Un utente aggiunto al gruppo ottiene i diritti di amministratore al successivo aggiornamento.
  Anche un nuovo membro che accede per la prima volta attende il successivo aggiornamento.
- Un utente rimosso dal gruppo perde i diritti di amministratore al successivo aggiornamento.
- Se il gruppo degli amministratori è mancante, restano gli amministratori attuali. Spesso si
  tratta di un errore di battitura o di un gruppo rinominato.
- Senza un gruppo degli amministratori, nessuno è amministratore. Gli utenti continuano a
  leggere i propri feed.

Non modificare i diritti di amministratore all'interno di FreshRSS: il successivo aggiornamento
ripristina quelli del gruppo.

## App mobili

App come NetNewsWire, Reeder o ReadYou non possono usare l'accesso del dominio. Attivare
**App mobili** nelle Impostazioni. Poi ogni utente apre **Configurazione**, quindi **Profilo**
in FreshRSS, e imposta una password API. Le app usano il nome di accesso e questa password API
con uno di questi indirizzi:

- API Google Reader: `https://<host>/api/greader.php`
- API Fever: `https://<host>/api/fever.php`

Un utente disabilitato perde l'accesso alle API al successivo aggiornamento, come per la
sessione web.

## Email

FreshRSS invia le email tramite il relay email del cluster quando è abilitato, da
`noreply@<host>`. Le impostazioni seguono il relay, nel modulo non c'è alcun campo. Configurare
il relay in **Impostazioni**, **Notifiche email**.

FreshRSS usa l'email solo per convalidare un indirizzo, e questo controllo è disattivato. In
pratica non invia nulla.

## Backup, ripristino, clonazione e spostamento

Il backup contiene:

- un dump del database MariaDB, creato prima di ogni backup. Il modulo lo crea anche quando è
  fermo.
- il volume `freshrss-data`: `config.php`, le impostazioni degli utenti e le favicon.
- il volume `freshrss-extensions`.
- le password del database e i segreti di OpenID Connect.

Le sessioni e le chiavi di firma di Dex non vengono salvate. Dopo un ripristino gli utenti
accedono di nuovo.

Un ripristino, una clonazione e uno spostamento producono una copia identica: stesso nome host,
stesse impostazioni e stessi dati. Viene disattivato solo Let's Encrypt, perché il DNS
potrebbe puntare ancora al vecchio nodo. Riattivarlo nelle Impostazioni quando il DNS punta a
quello nuovo.

Viene conservato anche un dominio utenti che non è presente nel cluster. Nessuno può accedere
finché non ritorna.

Un clone, o un ripristino accanto a un originale ancora in esecuzione, condivide con esso il
nome host, e può rispondere l'uno o l'altro. Rimuoverne uno, oppure impostare un nuovo nome
host su uno di essi nelle Impostazioni.

Un ripristino che sostituisce l'istanza sorgente la rimuove dai piani di backup. Aggiungere la
nuova istanza a un piano di backup.

## Estensioni

Il volume `freshrss-extensions` contiene le estensioni di FreshRSS ed è incluso nel backup. Per
aggiungerne una, copiare la sua cartella nel container, poi abilitarla in FreshRSS come
amministratore:

```sh
runagent -m freshrss1 podman cp ./xExtension-Example freshrss-app:/var/www/FreshRSS/extensions/
```

### Articoli completi con af_readability

[af_readability](https://github.com/Niehztog/freshrss-af-readability) recupera il testo
completo di un articolo dal suo sito web, senza dover scrivere un selettore CSS. Trova il testo
principale come fa la modalità lettura di Firefox. Non richiede altri servizi.

Il modulo non la include: il repository non ha una licenza, quindi l'immagine non può
contenerla. FreshRSS non può caricare un'estensione dalla propria interfaccia web. Installarla
a mano sul nodo.

Il progetto non ha tag né release. Fissare un commit. Prendere l'ultimo
dall'[elenco dei commit](https://github.com/Niehztog/freshrss-af-readability/commits/master),
poi eseguire come root sul nodo:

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

Poi abilitarla in FreshRSS. Occorre essere amministratori di FreshRSS, cioè membri del gruppo
degli amministratori impostato nelle Impostazioni del modulo:

1. Aprire **Configurazione**, poi **Estensioni**, e attivare **Af_Readability**.
2. Fare clic sul suo ingranaggio e selezionare i feed o le categorie da elaborare. Escludere i
   feed di messaggi brevi, come i toot di Mastodon o i messaggi dei forum.
3. Salvare.

Solo i nuovi articoli ottengono il testo completo. Per elaborare gli articoli già presenti,
aprire le impostazioni del feed, fare clic su **Cancella tutti gli articoli**, poi su
**Aggiorna feeds**. Lo stato di lettura e i preferiti di quel feed vanno persi.

#### Aggiornare af_readability

Eseguire gli stessi comandi con il nuovo commit. Sostituiscono la cartella, quindi i file
rimossi dal progetto originale non restano presenti. L'elenco dei feed selezionati da ciascun
utente viene conservato: è memorizzato nelle impostazioni dell'utente, non nella cartella
dell'estensione.

Leggere la versione installata:

```sh
runagent -m freshrss1 podman exec freshrss-app \
  cat /var/www/FreshRSS/extensions/af_readability/metadata.json
```

Per essere informati delle nuove versioni, sottoscrivere in FreshRSS il feed dei commit del
progetto:

```
https://github.com/Niehztog/freshrss-af-readability/commits/master.atom
```

La pagina **Estensioni** riporta anche la versione del catalogo ufficiale accanto a quella
installata.

## Disinstallazione

```sh
remove-module --no-preserve freshrss1
```

Questo comando elimina i feed, gli articoli e le impostazioni di tutti gli utenti.

## Risoluzione dei problemi

Leggere i log dell'istanza:

```sh
api-server-logs logs -e module -n freshrss1
```

Controllare i servizi:

```sh
runagent -m freshrss1 systemctl --user status freshrss.service mariadb-app.service dex-app.service freshrss-app.service
runagent -m freshrss1 systemctl --user list-timers freshrss-ldap-group.timer
```

Applicare subito i gruppi, senza attendere il timer:

```sh
runagent -m freshrss1 freshrss-apply-config
```

Casi comuni:

- Dex rifiuta una password corretta: l'utente non è nel gruppo di accesso, oppure
  l'aggiornamento dei gruppi non è ancora stato eseguito. Attendere 5 minuti o applicare subito
  i gruppi.
- La pagina di accesso di Dex non si carica: controllare che la route `freshrss1-dex` esista in
  Traefik e che `dex-app.service` sia in esecuzione.
- Un amministratore ha perso i diritti di amministratore: controllare il gruppo degli
  amministratori nel dominio utenti. FreshRSS lo segue a ogni aggiornamento.
