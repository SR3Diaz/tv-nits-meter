# tv-nits-meter v1 — misurare i nits di una TV con la fotocamera del telefono

*   **Author:** SR3Diaz
*   **Status:** Approved (CANCELLO 2, 2026-12-08; giri 1 e 2 di revisione applicati)
*   **Date:** 2026-12-08

--------------------------------------------------------------------------------

## Glossario

**Misura**
*   **nits**: candele per metro quadro (cd/m²), l'unità della luminanza di uno schermo.
*   **PQ**: la curva di trasferimento HDR10 (SMPTE ST 2084). Ogni codice del segnale corrisponde a un numero preciso di nits.
*   **Tracking PQ**: quanto la TV rispetta davvero la curva PQ, cioè se al codice di 203,7 nits mostra davvero 203,7 nits.
*   **Patch**: un'immagine fissa del video di prova, per esempio un rettangolo bianco su nero.
*   **Finestra al p%**: una patch con un rettangolo bianco centrato su sfondo nero che occupa il p% dell'area dello schermo.
*   **Segmento**: un pezzo del video elencato nel manifest (una patch con la sua durata, oppure il nero, oppure il preambolo).
*   **Picco** e **sustained**: la luminanza nei primi 3 s di una patch, e quella degli ultimi 5 s di una patch da 32 s.
*   **ABL** (Automatic Brightness Limiter): la TV abbassa la luce delle patch grandi o lunghe per limitare il consumo.
*   **PWM**: la retroilluminazione che si accende e si spegne molto in fretta; la fotocamera la vede come sfarfallio o come bande.
*   **S**: il segnale normalizzato di un frame RAW, cioè quanto è luminosa la zona misurata per unità di tempo di esposizione (sezione 2).
*   **k**: la costante che converte S in nits, ricavata dalla calibrazione: k = 203,7 / S_203.
*   **Fondo scala**: il valore massimo che il sensore può registrare, cioè (bianco − nero).
*   **DN**: un'unità del valore grezzo di un pixel RAW.
*   **EV**: un raddoppio della luce o del tempo di esposizione. ±2 EV vuol dire da un quarto a quattro volte.
*   **Gradino**: uno dei 4 tempi di esposizione che il telefono alterna durante un video.
*   **Scala di esposizioni**: l'insieme dei 4 gradini, ognuno 4 volte più lungo del precedente. Nel documento "scala" vuol dire solo questo.

**Persone, apparecchi e regole**
*   **Find X9**: Oppo Find X9 (CPH2797), il telefono dell'autore e primo banco di prova. Le app esterne vedono la sua camera principale come camera con ID 2.
*   **QN90A**: Samsung QE50QN90A, la TV dell'autore (mini-LED, 50").
*   **Regole O1–O4** (da `CONSTRAINTS.md`):
    *   **O1:** ogni numero mostrato passa da un tipo che porta l'etichetta MISURATO o STIMATO e la fonte della calibrazione.
    *   **O2:** i nits sono sempre STIMATI; solo i rapporti sono MISURATI.
    *   **O3:** nessuna accuratezza dichiarata senza dati in `docs/validation/`.
    *   **O4:** il README dichiara che il codice è scritto con l'IA.
*   **CANCELLO**: un punto in cui il lavoro si ferma finché l'autore non approva.
    *   **CANCELLO 1:** brief approvato.
    *   **CANCELLO 2:** questo documento approvato.
    *   **CANCELLO 3:** fine di ogni milestone.
    *   **CANCELLO 4:** prima di creare un repository su GitHub e prima di ogni push.
*   **v0**: la prova senza app (video sulla TV, piccola app di cattura usa e getta, analisi al PC). Coincide con la milestone M1.
*   **Milestone**: M0–M6, elencate all'inizio del Detailed Implementation Plan.
*   **CI**: i controlli automatici che GitHub esegue a ogni push.
*   **TDD**: scrivere prima il test che fallisce, poi il codice che lo fa passare.
*   **Keystore**: il file con la chiave che firma l'APK di release. Se si perde, gli aggiornamenti non si installano più sopra la versione vecchia.

**Decisioni dell'autore** (prese durante la revisione)
*   **D1:** alla prima calibrazione la scala si centra con una stima da ISO e apertura; con una k già salvata si centra su quella.
*   **D2:** le patch si riconoscono nell'ordine in cui arrivano, senza orologio.
*   **D3:** l'avviso sui mezzitoni (c) compare una volta in cima ai risultati; l'avviso sullo spettro compare accanto alla singola finestra.
*   **D4:** la ripetibilità (G4) resta un obiettivo; l'elenco dei telefoni provati sta solo nel README, senza un file nell'app.
*   **A1:** in calibrazione la linearità si controlla come nelle finestre (gradini vicini); il fit su ≥ 8× si fa solo nella v0.
*   **A2:** la copertura dichiarata è di circa 36–3840 nits (60–3840 prima dell'ADR 0011).
*   **A3:** segmenti vicini hanno durate diverse, così uno slittamento si vede subito.
*   **A4:** la piccola app di cattura della v0 è usa e getta e sta in `tools/v0/capture/`.
*   **A5:** i controlli di Lint che dipendono dalla rete sono spenti per nome, con un ADR.
*   **A6:** la frequenza PWM la calcola solo lo script della v0, non l'app.

## Overview

tv-nits-meter è un'app Android open source (Kotlin + Camera2, GPLv3, senza servizi Google) che misura quanta luce emette una TV, in nits, con la fotocamera posteriore del telefono e senza colorimetro.

La fotocamera non è un luminanzimetro: non sa quanti nits vede. Però, a esposizione fissa, il valore dei pixel RAW è proporzionale alla luce. L'app la usa quindi solo per misurare **rapporti**. Il riferimento assoluto lo fornisce la TV. Un video HDR10 di calibrazione generato dal progetto mostra una patch che per standard (SMPTE ST 2084, ITU-R BT.2408) vale 203 nits. Letta con la TV nella sua modalità di riferimento (Film o Movie, ADR 0022), quella patch fissa la scala dei nits, e ogni finestra misurata dopo viene espressa come multiplo di essa.

Il progetto ha quattro parti:
*   un generatore di video di prova (Python + ffmpeg/x265);
*   la prova senza app: una piccola app di cattura usa e getta e uno script per il PC;
*   un nucleo di calcolo in Kotlin puro testato senza telefono;
*   l'app Android che cattura i frame RAW e mostra i risultati.

## The Problem

Chi vuole sapere quanto è luminosa la propria TV oggi ha tre strade, e nessuna funziona per un appassionato senza strumenti:

1. **Comprare o farsi prestare un colorimetro.** Costa da 200 € in su ed è uno strumento in più da imparare.
2. **Fidarsi delle recensioni** (RTINGS e simili). Misurano un esemplare, spesso di un'altra taglia, in modalità e con impostazioni che non sono le tue.
3. **Usare un'app che "misura" con la fotocamera.**
    *   Le app esistenti, e il prototipo web di questo progetto, partono da un'ancora non verificata.
    *   Il prototipo assumeva che il bianco SDR fosse 160 nits perché lo diceva un forum. I suoi ~400 e ~624 nits sul QN90A sono quindi sbagliati di una percentuale che nessuno conosce.
    *   Senza calibrazione individuale e RAW, gli smartphone sbagliano la luminanza del 20–58% ([Sensors 2024](https://www.mdpi.com/1424-8220/24/21/6936)).
    *   L'ISO nominale da solo sbaglia del 23–41% ([misure DxOMark raccolte da Photons to Photos](https://photonstophotos.net/Investigations/DxOMark_ISO_Sensitivities.htm)).

**La soluzione proposta** sposta il problema. Il telefono non deve sapere i nits assoluti. Deve solo misurare rapporti in modo lineare, e questo a esposizione fissa si può verificare. Il riferimento assoluto lo dà l'unico segnale consumer che codifica nits assoluti: il PQ HDR10 ([ITU-R BT.2408](https://www.itu.int/dms_pub/itu-r/opb/rep/R-REP-BT.2408-7-2023-PDF-E.pdf)), mostrato dalla stessa TV, con lo stesso spettro di luce, in una modalità che lo rispetta.

**Il limite che resta, e che il prodotto dichiara.**
*   La scala assoluta è giusta solo se la TV mostra correttamente 203 nits in Film (Movie) (ADR 0022).
*   Nessun controllo interno può verificarlo. Il controllo 100/203/400 vede se la *forma* della curva è sbagliata, non se l'intera curva è più alta o più bassa.
*   Per questo i rapporti sono "misurati" e i nits sono sempre "stimati", con l'ipotesi scritta accanto.

## Goals

*   **G1 — Prima la fisica (v0).** Prima di scrivere l'app, una prova senza app risponde con numeri a queste domande. Il video generato si riproduce sul QN90A; i frame si catturano con la piccola app usa e getta e si analizzano al PC. I criteri PASS/FAIL sono nel gruppo 2 del piano.
    *   il lettore USB del QN90A entra in HDR10 con i nostri file?
    *   il RAW della camera principale del Find X9 è lineare su almeno 8× di escursione dei tempi, fino ai tempi più brevi della scala?
    *   il rapporto 203/100 vale 2,039 ± 5%?
    *   c'è banding ai tempi di 0,1–2 ms?
    *   quanti frame RAW al secondo dà il telefono?
    *   quanto varia S_203 tra calibrazioni di fila nella stessa sessione, e quanto dopo un rimontaggio del telefono? (ADR 0010)

    Se una risposta è negativa, il progetto si ferma o cambia prima di aver scritto l'app.
*   **G2 — Misura completa.** Su un telefono idoneo, l'app restituisce per ogni finestra dei video di misura HDR10 e SDR (1, 2, 5, 10, 25, 50, 100% di area, salvo Q4) un valore di **picco**, e per le finestre al 10% e al 100% anche un valore **sustained**. Ogni valore è dato come rapporto MISURATO rispetto alla patch a 203 nits della calibrazione e come nits STIMATI, dentro la copertura dichiarata (sezione 4).
*   **G3 — Plug-and-play.** Ogni passaggio chiede: scegliere la TV nell'app, premere Calibra o Misura, premere Play sulla TV, appoggiare il telefono con il distanziale. Poi, **durante il video, zero tocchi**. Ogni sessione ha due passaggi: il video di calibrazione (circa 70 s, TV in Film o Movie, ADR 0022) e il video di misura (circa 3 minuti), senza spostare il telefono tra i due. La calibrazione vale solo per quella sessione (ADR 0010). La durata è mostrata prima di iniziare.
*   **G4 — Ripetibilità dichiarata.** (Confermata dall'autore, D4.) Con tre o più misure della stessa finestra, nella stessa modalità e in giorni diversi, sullo stesso telefono e sulla stessa TV, l'app mostra la dispersione dei rapporti. Si calcola dalle intestazioni dei CSV già salvati (sezione 9). Obiettivo di partenza: sotto il 3%, da confermare con la v0.
*   **G5 — Onestà automatica.** Ogni numero mostrato o esportato porta l'etichetta MISURATO o STIMATO, la calibrazione da cui deriva e il suo codice di motivo (regola O1). `OK` vuol dire che tutti i controlli sono superati. Se manca un anello della catena, cioè linearità, calibrazione valida, sincronia o abbastanza frame, quella finestra non ha numero ma un codice di motivo diverso da `OK`.
*   **G6 — Rifiuto chiaro.** Su un telefono senza RAW o senza controllo manuale l'app non misura e lo spiega in una frase. Se il RAW risulta non lineare durante la calibrazione, la calibrazione viene rifiutata con il motivo. La persona può inviare le caratteristiche della camera con una issue GitHub precompilata, che contiene solo marca, modello, versione di Android e dati della camera.
*   **G7 — Pattern verificati.** Ogni video pubblicato è generato in CI e decodificato prima di uscire. I suoi codici Y e i metadati vengono confrontati con il manifest, e i codici del manifest con un'implementazione PQ indipendente.
*   **G8 — Pubblicabile su F-Droid.** Niente dipendenze proprietarie, niente permesso INTERNET, build riproducibile.

## Non-Goals

*   **Accuratezza assoluta dichiarata.** Senza uno strumento di riferimento l'app non scrive mai "accurato al ±X%". Le stime della ricerca (±10–20%) non compaiono.
*   **Misura del nero e del contrasto.** Il riflesso dentro l'obiettivo (veiling glare) domina vicino al nero, e sugli OLED il nero vero non è misurabile così.
*   **Sensore di luce ambientale**, in qualunque forma.
*   **Ripiego con esposizione automatica** sui telefoni senza RAW o controllo manuale.
*   **Teleobiettivo e altre camere.** Solo la camera posteriore principale.
*   **Database di *k* per modello di telefono** e qualunque numero mostrato senza una calibrazione fatta sulla stessa TV con lo stesso telefono.
*   **Schermo di riferimento come fonte di *k*.** Resta un controllo incrociato facoltativo.
*   **Server, account, invio automatico di dati.**
*   **Colore, gamut, saturazione.** Si misura solo la luminanza. (La gamma SDR entra nella M5b, ADR 0020.)
*   **Riproduzione dei pattern dal telefono** (cast, HDMI). Il video si riproduce dalla chiavetta USB con il lettore della TV.
*   **Correzione dei dati del vecchio prototipo dentro l'app.** Basta una nota nel README: vecchio valore × (bianco SDR misurato con la v1 nelle stesse impostazioni / 160).

## Open Questions

*   **Q1 — Lettore USB del QN90A.** *Chiusa in M0 (2026-12-08):* con un clip di prova lossless e uno con perdita, tutti e due entrano in HDR10 (badge visto), senza sovrimpressioni sopra la patch e senza richiesta di ripresa. HEVC lossless accettato. I metadati HDR stanno nel flusso HEVC; il contenitore MP4 non ha i box `colr`, `mdcv` e `clli`, e il QN90A non ne ha bisogno.
*   **Q2 — Find X9 in RAW.** Qual è il frame rate RAW alla dimensione scelta? Quali combinazioni di flussi accetta? Su ColorOS ci sono lo skew del rolling shutter e il livello del nero dinamico? Il pacchetto di una nuova app vede la camera 2? *Chiusa in M1 (2026-12-09, v0):* 15 frame al secondo fissi (66,7 ms) anche con esposizioni di 50 ms; la sessione con il solo flusso RAW è accettata; nero dinamico presente (64), skew assente; la camera 2 è visibile al pacchetto nuovo.
*   **Q3 — Frequenza PWM del QN90A** alle luminosità usate. La misura lo script della v0 (A6). *Risposta parziale in M1:* periodo di 219 righe del sensore in tutte le catture (MISURATO); in hertz NON CALCOLATA, perché manca lo skew del rolling shutter. Banding fino al 29% a 1,25 ms sulle finestre all'1% e al 2%, con CV sotto lo 0,1% (voce D3 del report v0).
*   **Q4 — Finestre all'1% e al 5%.** A 1–3 cm riempiono la zona misurata? Se la v0 dice di no, si tolgono. *Chiusa in M1:* sì con il telefono centrato (s5: scarto dei quadranti 2,8% e 2,0%); con il telefono fuori centro il bordo dell'1% entra nella zona e la finestra prende `NON_RIEMPITA`. Restano; la mira è la voce D2 del report v0.
*   **Q5 — Monitor di riferimento dell'autore.** Da dove viene il suo valore in nits: strumento, impostazioni, data? *Chiusa il 2026-12-15 (ADR 0020):* 250 nits dalla scheda tecnica (valore "tipico" del S24F350, minimo 200; nella M5 risultato non un report di fabbrica dell'esemplare); vale solo come riferimento STIMATO.
*   **Q6 — RTINGS.** Quale taglia del QN90A ha misurato? *Non serve più (ADR 0020):* la M5 non si confronta con RTINGS.
*   **Q7 — Build riproducibili F-Droid.** Quali insidie ci sono con la versione di Gradle e dell'Android Gradle Plugin scelta?
*   **Q8 — Identificativo dell'app.** *Chiusa il 2026-12-08:* l'autore conferma `sr3diaz` come nome GitHub, quindi l'identificativo è `io.github.sr3diaz.tvnitsmeter` e non si cambia più. Dallo stesso nome dipende l'indirizzo `<repo>` delle segnalazioni (sezione 10).

## Critical User Journeys (CUJs)

### CUJ 1: Prima calibrazione e misura HDR10 (G2, G3, G5)

*   **Given**:
    *   telefono idoneo;
    *   i tre video del progetto copiati su una chiavetta USB;
    *   un **distanziale**: un rotolo di cartone o un bicchiere di carta senza fondo, lungo 2–3 cm, messo attorno all'obiettivo. Fissa distanza e angolo e tiene fuori la luce della stanza;
    *   TV accesa, inizio di una sessione: ogni sessione comincia con la calibrazione (ADR 0010).
*   **When**:
    1.  La persona crea la TV nell'app (nome libero, marca da una lista).
    2.  Avvia `1-calibrazione.mp4` sulla TV e lo mette subito in pausa. Su Samsung le impostazioni HDR si vedono solo con un contenuto HDR in riproduzione.
    3.  Con il video in pausa, segue la lista di controllo per quella marca (sezione 7) e la conferma nell'app.
    4.  Preme Calibra nell'app, appoggia il telefono allo schermo con il distanziale, riporta il video all'inizio e preme Play.
    5.  A calibrazione riuscita, l'app chiede di avviare `2-misura-hdr10.mp4`. La persona preme Misura e Play senza spostare il telefono.
*   **Then**:
    1.  Dal video di calibrazione l'app riconosce preambolo e ID della sequenza e ricava la calibrazione dal blocco 100/203/400.
    2.  La controlla: rapporti tra le patch (altrimenti `FORMA_PQ`) e accordo tra gradini vicini (altrimenti `NON_LINEARE`).
    3.  Se i controlli passano, la tiene per la sessione. Se un controllo fallisce, la sessione non ha calibrazione e l'app mostra il motivo; per `FORMA_PQ` indica anche l'impostazione della TV da controllare. In tutti e due i casi salva il CSV di traccia.
    4.  Dal video di misura confronta la patch di controllo a 203 nits con quella della calibrazione (indicatore c) e mostra il rapporto. Poi misura le finestre e mostra per ognuna il picco e, dove previsto, il sustained, in rapporto e in nits stimati.

### CUJ 2: Misura di un'altra modalità della stessa TV (G2, G4)

*   **Given**: una calibrazione riuscita in questa sessione, con il telefono mai spostato dopo la calibrazione (ADR 0010).
*   **When**: la persona mette la TV in un'altra modalità (es. "Dinamico"), la scrive nell'app come "modalità misurata" e riproduce il video di misura.
*   **Then**:
    *   L'app usa la calibrazione della sessione, e la modalità misurata finisce nell'intestazione del CSV della misura (sezione 9).
    *   L'indicatore c appare come risultato ("in questa modalità la patch a 203 nits vale 1,4× la calibrazione"). L'avviso "ricalibra" compare solo se, **nella stessa modalità**, c si sposta più del 5% rispetto alla prima misura fatta in quella modalità (sezione 2). L'avviso compare una volta sola, in cima ai risultati (D3).
    *   Se il rapporto R/G o B/G di una finestra si allontana di oltre il 5% da quello della calibrazione (soglia provvisoria), compare l'avviso "spettro diverso dalla calibrazione" accanto a quella finestra (D3).
    *   Con il video SDR il percorso è lo stesso, ma senza la patch di controllo: nel video SDR c non esiste.

### CUJ 3: Telefono non idoneo (G6)

*   **Given**: il telefono non espone RAW, `MANUAL_SENSOR` o un mosaico Bayer (RGGB, GRBG, GBRG o BGGR) sulla camera posteriore principale.
*   **When**: la persona apre l'app.
*   **Then**: l'app non offre la misura. Dice in una frase cosa manca e propone "Segnala il tuo telefono": apre nel browser una issue GitHub precompilata con marca, modello e caratteristiche della camera, oppure le copia negli appunti. Un RAW non lineare invece non si vede all'apertura: emerge alla prima calibrazione, che viene rifiutata con il motivo `NON_LINEARE` e lo stesso invito a segnalare.

### CUJ 4: Controllo incrociato con uno schermo di riferimento (G5)

*   **Given**: una calibrazione riuscita nella sessione e uno schermo di cui la persona conosce la luminanza del bianco a schermo pieno.
*   **When**:
    1.  La persona sceglie "Controllo con schermo di riferimento".
    2.  Inserisce i nits e ne sceglie la provenienza: strumento, report di fabbrica o scheda tecnica.
    3.  Appoggia il telefono con il distanziale sullo schermo bianco.
*   **Then**:
    *   L'app cattura per 5 s con la scala di esposizioni della misura.
    *   `core` calcola lo scarto = (k·S − nits dichiarati) / nits dichiarati, come `Value` STIMATO.
    *   L'app lo mostra come "disaccordo tra ancore (include la differenza di spettro)" e lo scrive nell'intestazione del CSV del controllo.
    *   Non cambia nessun numero già misurato.
    *   Alla fine del controllo, riuscito o no, la calibrazione della sessione si cancella: il telefono si è spostato. Per misurare si ricalibra (ADR 0019).

### CUJ 5: Misura senza calibrazione della sessione (G5)

*   **Given**: l'app è stata chiusa, oppure il telefono è stato spostato o rimontato dopo la calibrazione.
*   **When**: la persona avvia una misura.
*   **Then**: l'app non riusa calibrazioni di altre sessioni (ADR 0010). Chiede di rifare la calibrazione in Film (Movie); senza, le finestre prendono `CALIBRAZIONE_ASSENTE`.

## Technical Plan (Architecture)

### 1. Le parti e il flusso dei dati

```text
 patterns/ (Python, gira in CI)                tools/v0/ (M1, fuori dall'app)
 manifest.json ─► gen.py ─► ffmpeg/x265         capture/: piccola app usa e getta ─► CSV + DNG
        │             │                          analyze_dng.py: fit ≥ 8×, rapporti, banding,
        │             ▼                          fps, frequenza PWM
        │      1-calibrazione.mp4, 2-misura-hdr10.mp4, 3-misura-sdr.mp4 ─► USB ─► TV
        │             │ verify.py: decodifica e confronta con il manifest   │ luce
        ▼ (copiato in fase di build)                                         ▼
 app/ (Android)                                                   fotocamera del telefono
  Camera2: RAW_SENSOR, scala fissa di esposizioni ─► Image + TotalCaptureResult
        │ (abbinati per SENSOR_TIMESTAMP; copiata la sola zona di misura)
        ▼
 core/ (Kotlin puro, test JVM)
  reduce(): pixel della zona + metadati ─► FrameSummary
  accept(): scarta i frame con parametri diversi dalla sessione
  segment(): traccia di FrameSummary + manifest ─► patch riconosciute
  calibrate(): blocco 100/203/400 ─► Calibration (della sessione)
  measure(): patch + Calibration ─► Reading (rapporto MISURATO, nits STIMATI, motivo)
        │
        ▼
 app/: schermate, salvataggio JSON e CSV, export con il selettore di file di sistema
```

Nel codice (M2) le funzioni si chiamano `Frame.reduce`, `Acceptance.check`, `Segmenter.segment`, `Calibration.from` e `Measurement.measure`.

In `core` stanno anche la scelta della scala di esposizioni, la ripetibilità (G4) e lo scarto del controllo incrociato (CUJ 4).

*   **`core/`** è un modulo Kotlin per la JVM, senza dipendenze Android. Contiene **tutta** la logica che produce o scarta un numero (regola di `CONSTRAINTS.md`), compreso il formato dei file JSON e CSV. Riceve dati semplici, cioè array di pixel e metadati come numeri, e restituisce dati semplici.
*   **`app/`** apre la fotocamera, imposta la scala calcolata da `core`, passa i pixel a `core`, mostra lo stato e legge e scrive i file. Non prende decisioni sui numeri.
*   **`patterns/`** contiene il manifest, unica fonte di verità delle sequenze, il generatore e la verifica dei video.
*   **`tools/v0/`** contiene la piccola app di cattura della v0 e lo script di analisi. Lo script resta come strumento di diagnosi: legge i DNG e il CSV di traccia dell'app.

L'app lavora in due modalità, scelte dalla persona con i pulsanti **Calibra** e **Misura**. Per ciascuna la scala di esposizioni è fissata prima di partire e non cambia durante il video (sezione 4), quindi l'app non deve sapere in tempo reale a che punto della sequenza si trova. Le patch si riconoscono alla fine, sulla traccia completa. Il manifest (`patterns/manifest.json`) è copiato nell'app al momento della build. Se l'ID della sequenza letto dal preambolo non è nel manifest dell'app, o non è il video giusto per il pulsante premuto, la misura si ferma con `VIDEO_NON_VALIDO`.

### 2. Formule

**PQ (SMPTE ST 2084), range limitato 10 bit.** Costanti: m1 = 2610/16384, m2 = 2523/4096 × 128, c1 = 3424/4096, c2 = 2413/4096 × 32, c3 = 2392/4096 × 32.

- dal codice ai nits: E = (D − 64) / 876; L = 10000 × ( max(E^(1/m2) − c1, 0) / (c2 − c3 · E^(1/m2)) )^(1/m1)
- dai nits al codice: Y = (L/10000)^m1; E = ((c1 + c2·Y) / (1 + c3·Y))^m2; D = round(64 + 876·E)

| Nits nominali | 100 | 203 | 400 | 1000 | 4000 | 10000 |
|---|---|---|---|---|---|---|
| Codice Y (Cb = Cr = 512) | 509 | 573 | 636 | 723 | 855 | 940 |
| Nits esatti del codice | 99,9 | **203,7** | 401,5 | 1004,2 | 4014,7 | 10000 |

Il calcolo usa i **nits esatti del codice** (203,7), non il valore nominale (203). In questo modo l'arrotondamento del codice non aggiunge alcun errore. I rapporti attesi sono 203,7/99,9 = **2,039** e 401,5/203,7 = **1,971**.

**Segnale normalizzato di un frame.** Per ogni frame accettato:

S = media sulla zona di misura di (RAW_G − nero_G) / t

- RAW_G sono i pixel verdi, cioè i due canali G del mosaico Bayer mediati. La loro posizione nella cella 2×2 dipende da `SENSOR_INFO_COLOR_FILTER_ARRANGEMENT` (il Find X9 è BGGR, letto in M0);
- nero_G è il livello del nero del frame: `SENSOR_DYNAMIC_BLACK_LEVEL` se presente, altrimenti `SENSOR_BLACK_LEVEL_PATTERN`. La traccia registra quale dei due;
- t è il tempo di esposizione **riportato** in `CaptureResult.SENSOR_EXPOSURE_TIME`, non quello richiesto. Secondo la documentazione ufficiale, se il sensore non può usare esattamente il tempo richiesto lo accorcia al valore possibile più vicino, e il valore usato si legge solo nel risultato.

Il guadagno non compare nella formula. L'ISO resta fisso al valore minimo di `SENSOR_INFO_SENSITIVITY_RANGE`, e ogni frame con un `SENSOR_SENSITIVITY` riportato diverso viene scartato. Così l'ISO nominale non entra mai nel calcolo dei nits.

S di una finestra, e allo stesso modo S_203, è la media degli S dei frame validi, già divisi ciascuno per il proprio t (ADR 0012, regole provate nella v0):
*   contano solo i **gradini pieni**, con almeno il 90% di frame validi: un gradino sul bordo della zona valida lascia entrare solo i frame più luminosi (+1,3% su S nella v0);
*   si parte **1 s dopo l'inizio** della patch: prima ci sono la rampa e il lampo di accensione della TV (fino al +46% sulle patch di calibrazione del QN90A);
*   l'**ultimo frame** della patch non conta: è a cavallo dello spegnimento, esposto in parte.

S_203 è quindi la media dal secondo 1, non il picco (D1 della v0): le finestre del video di misura hanno il picco entro lo 0,8% da S, e il rapporto non si sposta.

**Calibrazione e misura.**
- S_203 è il segnale della patch a 203,7 nits nel video di calibrazione, con la TV in Film (Movie) (ADR 0022). È salvato nella calibrazione insieme a k = 203,7 / S_203.
- rapporto (MISURATO): r_x = S_x / S_203, cioè la finestra misurata rispetto alla patch a 203 nits della calibrazione, nella stessa sessione, senza spostare il telefono (ADR 0010);
- nits (STIMATI): L_x = r_x × 203,7 = k · S_x, con l'ipotesi "se la TV mostra 203,7 nits correttamente in Film (Movie)".

**Indicatore dei mezzitoni c (MISURATO, solo HDR10).** c = S_203,misura / S_203, dove S_203,misura è la patch di controllo all'inizio del video di misura HDR10. Nel video SDR c non esiste. c mescola tre effetti che l'app non può separare:
1. i metadati a 10000 nits del video di misura, che spingono molte TV a comprimere i mezzitoni anche nella modalità di riferimento (sul QN90A, in Film: c ≈ 0,92);
2. la modalità della TV scelta per la misura;
3. una deriva tra sessioni (telefono spostato, TV cambiata).

Per questo c è sempre mostrato come risultato e non scarta mai la misura. L'avviso `C_CAMBIATO` ("ricalibra") scatta solo quando, **a parità di modalità misurata**, c si sposta più del 5% rispetto alla prima misura fatta in quella modalità. In quel caso i primi due effetti sono gli stessi e resta solo la deriva.

La patch di controllo passa gli stessi controlli di una finestra, riempimento compreso (ADR 0013). Se uno la scarta, c non c'è e il suo motivo (`cReason`) va nell'intestazione del CSV (M2, CANCELLO 3).

**Canale.** Il numero si calcola sul verde, che contiene la maggior parte del segnale. La traccia salva le medie dei quattro canali (R, G1, G2, B).

**Linearità (A1).** Un solo controllo, uguale in calibrazione (sulle patch a 100, 203 e 400 nits) e in ogni finestra misurata:
*   si prendono le coppie di frame **consecutivi** di gradini vicini (×4), entrambi validi;
*   per ogni coppia si calcola il rapporto tra i loro S;
*   la **mediana** dei rapporti deve essere 1 entro il 2% (confermata dalla v0: tra −0,15% e +1,20% su 39 patch, ADR 0012). Altrimenti la patch prende `NON_LINEARE`.

Si usano frame consecutivi perché l'ABL e la deriva della TV cambiano lentamente rispetto a un frame, quindi nel rapporto si annullano. È questo controllo a rendere MISURATO il rapporto anche ai tempi brevissimi (0,1–0,3 ms) usati per i picchi: un errore costante sul tempo di esposizione lì cambia S tra un gradino e l'altro. Il fit su almeno 8× di escursione, con tempi scelti apposta, si fa solo nella v0 (gruppo 2).

Le soglie stanno in `Thresholds.kt`.

### 3. Stima degli errori: cosa è misurato e cosa è stimato

| Fonte d'errore | Come si gestisce | Etichetta |
|---|---|---|
| La TV non mostra davvero 203,7 nits (tracking PQ, impostazioni) | Non rilevabile dall'interno se l'errore è uniforme. Il controllo 100/203/400 vede solo gli errori di forma. Il confronto con lo schermo di riferimento (CUJ 4) dà un indizio, mescolato all'errore di spettro | Nits sempre **STIMATI**, con l'ipotesi scritta |
| Mezzitoni alterati dai metadati del video di misura o dalla modalità | Indicatore c (sezione 2) | **MISURATO**, mostrato come risultato |
| Non linearità della fotocamera | Confronto tra gradini vicini in ogni patch, calibrazione compresa | **MISURATO** in ogni patch |
| Non linearità sotto la soglia | Il controllo lascia passare scarti fino al 2% su un passo ×4 | Dichiarata, non corretta |
| Arrotondamento del codice PQ | Nessuno: si usano i nits esatti del codice | — |
| Sfarfallio | CV tra frame consecutivi e ampiezza del banding per righe, salvati per finestra | **MISURATO** |
| Ripetibilità | Dispersione dei rapporti tra misure in giorni diversi (G4) | **MISURATO** con ≥ 3 misure |
| Posizionamento e stato della TV durante la calibrazione | Stesso errore su tutte le misure di quella calibrazione. Si stima con ≥ 3 calibrazioni (v0, M5) | Sul QN90A in Film (M5, MISURATO): tre calibrazioni di fila col telefono fermo 0,95%; con la stessa calibrazione le misure calano di circa l'1% ogni 10 minuti mentre la TV si scalda (prima mezz'ora); dopo uno spostamento del supporto, fino al 9% (v0). Tra giorni diversi **non quantificato** (K3 non giudicato, ADR 0022) |
| Spettro diverso tra modalità della TV | Scarto di R/G e B/G rispetto alla calibrazione; oltre il 5% (provvisoria), avviso | Ampiezza **non nota** |
| Riflessi tra telefono e schermo, glare | Più o meno costanti con il distanziale. Il glare pesa di più nelle finestre piccole; il controllo di riempimento (sezione 5) scarta le finestre che non riempiono la zona | **Non quantificato** |
| Variazione tra esemplari dello stesso modello | Non entra: la calibrazione è sempre del singolo telefono sulla singola TV | — |

Il risultato mostra la **dispersione misurata** (sfarfallio, ripetibilità). Non mostra mai un "±X%" di accuratezza assoluta.

### 4. Cattura e sfarfallio

**Camera.**
*   **Quale camera:** la camera posteriore (`LENS_FACING_BACK`) che ha `RAW` e `MANUAL_SENSOR` in `REQUEST_AVAILABLE_CAPABILITIES` e un mosaico Bayer (RGGB, GRBG, GBRG o BGGR) in `SENSOR_INFO_COLOR_FILTER_ARRANGEMENT`. I mosaici non Bayer (RGB, monocromatici, NIR) sono rifiutati. Se più camere soddisfano i requisiti, si sceglie quella con l'apertura più grande, cioè il numero f più piccolo in `LENS_INFO_AVAILABLE_APERTURES`. A parità di apertura si sceglie una camera non logica (senza `LOGICAL_MULTI_CAMERA`), che non può passare da sola a un altro obiettivo: sul Find X9 la camera logica 0 e la camera 2 hanno entrambe f/1.6, e la v0 ha misurato sulla 2 (M3).
*   **Uscita:** un `ImageReader` in `ImageFormat.RAW_SENSOR` alla dimensione più grande tra quelle di `getOutputSizes(RAW_SENSOR)` della `StreamConfigurationMap` standard, senza la modalità a piena risoluzione dei sensori Quad Bayer. `maxImages` = 3. Con 2 immagini in attesa senza il loro risultato, la più vecchia si chiude e si conta come persa (`orphans`), così il lettore non si blocca (M3). La sessione RAW non ha flusso di anteprima. Sul Find X9 la sessione con solo il RAW funziona (v0, M3).
*   **Inquadratura (M3).** Prima della cattura, e di nuovo dopo, una sessione separata mostra l'anteprima (`TEMPLATE_PREVIEW`, automatico acceso) con il rettangolo della zona di misura (`Frame.zone`). L'anteprima ha le proporzioni del RAW, fino a 1920 px; se il telefono non ne ha una con quelle proporzioni si prende la più grande e il rettangolo è solo indicativo. `SurfaceView` ruota da sola l'immagine: se orientamento del sensore più rotazione dello schermo fa 90° o 270°, i lati del rettangolo si scambiano. Il rettangolo si disegna sull'anteprima elaborata, che può differire dal RAW di pochi pixel per il ritaglio della correzione ottica (scorciatoia in `RunActivity.kt`). Durante la cattura l'anteprima è ferma. Coincidenza al pixel tra rettangolo e zona del RAW: NON VERIFICATO (alla TV la patch riempiva tutto il campo visivo; lo scarto dei quadranti era uguale alla v0).
*   **Rotazione (2026-12-23).** Durante la cattura l'orientamento è bloccato, perché ricreare la schermata la interrompe. Alla fine si sblocca e l'esito passa alla schermata ricreata. Su schermi larghi almeno 600 dp Android ignora il blocco (ADR 0008): lì la cattura si interrompe ancora, ma l'esito resta scritto.
*   **Byte del RAW:** campioni a 16 bit letti little-endian. Android non documenta l'ordine; sul Find X9 la v0 ha confermato la scelta (CSV uguale ai DNG). Su altri telefoni NON VERIFICATO.
*   **Richieste:**
    *   `CONTROL_MODE` = OFF, quindi niente esposizione, fuoco o bilanciamento automatici;
    *   `SENSOR_SENSITIVITY` al minimo;
    *   `SENSOR_EXPOSURE_TIME` e `SENSOR_FRAME_DURATION` dalla scala;
    *   `LENS_FOCUS_DISTANCE` fisso alla distanza minima (`LENS_INFO_MINIMUM_FOCUS_DISTANCE`, come la v0: sulla patch uniforme la sfocatura non toglie nulla), l'apertura più grande (la stessa usata per scegliere la camera), `FLASH_MODE` = OFF;
    *   stabilizzazione ottica spenta (`LENS_OPTICAL_STABILIZATION_MODE`) e `BLACK_LEVEL_LOCK` attivo, se disponibili. Sul Find X9 (M0) `BLACK_LEVEL_LOCK` c'è; la stabilizzazione ottica non c'è (solo OFF).

    Secondo la documentazione, esposizione e durata del frame valgono solo con l'esposizione automatica spenta.
*   **Lettura dei pixel:** ogni `Image` viene abbinata al suo `TotalCaptureResult` tramite `SENSOR_TIMESTAMP`. Dal piano `planes[0]` si copia solo la zona di misura, rispettando `rowStride` e `pixelStride`, in un `ShortArray`. Poi si chiude l'`Image`. La zona è centrata, larga il 20% e alta il 50% del frame, con i bordi allineati alla griglia 2×2 del mosaico.

**Scala di esposizioni (fissa).**
*   Ogni passaggio usa una raffica ripetuta (`setRepeatingBurst`) di 4 richieste con tempi in progressione **×4**, quindi con un'escursione di 64×.
*   La raffica è scelta da `core` prima di partire e non cambia durante il video.
*   Un frame è **valido** se il suo segnale sta tra il 3% e l'80% del fondo scala (ADR 0011; prima il 5%). Sulla carta la zona è larga circa 27×; la v0 l'ha misurata 21× col pixel più luminoso, più di due passi ×4: su una stessa luce sono quindi validi **2 gradini**, a volte 3.
*   Circa un frame su due è utilizzabile.

**Calibrazione: dove si centra la scala** (D1).
*   Il tempo centrale, cioè la media geometrica dei due gradini di mezzo, porta la patch a 203,7 nits al 20% del fondo scala. Così 203,7 nits stanno dentro la zona con 2 gradini validi, che va da circa 15 a circa 1600 nits (da 25 con il limite al 5%, prima dell'ADR 0011).
*   Alla prima calibrazione k non esiste ancora. Il tempo centrale si stima con l'equazione di esposizione nominale, che usa ISO minimo, apertura e la costante dell'esposimetro K = 12,5 della norma ISO 2720: t = K · N² / (L · ISO), con L = 203,7. La v0 misura il fattore tra questa stima e il valore reale, e il fattore entra in `Thresholds.kt`.
*   La stima serve **solo** a scegliere i tempi: i nits non la usano mai.
*   Tolleranza: la zona con 2 gradini validi è larga 6 EV. Per tenerci dentro anche 100 e 400 nits (±1 EV) restano ±2 EV di errore ammesso sulla stima, più dell'errore tipico dell'ISO nominale (0,3–0,5 EV). *Dalla v0:* sul Find X9 la stima nominale sbaglia di circa 3,5 EV (fattore 11,2–11,6 con il supporto fermo, 8,1 con un altro montaggio): senza il fattore in `Thresholds.kt` la prima calibrazione fallirebbe; con il fattore resta circa mezzo EV tra montaggi.
*   Se la stima sbaglia di più, le patch hanno meno di 2 gradini validi e la calibrazione fallisce con `SATURO` o `SEGNALE_BASSO`, mai con `NON_LINEARE`: un telefono idoneo non deve sembrare rifiutato.
*   *Esito della M3 (ADR 0016):* sul Find X9 la scala di calibrazione è 2,24 / 8,95 / 35,8 / 143,3 ms. Il gradino da 143 ms allunga il proprio frame: 11,6 frame al secondo invece di 15 (MISURATO). Alla TV è sempre saturo e le patch hanno almeno 16 frame validi nei primi 3 s (soglia 10). Il gradino resta: è il margine se la stima nominale sbaglia per difetto, e in calibrazione S è una media su molti secondi. Nella misura il gradino più lungo resta sotto il frame (circa 40–60 ms, STIMATO). Se un telefono scende sotto 10 frame validi nei primi 3 s di una patch di calibrazione, la scala si rivede con un ADR.

**Misura (HDR10 e SDR): copertura dichiarata** (A2).
*   Con k nota, il gradino più lungo porta 150 nits al 50% del fondo scala.
*   La copertura dichiarata, cioè dove ci sono 2 gradini validi, va da **circa 36 a circa 3840 nits** (da 60 prima dell'ADR 0011). La patch di controllo a 203 nits e il picco atteso del QN90A ci stanno dentro.
*   Con meno di 2 gradini validi la finestra non ha numero: prende `SATURO` se almeno un gradino è saturo, altrimenti `SEGNALE_BASSO` (sezione 5).
*   Per TV oltre i 3840 nits si può spostare il punto "150 nits al 50%" dopo la v0, con un ADR.

**Sfalsamento.** Le 4 richieste hanno durate del frame leggermente diverse (fino al +3%, solo verso l'alto rispetto alla durata minima), così i frame non si agganciano alla fase del PWM. *Dalla v0:* il Find X9 dà il RAW a ritmo fisso di 15 frame al secondo (66,7 ms) e ignora la durata chiesta, quindi lì lo sfalsamento non ha effetto (MISURATO); lo sfarfallio agganciato è rimasto sotto l'1,3%.

**Condizioni dalla v0.**
*   Se la v0 misura meno di 10 frame validi nei primi 3 s di una patch, cioè meno di circa 7 RAW al secondo, la scelta tra scala fissa e regolazione continua si riapre prima di scrivere il codice della scala.
*   La zona valida deve essere larga davvero almeno 16×. Il limite dell'80% si controlla pixel per pixel (sezione 5): con l'ombreggiatura dell'obiettivo dentro la zona di misura, il primo pixel può superare l'80% quando la media è ancora più bassa. La v0 misura la media della zona quando il primo pixel supera l'80%. Se la zona è più stretta di 16×, tra una coppia di gradini e l'altra restano livelli di luce con un solo gradino valido, e si sceglie con un ADR tra abbassare il 5% o passare a gradini ×3. *Esito della v0 (2026-12-09):* 12,8–13,0×, quindi ADR 0011: limite basso al 3%, zona misurata 21,3–21,5×.

**Il rolling shutter come media.** Le righe del sensore iniziano a esporsi una dopo l'altra. Una zona alta H righe copre quindi un intervallo di tempo pari alla frazione H/altezza dello skew del rolling shutter (`SENSOR_ROLLING_SHUTTER_SKEW`, se presente; sul Find X9 manca, letto in M0). Se quell'intervallo più il tempo di esposizione copre molti periodi PWM, lo sfarfallio si media già dentro un frame. Per questo la zona di misura è alta (50%) e stretta (20%).

**Rilevamento del banding.** Per ogni frame `reduce()` calcola il profilo per righe della zona: la media di ogni riga sul verde, con le righe mediate a gruppi di 8, divisa per un polinomio di grado 4 che toglie l'ombreggiatura dell'obiettivo (con una retta l'ombreggiatura dava un banding finto del 28% nella v0, ADR 0012). Il profilo non esce da `reduce()`: esce solo il banding. Da qui:
*   *banding* = max − min del profilo diviso per il polinomio (come `row_banding` della v0). Sotto il 3% del fondo scala, per esempio sul nero, non c'è banding: il profilo lì è solo rumore;
*   *CV* = deviazione standard delle differenze relative di S tra frame validi consecutivi dello stesso gradino, divisa per √2, come nella v0: la differenza di due frame indipendenti ha √2 volte la loro dispersione, e il 3% è stato provato con questa forma. Usare le differenze tra frame vicini toglie il calo lento dell'ABL, che non è sfarfallio.
*   I gradini si riconoscono dal tempo riportato esatto, come nella v0. Sul Find X9 va bene; su un telefono che riporta tempi diversi di pochi ns per lo stesso gradino è NON VERIFICATO.

Se il CV supera il 3% la finestra prende `BANDING`. Il banding per righe è solo un dato MISURATO mostrato accanto alla finestra e non scarta (ADR 0012, decisione dell'autore): nella v0 le finestre all'1% e al 2% del QN90A avevano un banding del 25–29% a 1,25 ms con CV sotto lo 0,1%, perché la zona alta copre circa 7 periodi del PWM. La frequenza PWM non la calcola l'app: se serve, la ricava lo script della v0 dai DNG (A6).

### 5. Saturazione e riempimento

**Saturazione.** Per ogni frame, sulla zona di misura e su tutti e quattro i canali, `reduce()` conta i pixel con valore > nero + 0,8 × (bianco − nero). Il bianco è `SENSOR_DYNAMIC_WHITE_LEVEL` se presente, altrimenti `SENSOR_INFO_WHITE_LEVEL`. Il frame è **saturo**, e non entra nel calcolo, se quei pixel superano lo 0,1% della zona. È un controllo per singolo pixel, perché una media al 60% può nascondere pixel già tagliati. Il limite all'80% tiene anche lontano il tratto finale della curva del sensore, che può non essere lineare.

Esiti per la finestra, quando i gradini validi sono meno di 2:
*   almeno un gradino saturo: `SATURO`;
*   nessun gradino saturo (tutti sotto il 3%, o uno solo valido): `SEGNALE_BASSO`.

Si guardano i frame accettati dal secondo 1 della patch, come per i gradini: il lampo di accensione non deve far dire `SATURO` a una patch buia (M2). Un frame conta come saturo anche se la sua media supera l'80%.

**Riempimento.** `reduce()` restituisce anche la media del verde nei 4 quadranti della zona di misura. La forma dei quadranti (ognuno diviso per la loro media) di ogni patch del video di misura si confronta con quella della patch a 203 della calibrazione della stessa sessione: se un quadrante si scosta più del 3%, la patch non riempie la zona (telefono fuori centro o finestra troppo piccola) e prende `NON_RIEMPITA` (ADR 0013; prima il 5% tra quadranti, che l'ombreggiatura dell'obiettivo supera anche nelle finestre buone). Vale per le finestre e per la patch di controllo di c; le patch della calibrazione sono il riferimento. La stessa informazione alimenta l'indicazione di centratura mostrata durante la cattura. *Dalla v0 (D2, ADR 0012, decisione dell'autore):* una finestra al 2% fuori centro è risultata il 10% più bassa con uno scarto del 4,3%, sotto il 5%. Per le finestre piccole la soglia diventa più stretta (valore da tarare in M2 sulle catture della v0), e prima della misura l'app mostra l'inquadratura con la zona di misura (M3).

### 6. Accettazione dei frame

Un frame entra nel calcolo solo se il suo `TotalCaptureResult` riporta i parametri della sessione. Quelli della misura sono gli stessi della calibrazione: `Calibration` li porta con sé (M2).
*   lo stesso ISO della sessione;
*   `CONTROL_MODE` = OFF;
*   la stessa distanza di messa a fuoco;
*   la stessa apertura;
*   la stessa camera fisica attiva (`LOGICAL_MULTI_CAMERA_ACTIVE_PHYSICAL_ID`, se la camera aperta è logica).

In calibrazione i parametri della sessione sono l'ISO chiesto e fuoco, apertura e camera fisica riportati dal **primo frame** (`Acceptance.sessionOf`): il fuoco chiesto torna arrotondato (10,0 chiesto, 9,999999 riportato sul Find X9, M3), come nella v0.

Altrimenti viene scartato, e la traccia registra il motivo. Una finestra in cui tutti i frame sono stati scartati prende `PARAMETRI_CAMBIATI`. Il boost di sensibilità post-RAW non entra in questo controllo: secondo la documentazione non agisce sulle uscite `RAW_SENSOR`.

### 7. I video di prova

**Formato comune.**
*   3840×2160, 24 fps, HEVC Main10, `yuv420p10le`.
*   HDR10: `colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc:range=limited:repeat-headers=1`.
*   I parametri x265 si separano con `:`.
*   I tag colore si passano anche con le opzioni di ffmpeg `-color_primaries`, `-color_trc`, `-colorspace` e `-color_range tv`. Verificato in M0: il file MP4 non ha i box `colr`, `mdcv` e `clli`; i metadati stanno solo nel flusso HEVC (VUI per i tag colore, SEI per mastering e content light level), e il QN90A li legge lo stesso. `verify.py` li controlla comunque.
*   La codifica è scritta nel campo `encoding` del manifest: `lossless` se il QN90A la accetta (Q1). Altrimenti il ripiego, una codifica con perdita a qualità fissa, si sceglie con un ADR in M0. `verify.py` controlla comunque i codici esatti.

**Metadati, costanti dentro ogni video** (scelta dell'autore: video di calibrazione separato). Il formato delle stringhe è quello della documentazione x265: primari e bianco in unità di 0,00002, luminanza in unità di 0,0001 cd/m².
*   **`1-calibrazione.mp4`**:
    *   `master-display=G(8500,39850)B(6550,2300)R(35400,14600)WP(15635,16450)L(10000000,50)`, cioè primari BT.2020, bianco D65, 1000 nits massimo e 0,005 minimo;
    *   `max-cll` coerente con il contenuto, che arriva al massimo a 401,5 nits: MaxCLL = 402; MaxFALL scritto nel manifest (41) e ricalcolato da `test_manifest.py` sull'area vera delle finestre;
    *   con metadati bassi la TV non ha motivo di comprimere i mezzitoni, quindi il 203 è letto nelle condizioni più favorevoli;
    *   una TV che non arriva a 400 nits non supera il controllo 400/203 e non si può calibrare. È un limite dichiarato.
*   **`2-misura-hdr10.mp4`**: stessi primari, `L(100000000,50)` (10000 nits), MaxCLL = 10000 e MaxFALL = 10000, perché il contenuto arriva davvero al codice 940 anche a schermo pieno. I metadati sono coerenti, e la TV mostra il suo massimo.
*   **`3-misura-sdr.mp4`**: `bt709` in primari, trasferimento e matrice, senza metadati HDR. Finestre al bianco SDR (codice 940, il 100% del segnale). Richiede la calibrazione della sessione.

**Finestre.** Una finestra al p% ha lato orizzontale W·√p e lato verticale H·√p, cioè le stesse proporzioni dello schermo e un'area pari al p%. I lati si arrotondano a un numero pari di pixel, per il 4:2:0: l'area è vicina al p% ma non esatta (aggiunto in M0). È centrata su nero (codice 64). Nei video di misura le finestre sono al codice 940, il massimo del segnale.

**Preambolo.** Il nero iniziale dura 10 s, per dare alla TV il tempo di passare in HDR e far sparire la barra del lettore. Poi vengono:
*   un impulso di inizio di 1,0 s;
*   8 bit: 4 di ID della sequenza e 4 di versione, dal bit più significativo. Il bit 0 è un impulso di 0,4 s, il bit 1 un impulso di 0,8 s, e ogni impulso è seguito da 0,4 s di nero;
*   5 s di nero (`gapS`) prima del primo segmento, come dopo ogni segmento (aggiunto in M0).

Dettagli del preambolo:
*   gli impulsi sono una finestra al 10% (`preamble.windowPct` nel manifest) al codice 509: 99,9 nits in HDR, circa il 20% della luminanza del bianco nel video SDR. Il livello non conta, perché il preambolo si legge solo dalle durate;
*   ci sono al massimo 1,25 impulsi al secondo (limite di sicurezza: 3 al secondo), e prima della riproduzione l'app mostra un avviso di fotosensibilità;
*   ogni tratto (impulso, pausa, segmento) si arrotonda da solo al frame più vicino: a 24 fps 0,4 s sono 10 frame e 0,8 s sono 19 (0,792 s), e i video durano circa 0,2 s più del nominale (aggiunto in M0);
*   durate e soglie si confermano in v0, quando si conosce il frame rate RAW;
*   `Segmenter` (M2) riconosce il preambolo dal primo gruppo di 9 tratti in cui il primo dura più di (0,4 + 0,8)/2 s (come un bit 1: ADR 0018, prima (1,0 + 0,8)/2 s), ogni impulso al massimo 1,5 s e ogni pausa al massimo 1,0 s. Così i lampi falsi della v0 (16–25 nits, 0,1–0,4 s) prima del preambolo non contano. Queste tre costanti vengono dalle durate del preambolo, non sono soglie di misura: stanno in `Segmenter.kt`, non in `Thresholds.kt`.

**`1-calibrazione.mp4`** (circa 70 s). Ogni segmento è seguito da 5 s di nero.

| # | Segmento | Durata | Scopo |
|---|---|---|---|
| 0 | Nero | 10 s | Passaggio in HDR |
| 1 | Preambolo (ID 1) | ~10 s | Sincronizzazione e versione |
| 2 | 99,9 nits (509), finestra 10% | 8 s | Controllo della forma e della linearità |
| 3 | 203,7 nits (573), finestra 10% | 14 s | Calibrazione e linearità |
| 4 | 401,5 nits (636), finestra 10% | 8 s | Controllo della forma e della linearità |

**`2-misura-hdr10.mp4`** (circa 3 minuti) e **`3-misura-sdr.mp4`** (uguale, senza il segmento 2). Ogni segmento è seguito da 5 s di nero. Due segmenti vicini non hanno mai durate entro il 25% l'una dell'altra (A3), e `test_manifest.py` lo controlla.

| # | Segmento | Durata |
|---|---|---|
| 0 | Nero | 10 s |
| 1 | Preambolo (ID 2 o 3) | ~10 s |
| 2 | 203,7 nits (573), finestra 10%: controllo dei mezzitoni c (solo HDR10) | 8 s |
| 3 | Finestra 1% | 10 s |
| 4 | Finestra 2% | 12,5 s |
| 5 | Finestra 5% | 8 s |
| 6 | Finestra 10% (picco e sustained) | 32 s |
| 7 | Finestra 25% | 8 s |
| 8 | Finestra 50% | 10 s |
| 9 | Finestra 100% (picco e sustained) | 32 s |

**Riconoscere le patch.** `segment()` lavora sulla traccia completa dei `FrameSummary`:
1. **Acceso o spento.** Ogni frame, anche saturo o sotto il 3%, è "acceso" se il suo segnale supera una soglia equivalente a circa 10 nits.
    *   La soglia si converte in segnale con k in misura e con la stima nominale in calibrazione. Non entra mai nei nits. Il valore sta in `Thresholds.kt`. In calibrazione vale quindi circa 10 nits solo se il fattore della stima nominale è giusto: con il fattore della sera del 2026-12-10 (7,9 contro 11,4) valeva circa 7 nits (STIMATO), e la sincronia è stata trovata lo stesso.
    *   Nei gradini più corti la soglia vale pochi DN sopra il nero. Se la v0 mostra che il rumore del nero cambia lo stato, quei frame prendono lo stato dei frame vicini. *Esito della v0:* il nero resta sotto 3 nits nel 99% dei frame, quindi la regola dei vicini non serve e `Segmenter` non la usa.
    *   Non si cercano tratti stabili, perché l'ABL fa scendere il picco nei primi secondi di una patch.
2. **Preambolo.** Legge ID e versione dalle durate degli impulsi.
3. **Abbinamento in ordine** (D2). Si considerano solo i primi N tratti accesi dopo il preambolo, con N = numero di segmenti del manifest. Il primo tratto è il primo segmento, e così via. Non serve un orologio e non conta se il lettore della TV rallenta.
4. **Durate.** Ogni durata deve essere entro ±10% di quella attesa.

Se mancano tratti, oppure se una durata è fuori tolleranza, l'abbinamento non è affidabile da quel punto:
*   il segmento con la durata sbagliata e tutti quelli dopo prendono `SINCRONIA_PERSA`;
*   i segmenti prima restano validi.

Con durate diverse tra segmenti vicini, un tratto perso fa uscire dalla tolleranza proprio il tratto dopo. Per questo l'abbinamento non attribuisce un numero alla finestra sbagliata. Un caso resta scoperto: un tratto perso più un tratto falso con la stessa durata del segmento atteso. È raro, e la v0 lo verifica sulle tracce vere.

La cattura si ferma da sola dopo la durata del video nel manifest più 15 s.

Il controllo dei rapporti (2,039 e 1,971, ± 5%) vale solo per il video di calibrazione. Nel video di misura i rapporti tra finestre sono proprio quello che si misura, quindi non si controllano.

**Picco e sustained.**
*   **Picco:** dalla transizione d'inizio della patch, la media più alta su 3 frame validi consecutivi nei primi 3 s. "Consecutivi" vale tra i frame validi dei gradini pieni: con la raffica di 4 tempi raramente 3 frame di fila sono validi (ADR 0012). Il picco non usa la regola del secondo 1. Servono almeno 10 frame validi nei primi 3 s, altrimenti la finestra prende `POCHI_FRAME`.
*   **Sustained:** la media dei frame validi negli ultimi 5 s di una patch da 32 s, solo sui gradini pieni contati dentro quei 5 s (la regola dei gradini pieni della sezione 2: con l'ABL un gradino può uscire dalla zona valida solo alla fine). Con meno di 2 gradini pieni lì, niente sustained; il picco resta (M2).
*   Un motivo toglie tutti i numeri della finestra: anche `POCHI_FRAME`, che riguarda i primi 3 s, toglie il sustained. Una camera che dà pochi frame all'inizio ne dà pochi anche alla fine (M2, CANCELLO 3).

**Liste di controllo della TV** (confermate nell'app con il video di calibrazione in pausa):
*   **Samsung:** modalità Film (Movie; Filmmaker non supportata per ora, ADR 0022); HDR Tone Mapping su Statico o Off; Contrast Enhancer Off; ST.2084 a 0; Luminosità al massimo; Risparmio energetico e sensore di luce ambientale Off.
*   **Generica:** modalità Film o Cinema; tone mapping dinamico spento; luminosità al massimo; risparmio energetico e sensore di luce spenti; su OLED il limitatore di luminosità statica (ASBL), se si può spegnere.

### 8. La calibrazione e la sua chiave di validità

> **Sostituita da ADR 0010 (2026-12-09).** La calibrazione vale solo per la sessione e non si salva: `calibrations.json`, chiave di validità, stati VALID e RECHECK, export e import escono dalla v1. Resta l'elenco delle TV (`tvs`). Dei campi di `calibrations` sotto, nell'intestazione dei CSV (sezione 9) vanno i numeri della calibrazione, `checklistConfirmed`, `cameraId`, `device.manufacturer`, `device.model` e `pattern.manifestSha256`, più la versione di Android; gli altri dati della camera stanno nelle colonne dei frame. Mai `fingerprint`, numero di serie o account. Il testo sotto resta per storia.

Le calibrazioni e l'elenco delle TV stanno nel file privato dell'app `calibrations.json`. Il formato lo scrive e lo legge `core`; `app` apre e salva il file.

```json
{
  "schemaVersion": 1,
  "tvs": [ { "id": "uuid", "label": "TV QN90A", "brand": "Samsung" } ],
  "calibrations": [ {
    "pipelineVersion": 1,
    "id": "uuid",
    "tvId": "uuid",
    "name": "TV QN90A · riferimento HDR · 2026-12-07",
    "pictureMode": "Film",
    "checklistConfirmed": true,
    "camera": { "cameraId": "2", "physicalId": null, "rawWidth": 4096, "rawHeight": 3072, "iso": 100, "aperture": 1.6, "focusDistance": 0.0, "cfa": "BGGR", "roi": [0.4, 0.25, 0.2, 0.5], "blackSource": "static", "whiteLevel": 1023 },
    "device": { "manufacturer": "OPPO", "model": "CPH2797", "fingerprint": "…" },
    "pattern": { "sequenceId": 1, "version": 1, "manifestSha256": "…" },
    "anchor": { "s100": 0.0, "s203": 0.0, "s400": 0.0, "ratio203_100": 2.039, "ratio400_203": 1.971, "stepRatioMedian": 1.0 },
    "spectrum": { "rOverG": 0.0, "bOverG": 0.0 },
    "k": 0.0,
    "crossChecks": [ { "type": "referenceScreen", "nits": 250, "provenance": "instrument", "gapPct": 0.0, "date": "…" } ],
    "imported": false,
    "createdAt": "2026-12-07T21:00:00Z"
  } ]
}
```

**Chiave di validità:**
*   `device.manufacturer` e `device.model`;
*   camera, camera fisica, dimensione RAW, ISO, apertura, CFA, zona di misura, metodo del nero;
*   `pipelineVersion` e versione del manifest. `pipelineVersion` è un intero che si incrementa a mano quando cambia un calcolo di `core` che modifica S.

Regole:
*   **Calibrazione rifiutata** se un campo della chiave è diverso da quello della sessione o dell'app (CUJ 5). Così una calibrazione importata da un altro modello di telefono non si usa.
*   **RECHECK** (misura consentita, con il suggerimento di ricontrollare) se è diverso solo `device.fingerprint`, cioè il sistema operativo è stato aggiornato, oppure se la calibrazione è importata (`imported: true`). Per una calibrazione importata il messaggio nomina il caso "altro esemplare dello stesso modello".
*   **`schemaVersion` sconosciuta:** l'app non legge il file e non lo sovrascrive. Salva le nuove calibrazioni in un file nuovo e avvisa la persona.

**Salvataggio ed export.**
*   **Scrittura:** con `android.util.AtomicFile`. Un'interruzione a metà non corrompe il file.
*   **Export e import:** in JSON con il selettore di file di sistema (`ACTION_CREATE_DOCUMENT` / `ACTION_OPEN_DOCUMENT`), senza permessi di archiviazione. L'export contiene la calibrazione e la voce della sua TV, e toglie `device.fingerprint`.
*   **Privacy:** il fingerprint resta solo nel telefono che ha fatto la calibrazione e non compare né nell'export né nelle segnalazioni.

### 9. Misure, traccia e risultati

`schemaVersion` dei CSV: 1 in M3 e nelle build della M4 fino al commit `fd23d0f` (che scrivevano già l'intestazione nuova), 2 dalla correzione della revisione della M4, 5 dalla scala dei tempi della gamma (ADR 0058: chiave `gammaScale`), 4 dalla gamma senza calibrazione (ADR 0037), 3 dalla M5b (ADR 0025 e 0027: colonne `code`, `ratio_white`, `gamma`; intestazione con `gammaTarget`, `whiteTargetNits`, `gammaMean`, `whiteNitsEst`, `whiteSpread`). Si leggono dalla 2 alla 5, con i campi nuovi vuoti nelle vecchie; senza `gammaScale` i tempi sono 8,33/33,3/133, gli unici che c'erano. Un CSV di un'altra versione non si legge e non entra nei confronti tra sessioni (G4, C_CAMBIATO); l'app lo segnala come "formato vecchio, non confrontabile" e lo lascia esportare. Non c'è un lettore della versione 1: quei file esistono solo sul telefono dell'autore, che rinuncia a confrontarli (anche le catture della M4 del 2026-12-14).

Ogni calibrazione, riuscita o no, e ogni misura salva un CSV nella cartella privata dell'app (in M3 solo se la cattura ha almeno un frame; da M4 anche una cattura vuota, con il suo motivo): UTF-8, punto come separatore decimale in qualunque lingua, tre blocchi.

1.  **Intestazione** (righe `# chiave=valore`):
    *   `schemaVersion`, `pipelineVersion`, `date`;
    *   da dove viene la cattura: `manufacturer`, `model`, `android` (versione e livello API), `cameraId`, `manifestSha256` (impronta SHA-256 del manifest copiato nell'app, cioè dei video) e `checklistConfirmed` (solo in calibrazione, l'unica cattura con la lista di controllo; altrove vuoto). Niente fingerprint, numero di serie o account (sezione 10);
    *   `tvId`, `pictureMode` (la modalità misurata), `video` (ID e versione della sequenza);
    *   i numeri della calibrazione della sessione (ADR 0010: S_100, S_203, S_400, rapporti, R/G e B/G, k), `c` (vuoto nel video SDR) e `cReason`, il motivo per cui c manca. Il controllo incrociato sta solo nel CSV del controllo, perché dopo il controllo la calibrazione si cancella (ADR 0019);
    *   `warnings`: gli avvisi che valgono per tutta la misura. Oggi c'è solo `C_CAMBIATO`, perché c si misura una volta sola, dalla patch di controllo a 203 nits (D3).
2.  **Frame:** `timestamp_ns`, `exposure_ns`, `frame_duration_ns`, `iso`, `focus`, `aperture`, `physical_id`, `black_g`, `black_source`, `white`, `mean_r`, `mean_g1`, `mean_g2`, `mean_b`, `quad1`…`quad4`, `max`, `sat_frac`, `banding`, `segment`, `accepted`, `reject_reason`. Con questi campi le decisioni di accettazione si possono rifare offline con `tools/v0`.
3.  **Risultati:** `window_pct`, `ratio_peak`, `nits_peak_est`, `ratio_sustained`, `nits_sustained_est`, `cv`, `banding`, `r_over_g`, `b_over_g`, `reason`, `warning`. La colonna `warning` vale `SPETTRO_DIVERSO` solo nelle finestre in cui R/G o B/G si allontanano oltre il 5% da quelli della calibrazione; altrimenti è vuota (D3).

**Ripetibilità (G4).** `core` legge le intestazioni e i risultati dei CSV della stessa TV e della stessa modalità; i CSV stanno nella cartella privata, quindi vengono tutti dallo stesso telefono. Con almeno 3 misure in sessioni diverse, ognuna con la sua calibrazione (ADR 0010), calcola la dispersione del rapporto di picco di ogni finestra: (max − min) / media, come nella v0. Conta una misura per calibrazione (l'ultima). Nessun archivio in più.

**Motivi (`Reason`).** Un solo motivo per patch, e solo per ciò che toglie il numero. Se ne valgono più di uno, **vale il primo nell'ordine dell'elenco**. L'ordine va dalle cause che riguardano tutta la misura a quelle della singola patch:
1.  `INTERROTTA`, `CAMERA_ERRORE` (in M3 si vedono solo sullo schermo, nel CSV entrano da M4);
2.  `CALIBRAZIONE_ASSENTE`, `VIDEO_NON_VALIDO` (ID sconosciuto, oppure video sbagliato per il pulsante premuto);
3.  `SINCRONIA_PERSA`, `PARAMETRI_CAMBIATI`;
4.  `NON_RIEMPITA`, `SATURO`, `SEGNALE_BASSO`, `POCHI_FRAME`;
5.  `NON_LINEARE`, `BANDING`;
6.  `FORMA_PQ`: solo in calibrazione, quando il rapporto 203/100 o 400/203 esce dal 5%. Il messaggio rimanda alla lista di controllo della marca.

Se nessun motivo vale, la patch è `OK`.

Gli avvisi che non tolgono il numero stanno separati dai motivi: `C_CAMBIATO` nell'intestazione della misura, `SPETTRO_DIVERSO` nella colonna `warning` della singola finestra.

**Tipo mostrato dalla UI (regola O1).**
*   La UI mostra solo valori di tipo `Reading`.
*   Ogni numero dentro un `Reading` è un `Value(numero, kind)`:
    *   `kind` è MISURATO per i rapporti, per c, per CV e banding e per la dispersione;
    *   `kind` è STIMATO per i nits e per lo scarto del controllo incrociato (CUJ 4).
*   `Reading` porta anche `reason` e `calibration`, l'etichetta della calibrazione della sessione (dopo l'ADR 0010 non c'è un id salvato).
*   Il pannello "Perché questo numero?" mostra il calcolo r × 203,7.

### 10. Compatibilità

**Segnalazione.** La schermata Compatibilità legge `CameraCharacteristics` di ogni camera posteriore e mostra cosa manca per misurare. Il pulsante "Segnala" costruisce il corpo della issue. Il corpo contiene solo:
*   `Build.MANUFACTURER` e `Build.MODEL`;
*   la versione di Android;
*   il livello hardware e le capacità di ogni camera posteriore;
*   i range di esposizione e ISO;
*   la dimensione RAW e il CFA;
*   la presenza delle chiavi dinamiche (nero, bianco, skew);
*   le aperture e cosa manca per misurare (aggiunti in M2);
*   l'esito della calibrazione, se è stata tentata.

Il filtro sulle camere posteriori (`LENS_FACING_BACK`) lo fa l'app; `core` riceve solo quelle.

Niente fingerprint, numero di serie o account.

**Invio.**
*   L'app costruisce l'URL `https://github.com/<repo>/issues/new?title=…&body=…` con il testo già codificato. `<repo>` è `SR3Diaz/tv-nits-meter` (Q8 chiusa).
*   Se l'URL codificato supera 6000 caratteri, l'app apre la issue con il solo titolo e copia il corpo negli appunti, perché i browser e GitHub possono troncare gli URL lunghi.
*   C'è sempre anche il pulsante "Copia".
*   Non serve il permesso INTERNET, perché la pagina si apre nel browser.

**Elenco dei telefoni provati.** Sta solo nel README, aggiornato a mano dopo ogni segnalazione verificata. L'app non contiene un elenco: decide l'idoneità leggendo le caratteristiche della camera, quindi non c'è un file da tenere allineato tra repository e APK (D4).

### 11. Piattaforma

*   **minSdk 29** (Android 10), perché la chiave `LOGICAL_MULTI_CAMERA_ACTIVE_PHYSICAL_ID` richiede questo livello (livello da riverificare in M0). compileSdk e targetSdk 37 (ADR 0008; prima 36).
*   **Edge-to-edge:** con targetSdk 35 o più, su Android 15 e successivi l'app occupa tutto lo schermo, anche sotto le barre di sistema. Ogni activity deve quindi gestire i `WindowInsets`.
*   **Dipendenze di runtime:** solo kotlinx-serialization-json (ADR 0004). L'interfaccia usa `android.app.Activity` e le View di sistema, senza AndroidX.
*   **Permessi:** CAMERA (chiesto a runtime) e VIBRATE (da M4, quando serve la vibrazione sugli errori).

### Fonti verificate (documentazione ufficiale)

- `CaptureRequest.SENSOR_EXPOSURE_TIME`, `SENSOR_FRAME_DURATION`, `CONTROL_POST_RAW_SENSITIVITY_BOOST`: https://developer.android.com/reference/android/hardware/camera2/CaptureRequest
- `CaptureResult.SENSOR_DYNAMIC_BLACK_LEVEL`, `SENSOR_DYNAMIC_WHITE_LEVEL`, `SENSOR_TIMESTAMP`: https://developer.android.com/reference/android/hardware/camera2/CaptureResult. Le chiavi dinamiche risultano dall'API level 24; con minSdk 29 la differenza non conta. Possono essere `null`: si ripiega sui valori statici e lo si registra.
- `CONTROL_AE_MODE_OFF`: https://developer.android.com/reference/android/hardware/camera2/CameraMetadata
- `DngCreator(CameraCharacteristics, CaptureResult)` e `writeImage` (solo `RAW_SENSOR`): https://developer.android.com/reference/android/hardware/camera2/DngCreator. Serve solo alla piccola app di cattura della v0.
- `REQUEST_AVAILABLE_CAPABILITIES` (RAW, MANUAL_SENSOR, LOGICAL_MULTI_CAMERA, ULTRA_HIGH_RESOLUTION_SENSOR): https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics
- Edge-to-edge obbligatorio con targetSdk 35 su Android 15: https://developer.android.com/develop/ui/views/layout/edge-to-edge
- `android.util.AtomicFile` (`startWrite`, `finishWrite`, `failWrite`, dall'API level 17): https://developer.android.com/reference/android/util/AtomicFile
- Blocco `lint { disable += … }`, `warningsAsErrors`, `abortOnError`: https://developer.android.com/studio/write/lint
- x265 `--master-display`, `--max-cll`, `--colorprim`, `--colormatrix`, `--hdr10`, `system-id BT2100_PQ_YCC`: https://x265.readthedocs.io/en/master/cli.html
- **Letto sul Find X9 in M0** (`adb shell dumpsys media.camera`, camera 2): mosaico BGGR; nero statico 64 e bianco 1023; ISO 100–19200; esposizione 0,1 ms–32 s; apertura f/1.6; `BLACK_LEVEL_LOCK` presente; nessuna stabilizzazione ottica; `SENSOR_DYNAMIC_BLACK_LEVEL`, `SENSOR_DYNAMIC_WHITE_LEVEL` e `SENSOR_ROLLING_SHUTTER_SKEW` **assenti** dalle chiavi dei risultati. La camera 2 si apre direttamente, quindi la chiave della camera fisica attiva non serve sul Find X9.
- **NON VERIFICATO, da controllare in M0, v0 o M3:**
    - il livello API esatto di `LOGICAL_MULTI_CAMERA_ACTIVE_PHYSICAL_ID`;
    - le opzioni ffmpeg per i tag colore del contenitore MP4, e in quale box del contenitore finiscono i metadati HDR;
    - l'opzione `--lossless` di x265;
    - `fdroid scanner` su un file APK (M6).

## Alternatives Considered

### Alternativa A: *k* assoluta da ISO, tempo e apertura dichiarati

*   **Pro**: funziona su qualunque telefono senza calibrazione e senza video.
*   **Contro**: l'ISO nominale differisce da quello reale di 0,3–0,5 EV, cioè del 23–41% (misure DxOMark); su alcuni telefoni anche il DNG è già elaborato (Sensors 2024).
*   **Motivo del rifiuto**: un errore del 23–41% è più grande della differenza tra le TV che si vogliono confrontare. Due TV che differiscono del 20% non si distinguerebbero.

### Alternativa B: database di *k* per modello di telefono (prima voce: Find X9 dal monitor dell'autore)

*   **Pro**: un numero subito, senza calibrazione.
*   **Contro**:
    *   ripete il difetto del prototipo, cioè un'ancora che nessuno ha verificato;
    *   tra esemplari dello stesso modello *k* varia del 3–13% (Sensors 2024);
    *   lo spettro del monitor è diverso da quello della TV;
    *   il numero meno difendibile sarebbe proprio quello visto da più persone.
*   **Motivo del rifiuto**: la calibrazione sulla stessa TV costa un video di circa 70 s e toglie tutte e tre le fonti d'errore.

### Alternativa C: schermo di riferimento come fonte di *k*

*   **Pro**: toglie la dipendenza dal tracking PQ della TV.
*   **Contro**: il valore inserito non è verificabile (spesso viene dalla scheda tecnica), e la differenza di spettro tra monitor e TV non è quantificata.
*   **Motivo del rifiuto**: l'errore dell'ancora diventerebbe quello di un numero digitato a mano, che l'app non può controllare. Resta come controllo incrociato (CUJ 4), dove un numero sbagliato produce solo uno scarto visibile.

### Alternativa D: ripiego con esposizione automatica o con il sensore di luce ambientale

*   **Pro**: l'app misurerebbe anche sui telefoni senza RAW o senza controllo manuale.
*   **Contro**: l'errore non è quantificabile. I sensori di luce dei telefoni sbagliano i lux del 10–113%, anche tra unità identiche ([Appl. Sci. 2017](https://mdpi.com/2076-3417/7/6/616)), e la curva tonale del JPEG cambia da telefono a telefono.
*   **Motivo del rifiuto**: due metodi con errori di natura diversa produrrebbero numeri non confrontabili sotto lo stesso nome. L'app misura solo in RAW, altrimenti si rifiuta e lo spiega.

### Alternativa E: un file per patch, scelto a mano sulla TV

*   **Pro**: niente sincronizzazione, quindi niente errori di sincronia.
*   **Contro**: almeno 14 tocchi e passaggi tra telecomando e telefono a ogni misura, con il telefono che deve restare fermo.
*   **Motivo del rifiuto**: muovere le mani tra telecomando e telefono sposta il telefono, e una misura plug-and-play è un requisito del prodotto.

### Alternativa F: calendario fisso nell'app più indice della patch a impulsi nelle pause nere

*   **Pro**: l'app sa in ogni istante quale patch aspettarsi.
*   **Contro**: il calendario starebbe in due posti, nel video e nell'app, quindi una chiavetta con un video vecchio si desincronizza in silenzio. Gli impulsi aggiungono luce nelle pause che servono a far recuperare l'ABL.
*   **Motivo del rifiuto** (dopo la revisione del brief): due fonti di verità sulla sequenza. Le patch si trovano dalla traccia, e ID e versione stanno nel preambolo.

### Alternativa G: finestre al codice 723 (1000 nits) in un unico video con la calibrazione

*   **Pro**: un solo video, metadati coerenti, calibrazione e misura nello stesso passaggio.
*   **Contro**: sulle TV che superano i 1000 nits ma tagliano al valore dei metadati, il picco sottostima la capacità della TV.
*   **Motivo del rifiuto**: il QN90A supera i 1000 nits, quindi il "picco" misurerebbe il limite del video e non quello della TV.

### Alternativa H: finestre al codice 940 con metadati a 1000 in un unico video

*   **Pro**: un solo video, la TV viene spinta al massimo.
*   **Contro**: il video supera il massimo che dichiara. Le TV con tone mapping dinamico gestiscono questa incoerenza in modo diverso per ogni marca.
*   **Motivo del rifiuto**: un risultato che dipende da come ogni marca tratta metadati incoerenti non è confrontabile tra TV. Si preferiscono due video, ognuno coerente con i propri metadati, più l'indicatore c.

### Alternativa I: esposizione regolata in modo continuo (segnale tenuto al 40–60%)

*   **Pro**: ogni frame ha il segnale nella zona migliore del sensore.
*   **Contro**: dopo ogni pausa nera la regolazione deve ritrovare il livello, quindi i primi frame di una patch, cioè proprio il picco, possono uscire saturi o troppo scuri. In più serve sapere in tempo reale a che punto della sequenza si è.
*   **Motivo del rifiuto**: il picco si perderebbe proprio nei frame in cui si misura. Si usa una scala fissa per video (sezione 4); la scelta si riapre se la v0 dà meno di 10 frame validi nei primi 3 s.

### Alternativa J: mirino centrale sull'anteprima

*   **Pro**: è familiare a chi usa una fotocamera.
*   **Contro**: a 1–3 cm l'immagine è sfocata, e un flusso di anteprima in più potrebbe non combinarsi con il RAW sul telefono.
*   **Motivo del rifiuto** (dopo la revisione del brief): un mirino su un'immagine sfocata non aiuta a centrare. Al suo posto ci sono la barra del segnale, l'avviso di saturazione e l'indicazione di centratura dai quadranti.

### Alternativa K: metodo "null exposure" su JPEG del prototipo web

*   **Pro**: già scritto e funzionante nel browser.
*   **Contro**: misura dopo la curva tonale del telefono e dipende da un'ancora presunta (bianco SDR a 160 nits).
*   **Motivo del rifiuto**: l'errore dell'ancora presunta non è conoscibile. Del prototipo restano l'approccio di `test.js`, cioè una fotocamera finta nei test, e la geometria delle finestre di `pattern.html`.

### Alternativa L: sequenze doppie "1000" e "4000" per scoprire se la TV modifica i mezzitoni

*   **Pro**: confrontando il 203 letto nelle due sequenze si vede se la TV cambia la curva in base ai metadati.
*   **Contro**: raddoppia i video da generare, verificare e spiegare.
*   **Rinviata**: l'indicatore c fa lo stesso confronto (metadati a 1000 contro 10000) con un video in meno. Si riapre se c risulta difficile da interpretare.

### Alternativa M: centratura della calibrazione sempre con l'equazione nominale

*   **Pro**: un solo modo di centrare la scala, anche nelle ricalibrazioni.
*   **Contro**: ogni ricalibrazione riparte dall'errore dell'ISO nominale, anche quando una k dello stesso telefono è già nota.
*   **Motivo del rifiuto** (D1): usare la k già salvata costa una sola condizione e centra meglio.
*   **Ripresa dopo l'ADR 0010** (drift report della M4, decisione dell'autore): non c'è più una k salvata, quindi ogni calibrazione, anche una ricalibrazione nella stessa sessione, parte dalla stima nominale. La calibrazione della M4 è riuscita così.

### Alternativa N: abbinare le patch con finestre temporali dal manifest

*   **Pro**: ogni patch ha una posizione attesa nel tempo, quindi un tratto perso non sposta gli altri.
*   **Contro**: dipende dalla velocità del lettore della TV e dall'istante in cui la persona preme Play.
*   **Motivo del rifiuto** (D2): l'abbinamento in ordine non dipende dall'orologio. Con durate diverse tra segmenti vicini (A3) uno slittamento si vede subito.

### Alternativa O: scala di 8 gradini ×2 solo per la calibrazione

*   **Pro**: almeno 4 gradini validi sulla patch a 203 nits, quindi il fit a·(t+δ) potrebbe restare nell'app.
*   **Contro**: un secondo tipo di scala, meno frame per gradino e meno margine sulla centratura (circa ±1,5 EV).
*   **Motivo del rifiuto** (A1): il confronto tra gradini vicini trova già l'errore sui tempi brevi, dove conta. Il fit resta nella v0.

### Alternativa P: 5 gradini ×4 per coprire fino a ~15000 nits

*   **Pro**: copertura più ampia con il controllo di linearità.
*   **Contro**: i frame validi scendono da 2 su 4 a 2 su 5, proprio sul rischio più grande (pochi RAW al secondo).
*   **Motivo del rifiuto** (A2): la copertura di ~36–3840 nits basta per il QN90A. Per TV più luminose si sposta il punto di partenza della scala dopo la v0.

## Rischi

| Rischio | Meccanismo che lo contiene | Dove |
|---|---|---|
| Il QN90A non entra in HDR10 dalla chiavetta | Clip di prova di 30 s all'inizio di M0, prima di ogni altra cosa | Q1, piano M0 |
| Il RAW del Find X9 non è lineare o è già elaborato | Fit su ≥ 8× nella v0; confronto tra gradini in calibrazione e in ogni finestra | G1, sezione 2 |
| Troppo pochi frame RAW al secondo per il picco | Misura in v0 con la piccola app; condizione dei 10 frame validi; `POCHI_FRAME` | Sezione 4, sezione 7 |
| Zona valida più stretta di 16×, quindi buchi nella copertura | Misurata in v0 (12,8–13,0×); ADR 0011: limite basso al 3%, zona 21× | Sezione 4 |
| TV oltre i 3840 nits | Fuori copertura: `SATURO`, mai un numero senza controllo; dopo la v0 si può spostare la scala | Sezione 4 |
| TV sotto i 400 nits | Non calibrabile, limite dichiarato | Sezione 7 |
| La TV non mostra 203 nits giusti | Nits sempre STIMATI con l'ipotesi; controllo di forma; CUJ 4 | Sezione 3 |
| Errore di sincronia | ID e versione nel preambolo, durate diverse tra segmenti vicini, motivo per finestra | Sezione 7 |
| Calibrazione vecchia o di un altro telefono | Non si riusa: una calibrazione per sessione (ADR 0010) | CUJ 5 |
| Un numero pubblicato con un'accuratezza non dimostrata | Regole O1–O3, honesty-check in CI | `CONSTRAINTS.md` |
| Crisi fotosensibili | ≤ 1,25 impulsi al secondo, avviso prima della riproduzione | Sezione 7 |

Le altre fonti d'errore della misura, che non fermano il progetto ma restano nei numeri, sono nella tabella della sezione 3.

--------------------------------------------------------------------------------

## Non-Functional Requirements

*   **Privacy**: nessun permesso INTERNET; i dati restano nel telefono. Backup e passaggio a un altro telefono vietati nel manifest (2026-12-23), con il limite scritto nel README: alcuni produttori possono ignorarlo nel passaggio diretto. Le segnalazioni GitHub partono solo se la persona preme "Segnala" e contengono solo i dati elencati nella sezione 10. Il fingerprint del sistema resta solo nel telefono che ha fatto la calibrazione.
*   **Prestazioni**: ogni frame RAW viene ridotto e chiuso prima che arrivi il successivo (`maxImages` = 3), e la riduzione legge solo la zona di misura. Il frame rate effettivo si misura in v0 (Q2).
*   **Compatibilità dei dati**: `schemaVersion` su calibrazioni, CSV e manifest. Uno schema sconosciuto non viene né letto né sovrascritto.
*   **Distribuzione**: l'applicationId è fisso dalla prima build. Le calibrazioni si possono esportare, perché il passaggio tra canali di distribuzione con chiavi di firma diverse richiede di disinstallare l'app.
*   **Ciclo di vita**: se l'app va in pausa durante una cattura, la cattura si ferma, i dati raccolti si salvano e la misura prende `INTERROTTA`. Gli errori della camera (`onError`, `onDisconnected`) danno `CAMERA_ERRORE`.

--------------------------------------------------------------------------------

## Additional Resources

*   [`brief.md`](brief.md) (brief approvato), [`CONSTRAINTS.md`](../CONSTRAINTS.md).
*   Report di ricerca dell'autore (fuori dal repository).
*   ITU-R BT.2100, [ITU-R BT.2408](https://www.itu.int/dms_pub/itu-r/opb/rep/R-REP-BT.2408-7-2023-PDF-E.pdf) (bianco di riferimento a 203 cd/m²), SMPTE ST 2084.
*   [Metodo NEEA/ENERGY STAR](https://www.energystar.gov/sites/default/files/asset/document/NEEA%20Method%20for%20Measuring%20TV%20Screen-Average%20Dynamic%20Luminance%20with%20a%20Camera%20Photometer.pdf) con fotocamera calibrata sul bianco di ogni TV.

## Future Improvements

*   **Telefoni senza RAW**: il metodo "null exposure" del prototipo come modalità separata, chiaramente etichettata, solo se richiesta.
*   **Validazione con strumento**: con un luminanzimetro in prestito, i dati vanno in `docs/validation/` e trasformano una stima in un errore misurato per quella coppia di telefono e TV.
*   **Y dalla forward matrix al posto del solo verde.** La v0 confronta G con una luminanza Y ricavata da `SENSOR_FORWARD_MATRIX1`. Se Y risulta più stabile al cambio di modalità della TV, il passaggio si decide con un ADR.
*   **Copertura oltre i 3840 nits**, spostando il punto di partenza della scala, se serve per TV più luminose.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

### Milestone

Ogni milestone finisce con i test, un'installazione sul Find X9 quando c'è un'app, e il CANCELLO 3.

| Milestone | Cosa produce | Come si verifica | CANCELLO |
|---|---|---|---|
| **M0** | Due prove a costo zero, poi repository e regole (gruppo 0), scheletro Gradle con `Pq.kt` e il suo test, CI, generatore e verifica dei pattern (gruppo 1). Ordine qui sotto | Il QN90A mostra il badge HDR con il clip di prova e con `1-calibrazione.mp4` (Q1); `verify.py` passa; CI verde | 3, e 4 prima di creare il repository GitHub e prima di ogni push |
| **M1 (v0)** | Piccola app di cattura in `tools/v0/capture/` e script di analisi (gruppo 2) | Report v0 in `docs/validation/`; esito PASS/FAIL per ogni domanda di G1; soglie definitive | 3 (decisione sì/no) |
| **M2** | Nucleo di misura `core/` (gruppo 3) con test JVM | `gradlew :core:test`, copertura ≥ 90% | 3 |
| **M3** | App: compatibilità, permesso CAMERA, cattura RAW e CSV di traccia (gruppo 4: file 19–21, prima parte di 23, 25 e 26) | Il CSV di traccia dell'app, letto da `analyze_dng.py`, dà sulla stessa patch gli stessi S del CSV della piccola app v0, entro la dispersione delle catture v0 della stessa sessione, fatte prima e dopo con il telefono mai toccato (ADR 0015: criterio riscritto **dopo** aver visto i dati; prima era "entro la ripetibilità misurata in v0", 0,08%, e alla lettera non passava). *Esito:* app 0,17–0,26% dalla v0, v0 contro sé stessa 0,32%: PASS con il criterio nuovo (`docs/validation/m3.md`); screenshot | 3 |
| **M4** | Calibrazione, riconoscimento delle patch, misura, risultati, export, Segnala (gruppo 4: file 22 e 24, completamento di 23, 25 e 26) | Calibrazione reale sul QN90A e misura completa da un solo Play. *Esito:* PASS il 2026-12-14, una calibrazione e tre misure riuscite (`docs/validation/m4.md`) | 3 |
| **M5** | Validazione sul QN90A (ADR 0020) e prove rimaste dalla M4 | Misure in 2–3 giorni diversi: ripetibilità (G4), forma PQ dei rapporti, stabilità di c tra le misure della stessa sessione (ADR 0021), con criteri scritti prima delle misure; monitor solo come riferimento STIMATO; dati in `docs/validation/`. *Esito:* chiusa il 2026-12-16 con 2 giorni (ADR 0022): forma PQ e calibrazioni di fila PASS, c stabile PASS, ripetibilità tra giorni (G4) non giudicata, NON VERIFICATA (`docs/validation/m5.md`) | 3 |
| **M5b** | Gamma SDR e regolazione del Game mode, curva PQ a gradini e prove sui metadati HDR (ADR 0020). Progetto approvato il 2026-12-17: `docs/design-m5b.md`, ADR 0024 (scala lenta, gradino singolo, soglia di acceso della gamma) e 0025 (video 4–11, metadati di prova, CSV alla versione 3). Poi video, calcoli in `core`, schermate | Prova del rischio con l'app della v0 prima del codice; criteri B1–B5 e prove R1–R8 del progetto, fissati prima delle misure; dati in `docs/validation/m5b.md`. **Dal 2026-12-20 (ADR 0032)** prima della release: gamma SDR senza calibrazione, prova su una seconda TV, B1, B2 e B5 per il video 12; Curva PQ e R1–R8 dopo. **Dal 2026-12-22 (ADR 0034)** l'app non mostra nits nella prima release; prima della LG la serata "letture migliori" (ADR 0035) | 3 |
| **M6** | Release beta ridotta (ADR 0020), centrata sulla gamma SDR, senza nits (ADR 0034): `/ponytail-audit`, README in inglese, APK firmato, release `v0.9.0-beta` su GitHub. Dopo: post su AVS Forum; IzzyOnDroid e F-Droid più avanti | Release beta pubblicata | 3, poi 4 (repository pubblico) e backup della keystore |

**Ordine di M0.** Prima le prove che possono fermare il progetto, poi il resto:
1.  **Clip di prova HDR10.** Un clip di 30 s con una finestra al codice 573, fatto con un solo comando ffmpeg/x265 con i metadati della sezione 7. Si riproduce sul QN90A dalla chiavetta: badge HDR, sovrimpressioni, ripresa della riproduzione (Q1).
2.  **Camera2 API Probe sul Find X9.** Un'app esistente che elenca le capacità della camera: RAW, `MANUAL_SENSOR`, ISO minimo, apertura, chiavi dinamiche, skew (Q2). I valori servono a calcolare i tempi della v0.
3.  Q8 confermata.
4.  `.gitignore`, poi `git init`.
5.  LICENSE, README, script delle regole e i loro test.
6.  Generatore e verifica dei pattern, poi prova dei tre video sul QN90A.
7.  Scheletro Gradle con `Pq.kt` e il suo test (tabella dorata), non un `core` vuoto.
8.  CI.
9.  Repository GitHub privato e primo push, solo dopo il CANCELLO 4.

Gli ADR si scrivono quando entra la loro dipendenza o la loro decisione, non tutti all'inizio.

I gruppi 3 e 4 descrivono file e responsabilità, non i nomi esatti delle funzioni. Nomi e valori dei test si definiscono con il TDD, dopo la v0, a partire dai comportamenti elencati.

**Identificativo dell'app**: `io.github.sr3diaz.tvnitsmeter` (Q8). Package Kotlin: `io.github.sr3diaz.tvnitsmeter.core` e `io.github.sr3diaz.tvnitsmeter.app`. Nei percorsi qui sotto, `<pkg>` sta per `io/github/sr3diaz/tvnitsmeter`.

### Target Files to Create/Modify

#### Gruppo 0 — Repository e regole (M0)

##### 1. `.gitignore` (Create)

*   **Contenuto**: esclude:
    *   chiavi e segreti: `*.pem`, `*.jks`, `*.keystore`, `local.properties`;
    *   file di build e ambienti: `build/`, `.gradle/`, `.kotlin/`, `.idea/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `.venv/`, `out/` (video generati);
    *   file con dati personali o superati;
    *   il prototipo web: `web/`, `test.js`, `serve.py`, `avvia.bat`.

    Il prototipo non entra nel repository.

##### 1b. `.gitattributes` (Create)

*   **Contenuto**: `* text=auto eol=lf`, più `*.bat text eol=crlf` e `binary` per `*.jar`, `*.mp4`, `*.dng` e `*.png`. Sul PC dell'autore (Windows) git convertirebbe i fine riga, e `gradlew` con i fine riga di Windows non parte in CI.

##### 2. `LICENSE` (Create)

*   **Contenuto**: testo integrale della GPLv3.

##### 3. `README.md` (Create in M0, completato in M6)

*   **Contenuto**:
    *   cosa fa l'app; cosa è misurato e cosa è stimato (O2); la copertura dichiarata;
    *   la dichiarazione che il codice è scritto con l'IA e che l'autore non programma (O4);
    *   l'uso dei tre video passo passo, con le liste di controllo e il distanziale;
    *   i telefoni provati;
    *   la nota per correggere i vecchi dati del prototipo.

    Nessuna accuratezza senza un riferimento a `docs/validation/` (O3).

##### 4. Istruzioni per l'IA (Create, dopo il CANCELLO 2; non pubblicate)

*   **Contenuto**: decisioni prese, comandi adb e di build, struttura, regole del prompt di sviluppo, milestone raggiunta, e la riga "Leggi CONSTRAINTS.md prima di scrivere codice. Non indebolirlo per far passare una modifica."

##### 5. `scripts/floor-guard.mjs` e `scripts/floor-guard.test.mjs` (Create)

*   **Contenuto**: controllo Node sul diff rispetto a una base, passata con `--base`. Copre **tutte** le voci del floor di `CONSTRAINTS.md`:
    *   soppressioni (`@Suppress`, `@SuppressLint`, `tools:ignore`, `lint-baseline.xml`, `# noqa`, `# type: ignore`);
    *   test saltati o cancellati (`@Ignore`, `@Disabled`, `assume*`, `exclude`, `pytest.mark.skip`, `xfail`);
    *   asserzioni rimosse: il numero di chiamate `assert` nei file di test scende, e il messaggio di commit non ha la riga `Test-removal-reason:`;
    *   lavoro a metà (`TODO()`, `NotImplementedError`, `catch` vuoti);
    *   file di segreti aggiunti;
    *   dipendenze proprietarie (`com.google.android.gms`, `firebase`, `mlkit`);
    *   il permesso INTERNET aggiunto in un `AndroidManifest.xml`;
    *   nuove righe di dipendenza, plugin Gradle applicati (`alias(`, `id(`, `kotlin(`), voci nuove di librerie o plugin nel catalogo `libs.versions.toml` (ADR 0007, aggiunto alla fine di M0), modifiche a `Thresholds.kt`, nuovi `disable` di Lint o righe cambiate nelle tabelle di `CONSTRAINTS.md`, senza un file nuovo in `docs/adr/` nello stesso diff.

    Uscita: 0 pulito, 1 violazione, 2 impossibile eseguire.
*   **`floor-guard.test.mjs`** (`node --test`): per ogni regola, un diff con la violazione e uno pulito.

##### 6. `scripts/honesty-check.py` e `scripts/test_honesty_check.py` (Create)

*   **Contenuto**: Python, solo libreria standard. Controlla `README.md`, `app/src/main/res/values*/strings.xml` e `fastlane/**/*.txt`.
    *   Una riga fallisce se contiene, senza distinguere maiuscole e minuscole:
        *   il simbolo `±`;
        *   una parola che inizia per "accura" o "precis";
        *   una percentuale a meno di 40 caratteri dalle parole "errore" o "error".
    *   La riga passa comunque se contiene un percorso `docs/validation/`.
    *   Uscita 0/1, con l'elenco delle righe; 2 se un file non si legge (aggiunto in M0).
    *   Nelle stringhe dell'app si scrive "modalità di riferimento (Film)" e "atteso 2,039, tolleranza 5%", mai "accurata" o "±".
*   **`test_honesty_check.py`** (pytest): una riga che fallisce e una che passa per ogni regola.

##### 7. `docs/adr/` (Create)

*   **Contenuto**: un ADR per decisione, scritto quando la decisione entra nel codice:
    *   **0001 (M0):** perché l'ancora è la patch PQ a 203,7 nits sulla stessa TV.
    *   **0002 (M0):** perché l'ISO nominale non entra nel calcolo.
    *   **0003 (M0):** perché i video sono tre (calibrazione separata) e c'è l'indicatore c.
    *   **0004 (M2):** perché `core` usa kotlinx-serialization-json. Il JSON di sistema di Android non esiste in un modulo JVM puro.
    *   **0005 (M0):** le dipendenze di sviluppo e CI (numpy, colour-science, pytest, ruff; poi rawpy, exifread, fdroidserver), perché ognuna serve, le versioni di Python, Node e ffmpeg/x265, e la CI: azioni di GitHub fissate allo SHA, gitleaks, osv-scanner, ffmpeg per Linux e quando gira il lavoro dei video.
    *   **0006 (M0):** la build JVM: JDK 21, Gradle, Kotlin, Kover e JUnit, con le versioni e il perché. Un gruppo di dipendenze nuove ha sempre un ADR nuovo nello stesso commit, perché floor-guard lo chiede (aggiunto in M0, attività 11).
    *   **0007 (M0):** anche i plugin Gradle e le voci nuove del catalogo sono dipendenze e chiedono un ADR (aggiunto alla fine di M0, dal drift report).
    *   **0008 (M3):** plugin Android, API 37 e i controlli di Lint che dipendono dalla rete (`GradleDependency`, `AndroidGradlePluginVersion`), spenti con `disable` (A5).
    *   **Codifica di ripiego dei video**, solo se il QN90A non accetta il lossless (M0).

    Il commit che crea `Thresholds.kt` (M2) cita come fonte il report v0 in `docs/validation/`.

##### 8. `docs/validation/README.md` (Create)

*   **Contenuto**: formato dei file di validazione. È l'unico posto da cui README e app possono citare un'accuratezza.
    *   Ogni file è un CSV che inizia con `# schemaVersion=1`.
    *   Colonne: `date`, `phone`, `tv`, `picture_mode`, `patch`, `window_pct`, `exposure_ns`, `s`, `ratio`, `nits_est`, `reference_instrument`, `reference_nits`, `note`.

##### 9. Scheletro Gradle: `settings.gradle.kts`, `build.gradle.kts`, `gradle.properties`, `gradle/libs.versions.toml`, wrapper, `core/build.gradle.kts`, `core/src/main/kotlin/<pkg>/core/Pq.kt` e il suo test (Create)

*   **Contenuto**:
    *   moduli `:core` (Kotlin JVM) e `:app` (Android, aggiunto in M3);
    *   versioni fissate in `libs.versions.toml` alla stabile più recente il giorno di M0, verificate sulla documentazione ufficiale, salvo i vincoli di compatibilità: Gradle 9.8.1 e non 9.9.3, l'ultima versione pienamente compatibile con Kotlin 2.5.0 (ADR 0006);
    *   `dependencyLocking { lockAllConfigurations() }` in tutti i moduli; i `gradle.lockfile` si generano con `gradlew :core:dependencies --write-locks` (da M3 anche `:app:dependencies`; il task `dependencies` senza modulo gira solo sul progetto principale, verificato in M0) e stanno nel repository, per osv-scanner e per le build riproducibili;
    *   plugin `org.jetbrains.kotlin.plugin.serialization` su `:core`, da M2 insieme alla dipendenza (ADR 0004);
    *   `allWarningsAsErrors = true` e Kover con la regola ≥ 90% sulle righe di `core`;
    *   nel task dei test di `core`, `inputs.file("../patterns/pq_golden.csv")`, così Gradle rifà i test quando la tabella cambia.

    Un avviso nuovo che arriva con un aggiornamento di versione si sistema nello stesso commit dell'aggiornamento, mai con una soppressione.

##### 10. `.github/workflows/ci.yml` (Create in M0, esteso nelle milestone successive)

*   **Contenuto**: a ogni push su un ramo e a ogni pull request, con `actions/checkout` e `fetch-depth: 0`:
    *   `ruff check patterns scripts tools` (`tools` da M1), `pytest patterns scripts`, `node --test "scripts/*.test.mjs"`;
    *   `gradlew :core:build :core:koverVerify`, e da M3 anche `assembleDebug lint`;
    *   `node scripts/floor-guard.mjs --base <base>`: nelle pull request `origin/${{ github.base_ref }}`, nei push `${{ github.event.before }}`, e al primo push l'albero vuoto di git;
    *   `python scripts/honesty-check.py`;
    *   `gitleaks dir . --redact --no-banner` e `osv-scanner scan source -r .`, prima dei passi che creano file.

    `gen.py` e `verify.py` girano solo a mano (`workflow_dispatch`) o quando si pubblica una release, non a ogni push: il repository è privato e i minuti di CI sono limitati (decisione dell'autore, M0, attività 12).

    Le azioni sono fissate allo SHA del commit; azioni e strumenti hanno le versioni dell'ADR 0005. Dettagli nell'ADR 0005: `persist-credentials: false`, solo rami nei push (non i tag), `timeout-minutes: 90` per i video, e un frame codificato con libx265 che ne stampa la versione. gitleaks gira solo in CI: sul PC troverebbe `key.pem`, che git ignora.

#### Gruppo 1 — Pattern (M0)

##### 11. `patterns/manifest.json` (Create)

*   **Contenuto**: unica fonte delle sequenze. Contiene:
    *   `schemaVersion`;
    *   `encoding`: `lossless`, oppure il ripiego scelto con un ADR;
    *   `preamble`: codice 509, `windowPct` 10, inizio 1,0 s, bit0 0,4 s, bit1 0,8 s, pausa dopo ogni impulso 0,4 s, 4 bit di ID e 4 di versione, dal più significativo;
    *   `gapS` = 5, la pausa nera dopo ogni segmento;
    *   `leadS` = 10;
    *   risoluzione e fps;
    *   `blackCode` = 64, il nero di fondo;
    *   `sequences`: per ognuna id, versione, file, trasferimento (`pq` o `bt709`), `masterDisplay`, `maxCll`, `maxFall` e l'elenco ordinato dei segmenti. Ogni segmento ha `role` (`shape100`, `anchor203`, `shape400`, `midtoneCheck`, `window`), `code`, `nits`, `windowPct`, `durationS` e `sustained`.
    *   `nits` è il valore PQ del codice con tre decimali (99,913, 203,703, 401,455, 10000), `null` nel video SDR. I valori arrotondati 99,9 e 401,5 si scostano più dello 0,01% dal valore esatto (aggiunto in M0, attività 7). Nel video SDR anche `masterDisplay`, `maxCll` e `maxFall` sono `null`.

    I contenuti sono quelli delle tabelle della sezione 7. Le durate sono valori di partenza: si confermano in v0.

##### 12. `patterns/gen.py` (Create)

*   **Contenuto**: `python patterns/gen.py --manifest patterns/manifest.json --out out/`. Prende i codici direttamente dal manifest. Per ogni sequenza:
    1.  costruisce i frame `yuv420p10le`: piano Y al codice della patch dentro la finestra e 64 fuori; Cb e Cr a 512;
    2.  li passa via stdin a `ffmpeg -f rawvideo -pix_fmt yuv420p10le -s 3840x2160 -r 24 -i - -c:v libx265 -x265-params "<parametri separati da :>"` con le opzioni dei tag colore del contenitore e la codifica del campo `encoding`;
    3.  scrive `<file>.sha256`.

    Opzioni in più nel comando: `-preset fast` (con il lossless cambia velocità e dimensione del file, non i codici), `-tag:v hvc1` e il parametro x265 `log-level=error`.

    Riusa i frame identici al precedente senza ricalcolarli.

##### 13. `patterns/verify.py` (Create)

*   **Contenuto**: `python patterns/verify.py --manifest patterns/manifest.json out/`. Per ogni video:
    1.  `ffprobe -show_streams` controlla primari, trasferimento, matrice e range; `ffprobe -show_frames -read_intervals "%+#1"` legge dal primo frame i dati laterali di mastering e content light level. Tutto si confronta con il manifest. In M0 si verifica anche in quale box del contenitore finiscono questi dati;
    2.  `ffmpeg` decodifica un frame a metà di ogni segmento e controlla che il piano Y al centro della finestra sia esattamente il codice atteso, e che Cb = Cr = 512;
    3.  controlla la durata totale.

    Uscita 0/1 con l'elenco dei segmenti sbagliati.

##### 14. `patterns/pq_golden.csv`, `patterns/conftest.py`, `patterns/test_manifest.py`, `patterns/requirements-dev.txt` (Create)

*   **Contenuto**:
    *   **`pq_golden.csv`**: i codici da 64 a 940 con i nits calcolati da colour-science (`colour.models.eotf_ST2084`), un'implementazione indipendente da `Pq.kt`. I test Kotlin lo leggono da `../patterns/`.
    *   **`conftest.py`**: registra l'opzione `--write-golden`. Con `pytest patterns --write-golden` il CSV si rigenera.
    *   **`test_manifest.py`**:
        *   campi obbligatori presenti; ID unici;
        *   ogni codice del manifest coincide con il valore di colour-science entro lo 0,01%, e il codice 64 entro 0,001 nits in valore assoluto (vale 0, quindi lo scarto relativo non ha senso);
        *   ≤ 3 impulsi al secondo;
        *   video di calibrazione con `shape100`, `anchor203` e `shape400`;
        *   due segmenti vicini con durate che differiscono di almeno il 25% (A3);
        *   durata del video di misura ≤ 10 minuti.
    *   **`requirements-dev.txt`**: numpy, colour-science, pytest, ruff, con le versioni fissate.

#### Gruppo 2 — Prova senza app (M1, v0)

##### 15. `tools/v0/capture/` (Create)

*   **Contenuto**: la piccola app di cattura della v0, usa e getta (A4).
    *   È un progetto Gradle separato: non entra nel `settings.gradle.kts` principale, non conta nella copertura e la CI non la compila. Si committa, così la v0 si può rifare.
    *   Valgono le regole del floor di `CONSTRAINTS.md` (niente soppressioni, niente segreti, niente INTERNET), non le soglie numeriche.
    *   Una sola activity. Apre la camera 2, avvia `setRepeatingBurst` con una lista di tempi e scrive un CSV con le colonne "Frame" della sezione 9.
    *   La lista dei tempi si passa all'avvio con un extra dell'intent (`adb shell am start -n … --es times "…"`). Servono due serie: la scala ×4 della sezione 4, calcolata dall'ISO minimo e dall'apertura letti in M0, per frame rate, banding e accettazione; e una serie a passi piccoli su almeno 8× dentro la zona valida, per il fit di linearità.
    *   Salva i DNG con `DngCreator` solo per N frame scelti, per non rallentare la raffica.
    *   *Esito di M1:* i tempi sono stati scelti a mano dal fattore misurato (calibrazione ×2, misura ×3,3–3,5, linearità a passi piccoli), non con la scala ×4. Il CSV non ha `banding`, `segment`, `accepted` e `reject_reason`: li calcola lo script al PC. La durata della cattura si passa all'avvio (`--ei seconds`).
    *   Si installa con `adb install`, i file si copiano sul PC con `adb pull`.

##### 16. `tools/v0/analyze_dng.py`, `tools/v0/README.md`, `tools/v0/requirements.txt` (Create)

*   **Contenuto**:
    *   **`analyze_dng.py`** legge i CSV della piccola app e i DNG, letti con rawpy (exifread non serve: ADR 0009). I file stanno in cartelle `<sessione>/<cattura>/`: la sessione è `AAAA-MM-GG` o `AAAA-MM-GG-<nome>`, la cattura è `calibrazione`, `linearita` o `misura`, con `-2`, `-3` per le ripetizioni (ADR 0010). Calcola S, la frazione satura, il banding, il CV, i quadranti e il confronto tra gradini (A1) come nella sezione 2. Larghezza della zona valida e DNG del banding solo dai frame delle patch (ADR 0012). Non calcola sustained, c, `POCHI_FRAME` e `PARAMETRI_CAMBIATI`, che arrivano con `core` in M2. Stampa:
        *   il fit di linearità a·(t+δ), su tempi scelti apposta con escursione ≥ 8×;
        *   i rapporti 203/100 e 400/203;
        *   il banding per tempo e il periodo del PWM in righe; la frequenza in hertz solo se il telefono dà lo skew (A6);
        *   il frame rate, dai timestamp del CSV;
        *   la media della zona quando il primo pixel supera l'80% (larghezza vera della zona valida, sezione 4);
        *   il fattore tra la stima nominale del tempo e il valore reale;
        *   la dispersione di S_203 tra le calibrazioni di una sessione e lo scarto dopo un rimontaggio (ADR 0010).

        Scrive `docs/validation/v0-<data>.csv` nel formato del file 8.
    *   **Criteri PASS/FAIL**, uno per ogni domanda di G1:

        | Domanda | PASS se |
        |---|---|
        | HDR10 dalla chiavetta | badge HDR visibile (scritto a mano nel README della v0) |
        | Linearità | pendenza log-log 1,00 ± 0,02 e residui sotto il 2% su ≥ 8×; A1 entro il 2% in ogni patch |
        | Rapporti | 2,039 e 1,971 entro il 5% |
        | Banding | CV sotto il 3%; il banding per righe ai tempi di 0,1–2 ms si mostra e non decide (ADR 0012) |
        | Frame rate | almeno 10 frame validi nei primi 3 s di una patch |
        | Ripetibilità nella sessione (ADR 0010) | dispersione di S_203 sotto il 3% su 2–3 calibrazioni di fila, telefono mai toccato |
        | Rimontaggio (ADR 0010) | solo informativo: scarto di S_203 dopo aver tolto e rimesso il telefono |

        Uscita dello script: 0 se ogni riga è PASS o INFO, 1 almeno un FAIL o MANCA, 2 impossibile eseguire. Fino a M2 le soglie stanno nello script; da M2 lo script le legge da `core/src/main/kotlin/<pkg>/core/Thresholds.kt`, che resta l'unica fonte.
    *   **`README.md`** contiene la procedura per l'autore, in italiano:
        1.  badge HDR, sovrimpressioni e ripresa della riproduzione sul QN90A;
        2.  installazione della piccola app con `adb install`;
        3.  cattura su ogni patch, con il telefono appoggiato con il distanziale;
        4.  copia sul PC con `adb pull` ed esecuzione dello script;
        5.  ripetibilità: 2–3 calibrazioni di fila nella stessa sessione, poi una dopo un rimontaggio (ADR 0010); altri giorni facoltativi.

#### Gruppo 3 — Nucleo di misura `core/` (M2)

##### 17. `core/src/main/kotlin/<pkg>/core/` (Create)

*   **Contenuto**: un file per responsabilità. Ogni comportamento elencato ha almeno un test (file 18).
    *   **`Pq.kt`**: conversioni PQ della sezione 2 (creato in M0).
    *   **`Thresholds.kt`**: tutte le soglie del documento, ognuna con una riga che dice il motivo e se è provvisoria; i valori provvisori si confermano in v0. Si cambiano solo con un ADR.
    *   **`Frame.kt`**: metadati del frame, riduzione di una zona di pixel in un riassunto (medie per canale, quadranti, massimo, frazione satura, banding dal profilo per righe) e calcolo di S. Riceve pixel e metadati come tipi semplici, mai `Image`.
    *   **`Acceptance.kt`**: regole della sezione 6.
    *   **`Linearity.kt`**: confronto tra gradini vicini su frame consecutivi, con la mediana (sezione 2).
    *   **`ExposureLadder.kt`**: la scala fissa per calibrazione e misura, la centratura (D1) e la copertura (sezione 4).
    *   **`Manifest.kt`**: lettura del manifest con kotlinx-serialization.
    *   **`Segmenter.kt`**: acceso o spento per frame, preambolo, abbinamento in ordine, durate (sezione 7).
    *   **`Calibration.kt`**: calibrazione dal blocco 100/203/400 per la sessione, riuscita o rifiutata, e i suoi numeri per l'intestazione del CSV (ADR 0010).
    *   **`Measurement.kt`**: picco, sustained, c, spettro, CV, banding, motivo per finestra con la sua priorità (sezioni 2, 5, 7 e 9), e lo scarto del controllo incrociato (CUJ 4).
    *   **`Reading.kt`**: `Value` con `kind`, `Reading` e `Reason` (sezione 9).
    *   **`Repeatability.kt`**: dispersione dalle intestazioni dei CSV (sezione 9).
    *   **`Csv.kt`**: formato dell'intestazione, dei frame e dei risultati, con `Locale.ROOT`.
    *   **`CompatReport.kt`**: idoneità della camera e corpo della issue, con il limite sull'URL codificato (sezione 10).

##### 18. `core/src/test/kotlin/<pkg>/core/` (Create)

*   **Contenuto**: test JVM, scritti con il TDD. Comprendono `FakeSensor`, un sensore finto ripreso dall'approccio di `test.js`, che genera buffer Bayer, in tutte e quattro le disposizioni, con:
    *   livello del nero per canale;
    *   rumore con seme fisso;
    *   clipping;
    *   tempo di esposizione arrotondato al passo del sensore, come fa un telefono vero;
    *   offset δ sul tempo, che deve far scattare `NON_LINEARE` ai tempi brevi;
    *   modulazione PWM letta riga per riga con lo skew;
    *   calo lento dell'ABL;
    *   frame persi;
    *   zona riempita solo in parte.

    *In M2:* `FakeSensor` fa mosaico, nero per canale, rumore e clipping. ABL, offset δ, tempi arrotondati, frame persi e riempimento parziale stanno nelle tracce finte dei test di linearità e misura (`FakeTrace`). Lo skew del rolling shutter non è simulato: il Find X9 non lo riporta e il banding non scarta (ADR 0012). È un limite noto dei test.

    **Regola** (da `CONSTRAINTS.md`): ogni soglia ha un test appena sopra e uno appena sotto, nel verso che la regola dichiara. I valori attesi vengono da fonti indipendenti dal codice testato: tabella dorata, formula, sensore finto con valori noti. Comportamenti minimi da coprire:
    *   **PQ:** tabella dorata.
    *   **Riduzione:** saturazione appena sopra e appena sotto lo 0,1%; CV appena sopra e sotto il 3% (il banding per righe si salva, non scarta); A1 appena sopra e sotto il 2%; riempimento appena sopra e sotto il 3% rispetto alla patch a 203 (ADR 0013).
    *   **Linearità:** sensore lineare, che passa; mediana dei rapporti appena dentro e appena fuori il 2%; offset δ, che dà `NON_LINEARE`; calo dell'ABL, che **non** dà `NON_LINEARE`.
    *   **Sfarfallio:** CV appena sopra e sotto il 3%; calo dell'ABL, che non alza il CV.
    *   **Accettazione:** un caso per ogni parametro cambiato.
    *   **Segmentazione:** traccia perfetta; soglia acceso/spento appena sopra e sotto; durate appena dentro e appena fuori ±10%; tratto mancante, che dà `SINCRONIA_PERSA` dal segmento dopo, con i segmenti prima validi; tratto in più; ID sconosciuto, che dà `VIDEO_NON_VALIDO`; video di misura avviato con Calibra.
    *   **Calibrazione:** rapporti appena dentro e fuori il 5% (`FORMA_PQ`); TV uniformemente più luminosa del 20%, che passa (è il limite noto, documentato nel test); centratura sbagliata di più di 2 EV, che dà `SATURO` o `SEGNALE_BASSO` e non `NON_LINEARE`. (Chiave di validità, RECHECK, import e il file delle calibrazioni con il suo schema tolti dall'ADR 0010.)
    *   **Misura:** picco e sustained su tracce note; `POCHI_FRAME`; c con e senza avviso a parità di modalità; spettro appena sopra e sotto il 5%; finestra satura mentre le altre restano valide; priorità dei motivi; scarto del controllo incrociato come `Value` STIMATO.
    *   **Scala:** limiti del range del sensore; sfalsamento solo verso l'alto; 2 gradini validi appena dentro 36 e 3840 nits, 1 solo appena fuori; meno di 2 gradini, che dà `SATURO` o `SEGNALE_BASSO`.
    *   **CSV:** punto decimale con `Locale.ITALY` attivo; andata e ritorno dell'intestazione.
    *   **Compatibilità:** niente fingerprint nel corpo della issue; URL codificato appena sotto e appena sopra 6000 caratteri; rifiuto senza RAW, senza `MANUAL_SENSOR` e con un mosaico non Bayer; accettazione di RGGB, GRBG, GBRG e BGGR, con i verdi nella posizione giusta.
    *   **Ripetibilità:** meno di 3 misure, nessun valore; 3 misure, dispersione nota.

#### Gruppo 4 — App Android (M3–M4)

Tutti i file Kotlin stanno in `app/src/main/kotlin/<pkg>/app/`, le risorse in `app/src/main/res/`.

##### 19. `app/build.gradle.kts` e `app/src/main/AndroidManifest.xml` (Create, M3)

*   **Contenuto**:
    *   **Build**:
        *   applicationId (Q8), minSdk 29, compileSdk e targetSdk 37 (ADR 0008), dipendenza `:core`;
        *   `lint { warningsAsErrors = true; abortOnError = true }` senza baseline. Gli ID dei controlli che dipendono dalla rete vanno in `disable`, elencati nell'ADR 0008 (A5);
        *   un task che copia `../patterns/manifest.json` in `app/build/generated/assets/` prima della build, registrato come cartella di asset;
        *   nessuna firma di release in Gradle: si firma dopo, con `apksigner` (ADR 0059).
    *   **Manifest**: permessi `CAMERA` e `VIBRATE`; `uses-feature android.hardware.camera.any`; le tre activity, con `exported` solo su quella di avvio. In M3: solo CAMERA, `MainActivity` e `RunActivity`; VIBRATE e `ResultsActivity` entrano in M4.

##### 20. `CameraProbe.kt` (Create, M3)

*   **Contenuto**: elenca le camere con `CameraManager` e legge le chiavi elencate nella sezione 4 e quelle annunciate in `getAvailableCaptureResultKeys()`. Passa i dati a `core` per l'idoneità e per la segnalazione.

##### 21. `RawCapture.kt` (Create, M3)

*   **Contenuto**: apre la camera scelta, crea l'`ImageReader` e la sessione, e avvia `setRepeatingBurst` con la scala calcolata da `core`. Abbina `Image` e `TotalCaptureResult` per timestamp, copia la zona (sezione 4), chiama la riduzione di `core` e chiude l'`Image`. Si ferma da sola dopo la durata del manifest più 15 s. Gestisce `onError`, `onDisconnected` e l'interruzione per pausa dell'app. In M3 il CSV di traccia (intestazione, frame e risultati della sezione 9, scritto da `core`) lo salva `RunActivity`, con `AtomicFile`, come `calibrazione-<AAAAMMGG-HHMMSS>.csv`; `tvId` e `pictureMode` restano vuoti fino a M4. Errori di cattura e frame persi (`failures`, `orphans`) si vedono solo sullo schermo fino a M4.

##### 22. `Store.kt` (Create, M4)

*   **Contenuto**: legge e scrive l'elenco delle TV e i CSV, con il formato di `core`. Dall'ADR 0010 non c'è `calibrations.json` con le calibrazioni salvate: export, import e `imported` sotto non valgono più.
    *   scrittura con `android.util.AtomicFile` (`startWrite`, poi `finishWrite`, oppure `failWrite` in caso di errore);
    *   schema sconosciuto né letto né sovrascritto;
    *   export con la voce della TV e senza fingerprint;
    *   import marcato `imported`.

##### 23. `MainActivity.kt` (Create in M3, completata in M4)

*   **Contenuto**: solo `android.app.Activity` e View di sistema; gestisce i `WindowInsets`.
    *   **Permesso CAMERA:** chiesto con `requestPermissions` al primo avvio. Se la persona rifiuta, una frase spiega che senza fotocamera l'app non misura. Se la persona ha scelto di non essere più chiesta, un pulsante apre le impostazioni dell'app.
    *   **M3:** mostra l'idoneità (o il motivo per cui il telefono non è idoneo) e i pulsanti Segnala e Copia, sempre: servono anche per aggiungere un telefono provato al README. Se il telefono è idoneo c'è anche il pulsante "Cattura di prova", che apre `RunActivity` sulla camera scelta. Il titolo della issue è "Compatibilità: <marca> <modello>", uguale in tutte le lingue.
    *   **M4:** mostra l'elenco delle TV, Nuova TV, Calibra, Misura (HDR10 o SDR, con il campo "modalità misurata"), Controllo con schermo di riferimento, Esporta, Importa e Compatibilità.

##### 24. `RunActivity.kt` e `ResultsActivity.kt` (Create, M4; `RunActivity` nata in M3)

*   **M3:** `RunActivity` ospita l'inquadratura (sezione 4) e la cattura di prova, così `MainActivity` resta solo permesso e compatibilità. Il layout è costruito nel codice; `activity_run.xml` arriva in M4 con la lista di controllo. Una cattura in corso è il suo unico stato: se l'app va in pausa o la schermata viene ricreata (per esempio ruotando il telefono), la cattura finisce come interrotta.

*   **Contenuto**: solo `android.app.Activity` e View di sistema; ognuna gestisce i `WindowInsets`.
    *   **`RunActivity`**:
        *   prima della cattura: lista di controllo da confermare, avviso di fotosensibilità, durata del video;
        *   durante la cattura: barra del segnale, avviso di saturazione e indicazione di centratura dai quadranti; schermo sempre acceso; vibrazione sugli errori.
    *   **`ResultsActivity`**: tabella dei `Reading`, ognuno con la sua etichetta e il suo motivo; gli avvisi della misura; il pannello "Perché questo numero?"; la dispersione (G4); l'export del CSV.

##### 25. Risorse: `res/layout/activity_main.xml`, `activity_run.xml`, `activity_results.xml`, `res/values/themes.xml`, icona adattiva in `res/mipmap-anydpi/` (con minSdk 29 il suffisso `-v26` è inutile) (Create, M3; layout di Run e Results in M4)

*   **Contenuto**: layout con le View di sistema; tema basato su `android:Theme.DeviceDefault`; icona adattiva con primo piano e sfondo vettoriali, senza immagini di terzi.

##### 26. `res/values/strings.xml`, `res/values-it/strings.xml` (Create in M3, completati in M4)

*   **Contenuto**: tutte le stringhe in inglese e italiano, comprese le liste di controllo della sezione 7, i testi dei motivi e degli avvisi e l'ipotesi dei nits stimati. Sono soggette a `honesty-check.py`.

#### Gruppo 5 — Pubblicazione (M6)

##### 27. Firma e pubblicazione (ADR 0059: `release.yml` non si crea)

*   **Contenuto**:
    *   `ci.yml` compila l'APK di release non firmato, controlla i permessi con `apkanalyzer` ed esegue `fdroid scanner`;
    *   il lavoro `video` di `ci.yml` genera e verifica i video, a mano o alla release;
    *   l'autore firma sul suo PC con `apksigner`; la chiave non va mai su GitHub;
    *   la release si pubblica a mano, con APK, video e checksum, dopo il CANCELLO 4.

    Il backup della keystore, fuori dal repository, è una condizione del CANCELLO di M6.

##### 28. `fastlane/metadata/android/en-US/` e `it-IT/` (Create)

*   **Quando**: con IzzyOnDroid e F-Droid, dopo la M6 ridotta (ADR 0020).
*   **Contenuto**: `title.txt`, `short_description.txt` e `full_description.txt` per IzzyOnDroid e F-Droid, con la dichiarazione dell'IA e senza accuratezze non giustificate.

#### Altri file

*   **`concepts_brief.md`**: spostato in `docs/brief.md` in M0 (fatto). Le righe su linearità e PWM sono già aggiornate (A1, A6).
*   **`CONSTRAINTS.md`**: già allineato al piano nel giro 2 di revisione:
    *   compilazione con `:core:build` da M0 e `assembleDebug` da M3;
    *   lint da M3, con i soli controlli di rete spenti tramite ADR (A5);
    *   ruff anche su `tools` da M1;
    *   gitleaks (solo in CI) e osv-scanner da M0;
    *   `fdroid scanner` e apkanalyzer da M6;
    *   dimensione dell'APK e copertura di `app` da M3;
    *   regole sui test: confronto tra gradini al posto del fit (A1).

### Verification Plan

Sul PC dell'autore (Windows) i comandi Gradle si scrivono `.\gradlew`; in CI `./gradlew`.

*   **Compilazione**: `gradlew :core:build` senza avvisi (da M0); `gradlew assembleDebug` senza avvisi (da M3).
*   **Test unitari**: `gradlew :core:test`, `pytest patterns scripts`, `node --test "scripts/*.test.mjs"`.
*   **Analisi statica**: `gradlew lint` (da M3), `ruff check patterns scripts tools`.
*   **Copertura**: `gradlew :core:koverVerify` (≥ 90% delle righe di `core`).
*   **Pattern**: `python patterns/gen.py --manifest patterns/manifest.json --out out/`, poi `python patterns/verify.py --manifest patterns/manifest.json out/`, che deve uscire con 0.
*   **Regole**: `node scripts/floor-guard.mjs --base <base>` e `python scripts/honesty-check.py`.
*   **v0 (M1)**: `python tools/v0/analyze_dng.py <cartella>`, che deve uscire con 0 su tutte le domande di G1.
*   **Sul telefono** (da M3, a ogni milestone): `adb install -r app/build/outputs/apk/debug/app-debug.apk` sul Find X9. Screenshot con `adb shell screencap -p /sdcard/screen.png` e poi `adb pull /sdcard/screen.png`, perché su Windows l'uscita binaria diretta si rovina.
*   **Validazione (M5)**:
    *   tre calibrazioni di fila nella stessa sessione, con dispersione di S_203 sotto il 3% (ADR 0010);
    *   rapporti 2,039 e 1,971 entro il 5%;
    *   ripetibilità dei rapporti tra 2–3 giorni diversi (G4); niente confronto con RTINGS (ADR 0020);
    *   stabilità di c (patch di controllo a 203 del video di misura) entro il 5% tra le misure HDR10 della stessa sessione (ADR 0021);
    *   controllo incrociato con il monitor dell'autore (CUJ 4), solo come riferimento STIMATO; confronto assoluto solo con un colorimetro in prestito.

    Tutti i dati vanno in `docs/validation/`. *Esito (ADR 0022):* calibrazioni di fila 0,95% e rapporti entro il 5%, PASS; c stabile, PASS; ripetibilità tra giorni non giudicata (una sola sessione a TV fredda), quindi NON VERIFICATA; monitor −21/−24% come INFO.

--------------------------------------------------------------------------------

*Drafted with EGM*
