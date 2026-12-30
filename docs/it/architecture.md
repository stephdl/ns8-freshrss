# Architettura

[English](../architecture.md) · [Français](../fr/architecture.md) · [Español](../es/architecture.md) · **Italiano** · [Deutsch](../de/architecture.md)

Questa pagina è per gli sviluppatori e per gli amministratori che fanno il debug del modulo.

## Rete

Il modulo è rootless e richiede due porte TCP. Traefik instrada il nome host verso di esse:

| Route | Destinazione | Percorso |
| --- | --- | --- |
| `freshrss1` | FreshRSS, prima porta | `/` |
| `freshrss1-dex` | Dex, seconda porta | `/dex`, prefisso mantenuto |

Le porte sono in ascolto solo su `127.0.0.1`. Il pod usa pasta con `--map-gw`: dall'interno del
pod, `10.0.2.2` porta al loopback del nodo, dove sono in ascolto ldapproxy, il relay email e
Traefik. Il pod associa `accountprovider` e il nome host a `10.0.2.2`. FreshRSS chiama Dex
tramite il suo URL pubblico, quindi il nome host deve raggiungere Traefik.

## Componenti

| Container | Immagine | Ruolo |
| --- | --- | --- |
| `mariadb-app` | `docker.io/mariadb` | Database di FreshRSS |
| `dex-app` | `ghcr.io/dexidp/dex` | Provider OpenID Connect, connettore LDAP |
| `freshrss-app` | `docker.io/freshrss/freshrss` | FreshRSS dietro Apache e `mod_auth_openidc` |

### Unità systemd

| Unità | Ruolo |
| --- | --- |
| `freshrss.service` | Il pod. Richiede i tre container. |
| `mariadb-app.service` | Attende che MariaDB risponda prima dell'avvio di FreshRSS. |
| `dex-app.service` | Dex. |
| `freshrss-app.service` | FreshRSS. Il primo avvio installa il database, fino a 300 secondi. |
| `freshrss-ldap-group.timer` | Esegue `freshrss-ldap-group.service` ogni 5 minuti. |
| `freshrss-ldap-group.service` | Esegue `freshrss-apply-config` per applicare i gruppi. |

### Volumi

| Volume | Contenuto | Backup |
| --- | --- | --- |
| `mysql-data` | Il database: feed e articoli. Può essere collocato su un disco aggiuntivo. | Tramite un dump |
| `freshrss-data` | `config.php`, impostazioni degli utenti, favicon | Sì |
| `freshrss-extensions` | Estensioni di FreshRSS | Sì |
| `dex-data` | Sessioni e chiavi di firma di Dex | No |

## Accesso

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

1. FreshRSS funziona con `http_auth`. `mod_auth_openidc` autentica l'utente tramite Dex e
   passa a FreshRSS il claim `preferred_username` come nome di accesso.
2. Dex legge l'utente nel dominio utenti. L'attributo di accesso è `uid` su OpenLDAP e
   `sAMAccountName` su Active Directory. È anche l'ID utente di Dex: FreshRSS identifica i suoi
   account in base al nome di accesso.
3. Apache rimuove gli header `Remote-User` e `X-WebAuth-User` inviati dal client. Solo
   `mod_auth_openidc` imposta l'utente.
4. Senza Let's Encrypt, `mod_auth_openidc` salta la verifica del certificato di Dex, che ha un
   certificato autofirmato.
5. La sessione web dura 8 ore senza attività e al massimo 7 giorni.

Le app usano le API Google Reader e Fever con una password API memorizzata da FreshRSS. Non
passano da Dex.

## Aggiornamento dei gruppi

`freshrss-apply-config` scrive la configurazione e applica i gruppi. Viene eseguito da
`configure-module`, dall'aggiornamento, dagli eventi e dal timer. Un lock impedisce che due
esecuzioni si sovrappongano.

1. Legge i membri del gruppo di accesso. Su Active Directory, una regola di corrispondenza a
   catena include i gruppi annidati. Su OpenLDAP, legge `memberUid` del `posixGroup`.
2. Scrive nella configurazione di Dex un filtro LDAP con i nomi di accesso consentiti. Un
   gruppo mancante o vuoto produce un filtro che non corrisponde a nessuno.
3. Legge i membri del gruppo degli amministratori.
4. Imposta `enabled` e `is_admin` su ogni utente FreshRSS tramite `apply-settings.php`,
   eseguito con il PHP del container di FreshRSS.

Quando la directory non può essere letta, vengono mantenuti l'ultimo filtro di accesso e gli
ultimi amministratori noti. Quando il dominio utenti non è presente nel cluster, Dex riceve un
connettore che non raggiunge alcuna directory e un filtro che non corrisponde a nessuno, e
tutti gli utenti vengono disabilitati.

`freshrss-domain-changed` gestisce `user-domain-changed` e `service-ldap-changed`. Un dominio
interno che ritorna invia solo il secondo. Lo script esegue il bind del dominio, perché il core
rifiuta il bind di un dominio mancante, attende che il proxy LDAP gli assegni una porta, poi
esegue `freshrss-apply-config`. Esegue il bind solo quando serve: un bind fa sì che i provider di
account inviino di nuovo `service-ldap-changed`.

FreshRSS richiede un utente predefinito, che è il suo primo amministratore. Il modulo lo imposta
al primo membro del gruppo degli amministratori, oppure al segnaposto `_ns8_no_admin` quando il
gruppo è vuoto.

## File di configurazione

Tutti i percorsi sono relativi alla directory di stato dell'istanza.

| File | Scritto da | Contenuto |
| --- | --- | --- |
| `environment` | `configure-module` | Nome host, dominio utenti, gruppi, API, intervallo di aggiornamento |
| `secrets/oidc.env` | `create-module` | Secret del client OIDC e chiave di cifratura della sessione. Mai rigenerati. |
| `secrets/mariadb.env` | `create-module` | Password del database di root e di FreshRSS. Mai rigenerate. |
| `secrets/dex.env` | `freshrss-apply-config` | Secret client e password di bind LDAP per Dex |
| `secrets/freshrss.env` | `freshrss-apply-config` | Ambiente del container di FreshRSS |
| `dex/config.yaml` | `freshrss-apply-config` | Configurazione di Dex |
| `dex/access-clause` | `freshrss-apply-config` | Ultimo gruppo di accesso e relativo filtro LDAP |
| `freshrss/admins` | `freshrss-apply-config` | Ultimi amministratori noti |
| `freshrss/ns8.conf` | `freshrss-apply-config` | Impostazioni di Apache per gli header e la verifica TLS |

`secrets/freshrss.env` contiene `FRESHRSS_INSTALL`, letto solo al primo avvio. Le modifiche
successive passano da `apply-settings.php`: URL di base, API, utente predefinito, relay email,
flag degli utenti.

## Stato di Let's Encrypt

`configure-module` imposta le route prima di salvare qualsiasi impostazione: un certificato
rifiutato interrompe il salvataggio, e l'istanza mantiene il suo nome host e le sue route.
`get-configuration` riporta Let's Encrypt come attivo solo quando l'ambiente lo richiede ed
entrambe le route lo hanno. Un ripristino e una clonazione lo disattivano.

## Backup e ripristino

`state-include.conf` elenca `state/freshrss.sql`, `secrets/mariadb.env`, `secrets/oidc.env`, e
i volumi `freshrss-data` e `freshrss-extensions`.

- `module-dump-state` esegue il dump del database prima del backup. Quando il modulo è fermo,
  avvia un server MariaDB privato sul volume, senza rete, solo per il dump. Un modulo che non è
  mai stato avviato non ha alcun dump.
- `module-cleanup-state` rimuove il dump dopo il backup.
- `restore-module/06copyenv` copia le impostazioni e disattiva Let's Encrypt.
- `restore-module/40restore_database` carica il dump in `mysql-data` con l'entrypoint di
  MariaDB. Le password ripristinate corrispondono a `config.php` in `freshrss-data`.
- `restore-module/50configure` e `clone-module/50configure` eseguono `configure-module` con le
  impostazioni della sorgente. La richiesta proviene da `freshrss_copy.py`, sempre con Let's
  Encrypt disattivato.

`configure-module` accetta senza controlli l'host e il dominio utenti già salvati: una copia
può condividere l'host della sua sorgente, e il suo dominio può mancare. Un nuovo host usato
altrove, o un nuovo dominio non presente nel cluster, viene rifiutato.

## Azioni

| Azione | Ruolo |
| --- | --- |
| `create-module` | Crea i segreti una sola volta. |
| `configure-module` | Valida, salva l'ambiente, imposta le route, esegue il bind del dominio utenti, scrive la configurazione, avvia i servizi. |
| `get-configuration` | Restituisce le impostazioni, i domini utenti, lo stato delle route e lo stato del relay email. |
| `restore-module` | Ripristina le impostazioni e il database, poi configura. |
| `clone-module` | Configura con le impostazioni della sorgente, per una clonazione e per uno spostamento. |
| `destroy-module` | Rilascia il dominio utenti. |

`update-module.d/20restart` scrive la configurazione, riavvia i servizi e applica di nuovo le
impostazioni.

## Versioni

Le immagini sono fissate in [build-images.sh](../../build-images.sh) e aggiornate da Renovate:

- FreshRSS `1.31.1`
- MariaDB `12.3.4`
- Dex `v2.46.1`
