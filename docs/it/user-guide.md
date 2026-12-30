# Guida utente

[English](../user-guide.md) · [Français](../fr/user-guide.md) · [Español](../es/user-guide.md) · **Italiano** · [Deutsch](../de/user-guide.md)

Questa guida è per chi legge i propri feed in FreshRSS. L'amministratore ne fornisce
l'indirizzo.

FreshRSS raccoglie le notizie dei siti web seguiti, tramite i loro feed RSS o Atom. Si legge
tutto in un unico posto, nel browser o in un'app.

## Accesso

Aprire l'indirizzo fornito dall'amministratore. Si arriva alla pagina di accesso della propria
azienda. Usare il solito account aziendale con la relativa password.

FreshRSS non ha una password propria per il browser. Quando la password aziendale cambia, in
FreshRSS non cambia nulla: i feed restano dove sono.

L'account viene creato al primo accesso. Dopo 8 ore senza attività occorre accedere di nuovo.
Dopo 7 giorni occorre comunque accedere di nuovo.

Se la pagina di accesso rifiuta una password corretta, è possibile che l'account non sia
autorizzato. Rivolgersi all'amministratore. Un'autorizzazione appena concessa può richiedere fino a 5 minuti
per diventare attiva.

## Aggiungere un feed

Fare clic su **Gestione sottoscrizioni**, poi su **Aggiungi un feed o una categoria**.
Incollare l'indirizzo del sito web o del suo feed. FreshRSS trova il feed nella maggior parte
dei siti web.

Raggruppare i feed in categorie. Una categoria mostra insieme gli articoli di tutti i suoi
feed.

FreshRSS controlla la presenza di nuovi articoli nei feed con la frequenza stabilita
dall'amministratore: ogni 15, 30 o 60 minuti.

## Leggere l'articolo completo

Alcuni siti web inseriscono nel feed solo l'inizio dell'articolo. Si può chiedere a FreshRSS di
recuperare il testo completo dal sito web:

1. Aprire **Gestione sottoscrizioni** e fare clic sull'ingranaggio del feed.
2. Aprire **Avanzate**.
3. In **Percorso del foglio di stile CSS del sito di origine** (il selettore CSS dell'articolo),
   digitare il selettore CSS del testo dell'articolo su quel sito web. Il pulsante di anteprima
   accanto al campo mostra il risultato.
4. Salvare.

Il selettore è diverso per ogni sito web. Il browser lo mostra: fare clic con il pulsante
destro sul testo dell'articolo, scegliere **Inspect** (Ispeziona) e cercare il blocco che
contiene l'intero testo.

L'amministratore di FreshRSS può anche installare e abilitare l'estensione
**Af_Readability**. Recupera il testo completo senza alcun selettore. Chiedergli di attivarla
per il feed.

I nuovi articoli arrivano quindi completi. Per gli articoli già ricevuti, aprire le
impostazioni del feed e ricaricare il feed.

## App mobili e desktop

App come NetNewsWire, Reeder o ReadYou non possono usare la pagina di accesso aziendale. Usano
invece una password API:

1. In FreshRSS, aprire **Configurazione**, poi **Profilo**.
2. Impostare una **Password API** e salvare.
3. Nell'app, scegliere FreshRSS o Google Reader API. Indicare l'indirizzo riportato sotto, il
   proprio nome di accesso e la password API.

- API Google Reader: `https://<address>/api/greader.php`
- API Fever: `https://<address>/api/fever.php`

Se il profilo non ha il campo della password API, l'amministratore ha disattivato le app.

Quando l'accesso a FreshRSS viene rimosso, anche le app smettono di funzionare.

## Riservatezza

I feed e gli articoli letti sono conservati sul server dell'azienda. Gli amministratori di
FreshRSS possono vedere l'elenco degli utenti. Ogni utente vede solo i propri feed.
