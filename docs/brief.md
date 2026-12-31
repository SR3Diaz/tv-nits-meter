# tv-nits-meter v1 — misurare i nits di una TV con la fotocamera del telefono

* **Author:** SR3Diaz
* **Date:** 2026-12-07
* **Stato:** approvato dall'autore il 2026-12-07 (CANCELLO 1), dopo un giro di revisione Goldfish (7 revisori).

## Overview

App Android open source (Kotlin + Camera2, GPLv3, nessun servizio Google, accettabile per F-Droid) che misura la luminanza di una TV in nits (cd/m²) con la fotocamera posteriore del telefono, senza colorimetro.

Principio: la fotocamera in RAW è un misuratore **di rapporti** lineare, non un luminanzimetro assoluto. Il riferimento assoluto lo dà la TV stessa: una patch HDR10 PQ che per standard vale 203 nits, letta con la TV in modalità accurata (Filmmaker). Tutto il resto si misura come rapporto rispetto a quella patch.

Per chi: appassionati che vogliono sapere quanto è luminosa la loro TV (finestre dall'1 al 100%, picco e "sustained", HDR10 e SDR) e confrontarla con le recensioni. Prova principale: Oppo Find X9 (camera 2) su Samsung QE50QN90A.

Uso: plug-and-play. Si copia un video sulla chiavetta USB, si preme Play sulla TV, si appoggia il telefono a 1–3 cm dallo schermo, e l'app riconosce le patch da sola.

## Analysis

**Cosa regge.** Tutti e 7 i revisori concordano che il principio è giusto: RAW come misura di rapporti, scala assoluta dalla patch a 203 nits della stessa TV. Questo elimina l'errore della fotocamera, che non si controlla, e lo sposta sul tracking PQ della TV, che si può almeno controllare dall'interno.

**Il punto debole principale (B2).** Il controllo 100/203 nits verifica la *forma* della curva PQ, non il *livello*. Una TV in Filmmaker che è il 15–20% troppo luminosa ovunque (luminosità HDR toccata, sensore di luce attivo, curva che "corre alta" come RTINGS nota sul QN90A) dà comunque il rapporto giusto. Nessun controllo interno lo vede. Conseguenza per l'onestà, adottata nel brief:
- **misurato:** il rapporto di ogni lettura rispetto alla patch a 203 nits della TV, con la ripetibilità calcolata dall'app;
- **stimato:** nits = rapporto × 203,7 (i nits esatti del codice 573), sempre con la frase "se la tua TV mostra correttamente 203 nits in Filmmaker";
- quando il controllo dei rapporti passa, l'app dice "forma della curva PQ coerente, livello assoluto non verificato". Il ±10–20% del report non compare mai: è una stima di chi ha fatto la ricerca, non una misura.

**Valori PQ verificati** (formula ST 2084, range limitato 10 bit, ricalcolati):

| Codice | 509 | 573 | 636 |
|---|---|---|---|
| Nits | 99,9 | 203,7 | 401,5 |

Il rapporto atteso 203/100 è **2,039** (non 2,03). Un passo di codice vicino a 203 nits vale circa l'1,1%.

**La costante k scade senza avvisare (B4).** k dipende da camera, dimensione e modalità RAW (binning), ISO reale, zona e canale misurati, metodo del livello del nero, versione del codice di misura, build del sistema operativo e spettro del bianco della TV. Ogni calibrazione salvata porta con sé questa "chiave di validità": se cambia qualcosa del codice o della camera, l'app rifiuta la calibrazione. Se cambia solo la build del sistema, suggerisce di ricontrollare. Un solo file JSON, nessuna libreria di database.

**Il guadagno nella formula reintroduce l'errore dell'ISO nominale (B6).** La formula diventa nits = k · (RAW − nero) / t, con ISO bloccato al valore base. Ogni frame il cui ISO, camera fisica o fuoco riportati differiscono dalla calibrazione viene scartato. (Durante il design è stato tolto il controllo su `POST_RAW_SENSITIVITY_BOOST`: la documentazione Android dice che non agisce sul `RAW_SENSOR`; eventuali guadagni nascosti li vede il test di linearità.)

**Sincronizzazione (B7).** Il calendario fisso scritto sia nel video sia nell'app sono due fonti di verità: una chiavetta con un video vecchio si desincronizza in silenzio. I codici a impulsi nelle pause nere aggiungono luce dove serve buio contro l'ABL. Il controllo dei rapporti non vale nelle modalità "Dynamic", dove i rapporti tra finestre sono proprio quello che si misura. Scelta adottata:
- le patch si trovano dalla traccia di luminanza (tratti stabili sopra il nero separati da nero), con 10 s iniziali per il passaggio della TV in HDR;
- il preambolo porta identificativo e versione della sequenza (anche solo come lunghezze delle pause); l'app rifiuta le sequenze sconosciute;
- un solo file "manifest" leggibile da macchina, letto dal generatore e copiato nell'app in fase di build;
- controllo dei rapporti solo sulle patch di calibrazione; nelle misure si controllano numero di patch, durate e stabilità;
- impulsi al massimo 3 al secondo, con avviso di fotosensibilità.

**Velocità del RAW (B8).** Un frame RAW a piena risoluzione su un sensore da 50 MP pesa circa 100 MB e può arrivare a pochi fps: "30 frame" potrebbero durare 6 s e appiattire il picco. Si usa il RAW binned predefinito, ogni frame viene ridotto subito a un riassunto (medie per canale, massimo, frazione saturata, profilo per righe) e chiuso. Ogni immagine si abbina al suo `CaptureResult` tramite `SENSOR_TIMESTAMP`. Durate di impulsi e segmenti si decidono dopo aver misurato il frame rate reale.

**Sfarfallio.** Il rolling shutter fa già la media: una zona alta che copre molti periodi PWM annulla lo sfarfallio dentro un singolo frame. Lo skew del rolling shutter e il profilo per righe danno la frequenza PWM; la calcola solo lo script della v0, non l'app (decisione A6). La durata dei frame varia leggermente, per non agganciarsi alla fase del PWM. Il coefficiente di variazione è un indicatore di qualità. Un sottosistema dedicato al banding solo se la prova v0 mostra instabilità.

**Linearità.** *(Cambiato nel giro 2 di revisione, decisione A1.)* Il fit segnale = a · (t + δ), su almeno 8× di escursione dei tempi, si fa solo nella prova v0, con tempi scelti apposta. Nell'app la scala ×4 lascia solo 2 gradini validi su una stessa luce, troppo pochi per un fit che possa fallire. Per questo l'app, in calibrazione e in misura, controlla che due gradini vicini diano lo stesso segnale entro il 2%. È lo stesso controllo che trova un errore costante sui tempi brevissimi (0,1–0,3 ms) usati per i picchi. Saturazione giudicata pixel per pixel rispetto al livello del bianco dinamico.

**Spettro.** k presa in Filmmaker e applicata a "Dynamic" o "Standard", più blu, porta un errore. L'app salva i rapporti R/G e B/G alla calibrazione e segnala le letture che se ne allontanano oltre una soglia. Così un errore "di pochi %, non quantificato" diventa un controllo che l'app esegue da sola.

**Le impostazioni della TV sono parte del prodotto.** Lista di controllo per marchio, salvata con la calibrazione e mostrata su ogni risultato: Filmmaker, tone mapping statico, luminosità HDR al massimo, Contrast Enhancer spento, cursore ST.2084 a 0, eco e sensore di luce spenti. Su Samsung le impostazioni HDR sono separate e vanno messe *mentre* il file HDR è in riproduzione.

**Ideal Final Result.** La TV calibra il telefono, e il telefono conta solo rapporti di fotoni. Un solo video verificato in CI descrive se stesso: versione della sequenza, blocco 100/203/400 con dentro la scansione di linearità, poi le finestre separate dal nero. L'app registra un riassunto per frame con l'esposizione riportata dalla camera. Una funzione pura e testata trova le patch e calcola i rapporti rispetto al 203 della TV. Ogni valore porta con sé la calibrazione, i controlli superati, l'eventuale scostamento di spettro e un codice di motivo. Nessun server, nessun numero da digitare. Il telefono che non riesce a produrre questa catena di prove non dà nessun numero, e una frase spiega perché.

## Goals vs. Non-Goals

* **In-Scope Goals:**
  - Cattura RAW_SENSOR (dimensione binned) della camera principale con esposizione e ISO manuali; rifiuto del dispositivo se mancano RAW, `MANUAL_SENSOR` o linearità, o se il mosaico non è Bayer (RGGB, GRBG, GBRG o BGGR; il Find X9 è BGGR, letto in M0).
  - Calibrazione per TV sulla patch PQ a 203 nits, con controllo 100/203/400 (rapporto atteso 2,039 e 3,94).
  - Tre video: `1-calibrazione.mp4` (metadati a 1000 nits, blocco 100/203/400, TV in Filmmaker), `2-misura-hdr10.mp4` (finestre al codice 940, metadati a 10000 nits, patch di controllo a 203 nits all'inizio), `3-misura-sdr.mp4`.
  - Misura delle finestre (proposta: 2/10/25/50/100% come RTINGS, più 1% e 5% se la v0 dice che reggono), picco e sustained. Sustained solo su 10% e 100%.
  - Video SDR (BT.709) con le stesse finestre.
  - Definizioni: **picco** = la media più alta su 3 frame validi consecutivi nei primi 3 s della patch; **sustained** = la media degli ultimi 5 s di una finestra di 32 s. Esposizione con una scala fissa di 4 tempi in progressione ×4, fissata per ogni video e mai cambiata durante la riproduzione (deciso durante il design, ×4 dopo la revisione; si riapre se la prova v0 dà meno di 10 frame utili nei primi 3 s di una patch).
  - Risultati per segmento: ogni finestra ha la sua validità e un codice di motivo fisso (non lineare, saturo, banding, ISO o camera cambiati, sincronia persa, versione sbagliata, spettro spostato), mostrato nell'app e nel CSV.
  - File di traccia per frame (tempo, esposizione e ISO riportati, camera attiva, nero e bianco, medie per canale, massimo, frazione saturata, banding, segmento assegnato). Serve come export CSV, allegato alle segnalazioni e dato di prova in CI; uno script Python ricalcola i nits dalla traccia.
  - Nucleo di misura in un modulo Kotlin puro (solo JVM), testato con un sensore RAW finto: nero, rumore, clipping, δ, banding PWM, frame persi.
  - Generatore dei pattern (Python/numpy → yuv420p10le → x265 Main10, BT.2020/PQ, mastering e MaxCLL costanti a 1000). La CI decodifica ogni file e verifica i codici Y esatti (573, 509, 636, 64) e Cb = Cr = 512, più i metadati con ffprobe. Versioni di ffmpeg e x265 bloccate, checksum pubblicati. Una sola tabella "codici ↔ nits" condivisa dai test Kotlin e dalla CI del generatore.
  - Soglie numeriche in un solo file di costanti usato dai test. Valori di partenza da confermare nella v0: linearità con pendenza log-log 1,00 ± 0,02 e residui sotto il 2% su almeno 8× di escursione dei tempi (solo nella v0; nell'app due gradini vicini entro il 2%, decisione A1); rapporto 2,039 ± 5%; dispersione di k su 3 giorni sotto il 3%; saturazione se più dello 0,1% dei pixel della zona supera il 70–80% di (bianco − nero).
  - Interfaccia: niente mirino (a 1–3 cm l'immagine è sfocata). Barra del livello di segnale, avviso di saturazione e indicazione di centratura calcolata dai quadranti del RAW. Schermo del telefono sempre acceso, errori segnalati con vibrazione o suono, durata totale mostrata prima di partire. Si consiglia un distanziale (nastro, tubo di cartone) e di allineare l'obiettivo, non il centro del telefono, al centro della finestra.
  - La parola "k" non compare nell'app: un pannello "Perché questo numero?" mostra il calcolo.
  - Lingue: inglese e italiano, con tutte le stringhe come risorse Android dal primo commit.
  - Schermata Compatibilità: legge le caratteristiche della camera e apre una issue GitHub precompilata tramite il browser, senza permesso INTERNET. Contiene solo marca, modello e caratteristiche della camera, in forma riassunta perché gli URL delle issue hanno un limite di circa 8 KB. C'è anche "copia negli appunti" per chi non ha GitHub. L'elenco dei telefoni provati sta solo nel README; l'app non ne contiene uno (deciso nella revisione del design, D4).
  - applicationId fissato ora. (Export e import delle calibrazioni tolti dall'ADR 0010: la calibrazione vale solo per la sessione.)

* **Out-of-Scope Non-Goals:**
  - Misura del nero; sensore di luce ambientale; modalità con esposizione automatica.
  - Teleobiettivo come ripiego.
  - Server, account, invio automatico dei dati.
  - ZXing e codici QR: non leggibili a 1–3 cm.
  - Lista di "marchi supportati": è supportato ciò che supera il test di linearità.
  - Sequenze doppie "1000" e "4000".
  - Correzione dei dati del vecchio prototipo come funzione dell'app (basta una nota nel README: vecchio × bianco SDR misurato / 160).

## Alternatives Weighed

- **k assoluta da ISO, tempo e apertura dichiarati.** Respinta dall'autore: secondo la letteratura l'ISO nominale sbaglia del 23–41%.
- **Ripiego con esposizione automatica bloccata e "precisione ridotta".** Respinto dall'autore: l'app misura solo con RAW e controllo manuale, altrimenti si rifiuta.
- **Modalità solo con il sensore di luce ambientale.** Respinta dall'autore: si misura solo con la fotocamera. Il README dirà che era l'unico controllo indipendente possibile.
- **Un file per patch, scelto a mano sulla TV.** Respinto dall'autore: deve essere il più plug-and-play possibile.
- **Calendario fisso più indice a impulsi nelle pause nere.** Respinto in revisione: due fonti di verità e luce dove serve buio. Sostituito da patch trovate dalla traccia di luminanza e da un ID di sequenza nel preambolo.
- **Sequenze doppie "1000" e "4000".** Rinviate: il blocco 100/203/400 dà più informazione con un solo video.
- **Mirino centrale sull'anteprima.** Respinto in revisione: a 1–3 cm l'immagine è sfocata, e un flusso di anteprima potrebbe non combinarsi con il RAW.
- **Metodo "null exposure" su JPEG del prototipo web (nullSearch, interpolate).** Sostituito. Del prototipo resta l'approccio di `test.js` (fotocamera finta) e la geometria delle finestre di `pattern.html` (lato = √area di ogni dimensione).
- **Database di k per modello di telefono** (prima voce: Find X9 dal monitor dell'autore). Respinto dall'autore per la v1: ripete il difetto del prototipo (ancora non verificata); il trasferimento tra esemplari dello stesso modello è stimato al 3–13% in letteratura; lo spettro del monitor è diverso da quello della TV; la calibrazione a 203 nits è già nello stesso video, quindi non costa passaggi in più.
- **Schermo di riferimento come fonte di k.** Respinto dall'autore: resta solo come controllo incrociato facoltativo.

## Key Decisions & Staging for Next Steps

**Decise:**
1. Solo fotocamera posteriore principale, RAW e controllo manuale, altrimenti rifiuto con spiegazione.
2. Ancora assoluta: patch PQ a 203 nits sulla stessa TV in Filmmaker, controllo 100/203/400.
3. Separazione onesta: rapporti "misurati", nits "stimati" con l'ipotesi dichiarata.
4. Formula senza guadagno; ISO base bloccato; frame scartati se i parametri riportati cambiano.
5. ~~Calibrazione salvata per telefono + TV, con chiave di validità e impronta di spettro, in un file JSON.~~ Sostituita dall'ADR 0010 (2026-12-09): la calibrazione vale solo per la sessione, con il telefono mai spostato, e non si riusa.
6. Un solo video, patch trovate dalla traccia di luminanza, ID di sequenza nel preambolo, un manifest condiviso.
7. Risultati per segmento con codici di motivo; file di traccia per frame.
8. Nessun permesso INTERNET, nessun server.

9. **Calibrazione con un video dedicato** (cambiata durante il design, 2026-12-07). Le finestre di misura sono al codice 940 con metadati a 10000 nits, quindi la calibrazione va fatta da un video separato con metadati a 1000 nits (blocco 100/203/400, TV in Filmmaker). Ogni sessione ha due passaggi, calibrazione e misura (ADR 0010). Il video di misura apre con una patch a 203 nits di controllo: se si allontana dalla calibrazione, l'app avvisa che la modalità altera i mezzitoni o che la calibrazione va rifatta. Nessun database di k nella v1; senza calibrazione su quella TV l'app non mostra nits.
10. **Schermo di riferimento solo come controllo incrociato facoltativo.** La persona inserisce i nits e la provenienza scegliendo da una lista fissa: strumento, report di fabbrica o scheda tecnica. L'app mostra lo scarto come "disaccordo tra ancore (include la differenza di spettro)" e non lo usa mai per calcolare i nits. Il monitor calibrato dell'autore è il primo caso di prova.
11. **La fisica si prova prima dell'app.** Il primo passo del piano è una prova senza app: video generato sulla TV (badge HDR, sovrimpressioni, ripresa) più DNG scattati con un'app esistente (o un'app minima "cattura N DNG") e analizzati al PC (linearità, rapporto 2,039, banding, frame rate, dispersione di k). Segue la decisione sì/no. L'ordine proposto dai revisori:
    - **M0:** repo con `.gitignore`, CI, generatore minimo, controllo del badge HDR sul QN90A;
    - **M1:** prova v0 con DNG, poi decisione sì/no;
    - **M2:** nucleo di misura Kotlin puro;
    - **M3:** calibrazione e misura avviate a mano;
    - **M4:** riconoscimento automatico delle patch, picco e sustained;
    - **M5:** validazione sul QN90A con soglie fissate prima;
    - **M6:** compatibilità, README, pubblicazione.

    *Aggiornato dall'ADR 0020 (2026-12-15):* dopo la M5 viene la **M5b** (gamma SDR e regolazione del Game mode), poi una **M6 ridotta** (`/ponytail-audit`, README in inglese, APK firmato con backup della chiave, repository pubblico, release beta `v0.9.0-beta` su GitHub), poi il post su AVS Forum. IzzyOnDroid e F-Droid dopo.

    Il dettaglio si decide nella fase di piano.
12. **`key.pem` e `cert.pem` fuori dal repository**: esclusi con `.gitignore` prima di creare il repository.

**Da sapere prima della M5:**
- Il valore in nits del monitor dell'autore: chi l'ha misurato, con quale strumento e con quali impostazioni.

**Da misurare sul dispositivo (nessun revisore può saperlo):**
- frame rate RAW e combinazioni di flussi del Find X9;
- presenza su ColorOS dei metadati di skew del rolling shutter e di nero dinamico;
- se il pacchetto della nuova app vede la camera 2;
- frequenza PWM del QN90A;
- il lettore USB Samsung: passaggio in HDR, sovrimpressioni, ripresa della riproduzione, HEVC lossless accettato o no;
- taglia della TV recensita da RTINGS;
- insidie delle build riproducibili per F-Droid.

**Validazione sul QN90A:** ~~confrontare (rapporto misurato × l'uscita a 203 nits misurata da RTINGS) con il picco di RTINGS~~. *Sostituita dall'ADR 0020 (2026-12-15):* niente RTINGS, che misura un altro esemplare, al lancio, con un'altra taglia e un altro firmware. La M5 valida con la ripetibilità tra 2–3 giorni diversi, la forma PQ dei rapporti e la coerenza tra le finestre. Confronto assoluto solo con un colorimetro in prestito; il monitor a 250 nits di fabbrica è solo un riferimento STIMATO.

**Rischio principale:** anche quando tutti i controlli passano, la scala assoluta dipende da quanto bene la TV mostra 203 nits. Solo uno strumento di riferimento può verificarlo, e le etichette dell'app lo dicono.

## Idee future (dopo la v1)

Idee annotate, non decise e non in nessuna milestone. Si valutano dopo la v1, in quest'ordine. Lo scopo comune (ADR 0010): Filmmaker è il riferimento della sessione, e le altre modalità si misurano e si regolano rispetto a lui senza muovere il telefono. Servono video nuovi nel `patterns/manifest.json` (scala di grigi SDR per gamma e regolazione, patch rossa, verde e blu per la saturazione): non si fanno ora.

*Aggiornato dall'ADR 0020 (2026-12-15):* le voci 1 e 2 diventano la milestone **M5b**, prima della release pubblica, con il progetto scritto e approvato prima del codice. La voce 3 resta dopo la release.

1. **Regolazione del Game mode in SDR** (proposta dell'autore, 2026-12-09; la prima da fare). L'utente sceglie un bianco obiettivo in nits e una gamma (per esempio 2,2). Un video SDR breve mostra il bianco e una scala di grigi dal 10 al 90%. L'app mostra:
   - i nits del bianco, STIMATI;
   - la curva della gamma grigio per grigio, MISURATA (solo rapporti), confrontata con l'obiettivo.

   L'utente cambia Luminosità e Contrasto, rimisura e ripete. In Game mode Luminosità e Contrasto cambiano la forma della curva, non solo il bianco: per questo serve la curva intera e non il solo bianco. Comprende la misura della gamma della voce 2. Limiti:
   - i grigi sotto il 20% sono meno precisi per il bagliore;
   - niente bilanciamento del bianco;
   - serve una scala dei tempi propria: con gamma 2,2 il grigio al 10% vale circa 1/160 del bianco, molto più in basso della copertura della scala HDR.

2. **Misura della gamma in SDR** (proposta dell'autore, 2026-12-09). Si fa prima della saturazione perché riusa quasi tutto: video SDR, cattura RAW, scala dei tempi, rapporti di luminanza. Una scala di grigi fotografata in RAW; la gamma si ricava dai rapporti di luminanza tra i gradini. Solo SDR e solo luminanza, niente bilanciamento del bianco. Limiti:
   - i grigi scuri sotto circa 60 nits stanno fuori dalla copertura dichiarata (design, sezione 4), quindi la parte bassa della curva non si misura;
   - vicino al nero pesa il bagliore (glare) tra telefono e schermo, che la v1 non quantifica.

3. **Confronto di saturazione tra due modalità della TV** (proposta dell'autore, 2026-12-08). Patch rossa, verde e blu, fotografate in RAW nella modalità da provare (per esempio Game) e in Filmmaker, con telefono e posizione invariati. Il risultato è solo relativo: "X% più saturo di Filmmaker". Niente coordinate di colore assolute e niente bilanciamento del bianco. Punti da chiarire prima del design:
   - quale numero chiamare "saturazione" nei canali RAW (per esempio il rapporto tra il canale dominante e gli altri due);
   - i canali della camera non sono uno spazio colore standard, quindi il rapporto vale per quel telefono e non si traduce direttamente in saturazione percepita;
   - controlli come per i nits: stessi parametri della camera in entrambe le catture e niente pixel saturi.
