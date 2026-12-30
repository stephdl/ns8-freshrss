# ns8-freshrss

[English](README.md) · [Français](README.fr.md) · [Español](README.es.md) · **Italiano** · [Deutsch](README.de.md)

[FreshRSS](https://freshrss.org) per [NethServer 8](https://github.com/NethServer/ns8-core).
FreshRSS è un lettore di feed RSS e Atom in self-hosting. Le app mobili e desktop si collegano
tramite le API Google Reader e Fever.

Gli utenti accedono con il proprio account del dominio utenti NS8, OpenLDAP o Active Directory.
FreshRSS non ha password locali: il modulo esegue [Dex](https://dexidp.io), un provider OpenID
Connect collegato al dominio utenti, e FreshRSS si fida di esso.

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

FreshRSS e Dex condividono un unico nome host. Dex risponde sotto `/dex`.

## Documentazione

- [Guida per l'amministratore](docs/it/admin-guide.md): installazione, configurazione, gruppi,
  amministratori, app mobili, email, backup e ripristino, risoluzione dei problemi.
- [Guida utente](docs/it/user-guide.md): per chi legge i propri feed. Accesso, aggiunta di feed,
  lettura degli articoli completi, app mobili.
- [Architettura](docs/it/architecture.md): container, unità, flusso di accesso, aggiornamento dei
  gruppi, file di configurazione, backup, azioni.

Per ottenere gli articoli completi senza un selettore CSS per ogni feed, installare a mano
l'estensione af_readability: vedere
[Articoli completi con af_readability](docs/it/admin-guide.md#articoli-completi-con-af_readability).

## Avvio rapido

```sh
add-module ghcr.io/stephdl/freshrss:latest 1
```

Gli articoli possono essere collocati su un disco aggiuntivo del nodo, scelto al momento
dell'installazione: vedere la
[Guida per l'amministratore](docs/it/admin-guide.md#disco-aggiuntivo).

Il comando stampa il nome dell'istanza, per esempio `freshrss1`. Creare prima un record DNS per
il nome host, poi compilare la pagina Impostazioni, oppure:

```sh
api-cli run module/freshrss1/configure-module --data '{"host": "rss.example.org", "lets_encrypt": true, "user_domain": "example.org", "access_group": "", "admin_group": "rss-admins", "api_enabled": true, "refresh_minutes": 30}'
```

L'account FreshRSS di un utente viene creato al primo accesso. Il suo nome è il nome di accesso
nel dominio utenti.

## Limiti noti

- Una modifica ai gruppi richiede fino a 5 minuti per essere applicata. Un timer rilegge i
  gruppi ogni 5 minuti.
- FreshRSS accetta solo lettere, cifre e `_ . @ -` nel nome di un account, fino a 39 caratteri.
  Un nome di accesso con altri caratteri non può ottenere un account FreshRSS.
- Dex richiede l'attributo `displayName`. L'account predefinito `Administrator` di un dominio
  Samba non lo ha e non può accedere. Usare un account normale.
- Le app non possono usare l'accesso del dominio. Ogni utente imposta una password API in
  FreshRSS.
- Le sessioni di Dex non sono incluse nel backup. Dopo un ripristino gli utenti accedono di
  nuovo.

## Test

I test Robot Framework in [tests/](tests/) girano nella CI su un nodo NS8 nuovo con un dominio
utenti OpenLDAP. Coprono l'installazione, l'accesso, i gruppi di accesso e di amministrazione,
un client che falsifica l'header dell'utente, le API per dispositivi mobili, backup e
ripristino, poi la rimozione. Active Directory e Let's Encrypt non sono coperti dalla CI.

Per eseguire la suite sul proprio nodo:

```sh
./test-module.sh <NODE_ADDR> ghcr.io/stephdl/freshrss:latest
```

I test unitari di `freshrss-apply-config` richiedono solo podman. Girano su Python 3.11 e 3.13,
le versioni del core di NS8, e la CI li esegue prima di compilare le immagini:

```sh
tests/unit/run.sh
```

## Traduzioni

L'interfaccia è tradotta in inglese, francese, italiano, tedesco, spagnolo, portoghese,
portoghese brasiliano e basco, in `ui/public/i18n/<lang>/translation.json`. Questo README e le
pagine di `docs/` sono tradotti in francese, spagnolo, italiano e tedesco, in
`README.<lang>.md` e `docs/<lang>/`.
