# ADR 0058: la scala dei tempi della gamma si sceglie con una prova breve

Data: 2026-12-29. Stato: accettato (regole dell'autore), scritto **prima** del codice e della prova sulle catture vere. Completa gli ADR 0024 (scala lenta), 0041 (prima / dopo) e 0057 (LG).

## Perché

Sulla LG 42LA620S-ZA lo sfarfallio a 8,33 ms è del 5,6–5,7%, oltre il limite del 3%: l'app rifiuta ogni misura. Con 10/40/120 ms scende sotto il 2% e la gamma è la stessa (ADR 0057, `docs/validation/m5b.md`). T4 dell'ADR 0032 dice "resta la scala di oggi" perché confronta solo i numeri della gamma: non vede che l'app li rifiuta.

## Regole dell'autore (2026-12-29)

1.  **Prova breve all'inizio,** con il video in pausa sul primo rettangolo bianco, dove si posiziona già il telefono. Circa 5 secondi, con i **tre tempi di oggi in rotazione**: con un tempo solo il ritmo fisso dei frame può agganciarsi alla TV e nascondere lo sfarfallio.
2.  **8,33/33,3/133 resta la prima scelta.** Si passa a 10/40/120 solo se lo sfarfallio supera il 3%.
3.  **La prova sceglie solo la scala.** Il controllo del 3% sulla misura intera resta uguale con tutte e due le scale: se anche 10/40/120 lo supera, l'app rifiuta come oggi.
4.  **Se il bianco manca, è troppo scuro, è saturo o i frame sono pochi,** l'app lo dice e fa ripetere la prova: non sceglie da sola.
5.  **La misura "dopo" usa la scala della misura "prima",** senza scegliere di nuovo.
6.  La scala usata va nel CSV e nel risultato. Il prima / dopo si fa solo con la stessa scala.
7.  Dopo la prova l'app dice: riporta il video all'inizio, premi Avvia, poi Play.
8.  Il telefono fuori posto non lo ferma la prova: lo ferma il controllo del riempimento sulla misura intera, con qualunque scala.

## Come si fa (scelte di Claude, dentro le regole)

*   **Tempi della prova:** la cattura dura 6 secondi; il primo non conta, come in ogni patch (`SETTLE_S`), quindi se ne usano 5.
*   **Sfarfallio:** lo stesso calcolo e lo stesso limite della misura intera (`Measurement.analyze`, `CV_MAX`). Nessuna soglia nuova.
*   **Quando si ripete,** nell'ordine:
    *   meno di 10 frame al tempo più corto (`GAMMA_MIN_FRAMES`): pochi frame;
    *   saturo al tempo più corto;
    *   tempo più corto sotto il 3% del fondo scala (`VALID_LOW`): troppo scuro. È il tempo che mostra lo sfarfallio: senza, la prova non può dire niente. Vale anche per lo schermo nero e per il grigio iniziale del video;
    *   luce che cambia di almeno il 10% durante la prova (`EDGE_MIN_CHANGE`, mediane di 3 frame al tempo valido più lungo): il video non è in pausa.
*   **La linearità non si guarda nella prova:** lo sfarfallio la disturba, e la misura intera la controlla.
*   **Scala nel CSV:** chiave `gammaScale`, ricavata dai **tempi che la camera ha usato davvero**, non da quelli chiesti; vuota se non corrispondono a nessuna delle due (entro l'1%), e allora il prima / dopo non si fa. `schemaVersion` passa da 4 a 5. I file dalla 2 alla 4 si leggono ancora: senza la chiave valgono 8,33/33,3/133, l'unica scala che l'app aveva.
*   **Misura "dopo":** se per la TV scelta c'è già una misura riuscita, la schermata propone "usa gli stessi tempi di" quella più recente. È già spuntata se la modalità immagine è la stessa; con la spunta la prova non si fa. Togliendola si rifà la prova.

## Regola aggiunta dall'autore (2026-12-30), scritta prima del codice

**Perché:** una TV vicina al 3% può passare la prova breve, fallire la misura intera e ricominciare sempre con gli stessi tempi.

9.  **Se la misura intera con 8,33/33,3/133 viene rifiutata per lo sfarfallio, la misura successiva usa 10/40/120,** senza rifare la prova breve.
    *   Il limite del 3% non cambia, con nessuna delle due scale.
    *   Se anche 10/40/120 viene rifiutata, il messaggio resta "questa modalità sfarfalla troppo per l'app".
    *   Se era una misura "dopo", l'app dice che con i tempi nuovi il confronto con la "prima" non si può fare e che va rifatta anche la "prima". Vince sulla regola 5.

**Come si fa (scelte di Claude, dentro la regola):**

*   **Da dove lo sa:** dai CSV già salvati, quindi vale anche se l'app viene chiusa. Conta la misura più recente della stessa TV e della stessa modalità immagine finita con "riuscita" o "sfarfallio troppo forte". Le altre (interrotte, video non riconosciuto) non dicono niente sullo sfarfallio e si saltano.
*   **"Rifiutata"** vuol dire tutta la misura, senza nessuna gamma. Se lo sfarfallio toglie solo qualche grigio vale la regola 10.
*   **Dopo un rifiuto anche con 10/40/120** si torna alla prova breve: la TV può essere stata regolata.
*   **La casella "usa gli stessi tempi"** non compare quando vale questa regola: riproporrebbe i tempi appena rifiutati.
*   **La frase sul confronto** compare se per quella TV c'è una misura riuscita con l'altra scala, e dice quale: l'app non sa se l'autore voleva davvero un prima / dopo.

**Test:** prova breve sotto il 3%, misura intera sopra, la successiva usa 10/40/120. Passa (`ScaleProbeTest`), con tracce finte. Sul Find X9, senza TV e con file finti poi tolti: la schermata successiva propone 10/40/120, con e senza una misura "prima"; dopo un rifiuto anche con 10/40/120 torna la prova breve; i messaggi del risultato sono giusti. Con un rifiuto vero alla TV: NON VERIFICATO.

## Regole aggiunte dall'autore dopo la terza revisione (2026-12-30), scritte prima del codice

**Perché:** poco sopra il 3% alcuni bianchi passano e altri no. Restano pochi grigi, anche uno solo: l'app diceva "Lettura riuscita", la regola 9 non scattava e la casella già spuntata ripeteva i tempi sbagliati.

10. **Se con 8,33/33,3/133 anche un solo grigio è scartato per lo sfarfallio, suo o di un bianco vicino, la misura successiva nella stessa modalità usa 10/40/120,** come nella regola 9.
    *   La casella "usa gli stessi tempi" non ripropone quelli vecchi.
    *   Se manca almeno un grigio, per qualunque motivo, l'app non dice "Lettura riuscita" ma "Lettura parziale: X grigi su 8".
    *   I numeri dei grigi letti restano, e nessuna soglia cambia.
11. **Dopo un rifiuto per lo sfarfallio anche con 10/40/120 si torna davvero alla prova breve:** la casella non è già spuntata, nemmeno se c'è una vecchia misura riuscita nella stessa modalità.

**Come si fa (scelte di Claude, dentro le regole):**

*   **Da dove lo sa:** dal motivo scritto accanto a ogni grigio nel CSV. È già in tutti i file leggibili, dalla versione 2: `schemaVersion` non cambia e i file vecchi valgono come 8,33/33,3/133.
*   **Conta il motivo scritto.** Un grigio che sfarfalla ma ha anche un motivo che viene prima nell'ordine (per esempio "segnale basso") non dice "sfarfallio": da solo non fa scattare la regola. È il punto 9 della revisione, dopo la release.
*   **Il motivo di tutta la misura non importa:** se è rifiutata per un altro motivo ma un grigio dice "sfarfallio", la regola scatta. La ricerca dell'ultima misura tiene quindi anche queste, oltre a "riuscita" e "sfarfallio troppo forte".
*   **La misura che ha perso grigi per lo sfarfallio non dà i tempi alla "dopo":** la casella propone la misura riuscita più recente che non ne ha persi, se c'è.
*   **La scelta sta tutta in `core`,** casella spuntata compresa, così è coperta dai test.

## Prova prima della TV

Sui bianchi delle catture già fatte, a finestre di 5 secondi o lunghe quanto il bianco se dura meno: la LG (`oggi-1`, `oggi-2`, `comando`, `inclinata`, `inclinata-2`, `storta`) deve dare 10/40/120; il QN90A in Film la scala di oggi. `storta` con la scala di oggi deve restare "zona non riempita".

**Esito (2026-12-29, dopo il codice; `gradlew :core:realCaptures`):**

*   **LG:** tutti i 60 bianchi delle 6 catture danno 10/40/120, `storta` compresa. Sfarfallio visto dalla prova: 3,6–4,3%, limite 3%. È più basso del 5,6–5,7% scritto per la LG perché `core` mette insieme le differenze di tutti i tempi validi, mentre lo script prende il tempo peggiore. **Il margine quindi è piccolo:** uno sfarfallio un po' più debole resterebbe sulla scala di oggi, ma passerebbe anche il controllo della misura intera, che fa lo stesso calcolo.
*   **QN90A, in Film e in Gioco:** 50 catture (71 con le copie scaricate dal telefono), tutte sulla scala di oggi, sfarfallio al massimo 0,34%. Un solo bianco con pochi frame: la prova chiede di ripetere.
*   **`storta`:** con la scala di oggi `core` dice "zona non riempita". Con 10/40/120 non c'è una cattura vera: lo dice un test con una traccia finta.
*   I bianchi della prova qui durano circa 5 secondi in tutto, quindi 4 utili: meno dei 5 dell'app.
*   **Numeri della gamma:** nessuno è cambiato, 81 catture (8283 numeri confrontati con lo script).
*   **Sul Find X9, senza TV:** aggiornamento sopra la versione vecchia con le misure salvate intatte, prova al buio rifiutata come "segnale troppo basso", tempi riusati da una misura di prima, rotazione, `gammaScale` nel CSV. **La prova riuscita su un bianco vero, sul telefono, è NON VERIFICATA.** I due testi cambiati dopo (durata della prova e della misura) sono stati riguardati sul telefono il 2026-12-30.

**Esito delle regole 10 e 11 (2026-12-30, dopo il codice; `gradlew :core:realCaptures`):**

*   **QN90A e monitor: tempi invariati** in tutte le loro catture e in tutte le misure salvate dell'app. Dove manca un grigio è il 20%, per "segnale basso": la regola non scatta, come deve.
*   **LG con 8,33/33,3/133:** le 6 catture portano a 10/40/120, come con la regola 9. In `storta`, rifiutata per "zona non riempita", tre grigi dicono "sfarfallio".
*   **Numeri della gamma:** 83 catture, 8489 numeri. Quelli che hanno sia `core` sia lo script sono tutti uguali; i 702 che ha solo lo script sono di 7 catture della LG che `core` rifiuta e lo script no.
*   **I casi parziali sono provati solo con tracce finte:** una cattura vera con pochi grigi scartati per sfarfallio non c'è.

## Limiti

*   Un telefono con meno di circa 6 frame RAW al secondo non arriva a 10 frame al tempo più corto in 5 secondi: direbbe sempre "pochi frame". Provato solo il Find X9 (circa 11,6).
*   Una TV con il bianco così scuro da stare sotto il 3% a 8,33 ms deve alzare la luminosità, anche se senza la prova la misura sarebbe riuscita.
*   Una TV vicina al 3% può anche perdere solo alcuni grigi: la misura resta, detta "parziale", e la successiva cambia tempi (regola 10). La media di pochi grigi può spostarsi: nelle copie di `oggi-1` con lo sfarfallio ridotto, 2,387 con 2 grigi e 2,368 con 1, contro 2,42 (terza revisione, simulazione).
*   La prova con l'app vera sulla LG è un'altra sera, con il via dell'autore: fino ad allora NON VERIFICATO.
