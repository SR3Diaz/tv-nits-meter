# ADR 0057 — LG: tutte le misure dalla chiavetta USB, con l'H.264

*   **Stato:** accettato (autore, 2026-12-29), prima di ogni cattura sulla LG. **Aggiornato la stessa sera, sempre prima delle catture:** il colore (B7) si fa, con le regole qui sotto
*   **Data:** 2026-12-29
*   **Aggiorna:** ADR 0032 (punto 5: "con la stessa Xbox e VLC via HDMI")
*   **Fonte:** ADR 0042 (il video H.264 è la versione 2 del video 12), ADR 0029 (video della saturazione), `docs/proposta-equilibrio-colore.md` (la somma)

## Decisione (autore)

1.  **L'Xbox non si porta nell'altra stanza.** Sulla LG tutte le misure si fanno dalla **chiavetta USB**, col lettore della TV e `12-gamma-sdr-h264.mp4`.
2.  **Si rinuncia al confronto tra HEVC e H.264 (B3),** che sulla LG resta **NON VERIFICATO**. All'inizio l'autore aveva tolto anche il colore (B7), perché mancava un video H.264: ora c'è, e **il colore si fa** (autore, stessa sera; sezione "Colore").
3.  **La regola "funziona solo l'H.264: ci si ferma" non vale più:** l'autore ha già deciso di continuare. L'HEVC si prova ad aprire una volta; "non si apre" è un risultato previsto.
4.  **Le altre regole di stop e tutte le soglie restano quelle scritte** (T0–T6, ADR 0032). In più ci si ferma se la pausa fa comparire scritte o spegne lo schermo.

## Valori di partenza (autore, 2026-12-29, prima delle catture)

Dopo le foto dei menu originali l'autore regola **a occhio** overscan, nitidezza, nero e bianco con i video Basic Settings di AVS HD 709. Poi fotografa di nuovo i menu: **quelli sono i valori di partenza per tutte le catture**. Durante le catture cambiano solo Gamma e Colore, nei loro passi. Non è una misura: dice da dove si parte, non che quei valori siano giusti.

## Se `oggi-1` fallisce per lo sfarfallio (autore, 2026-12-29, scritto prima di `oggi-1`)

**Che cosa si era già visto:** solo prove di mira da 15 secondi sul rettangolo bianco in pausa (`out/lg-mira`, MISURATO), nessuna cattura del video. La luce varia del **4,3%** a 8,33 ms (il limite di T2 è 3%), dell'1,4% a 10 ms, da 0,7% a 1,1% a 33, 40 e 50 ms. Ipotesi, NON VERIFICATA: la retroilluminazione pulsa a 100 Hz.

*   **Se T2 di `oggi-1` fallisce solo per lo sfarfallio,** si fanno lo stesso `tempi-100`, `arbitro` e `oggi-2`; poi ci si ferma e decide l'autore. Il FAIL resta scritto e le soglie non cambiano.
*   **Se mancano dei grigi ci si ferma subito,** come prima.
*   **In più, solo INFO:** se T2 fallisce per lo sfarfallio, dopo `oggi-2` si fa una seconda cattura a 10/40/120 ms, `out/lg-extra/tempi-100-bis`. Si confronta con `tempi-100` con i limiti di T1: gamma media entro **0,02**, ogni grigio entro il **2%**. Dice se quella scala è ripetibile. **Non cambia i verdetti T0–T6.**
*   Retroilluminazione e menu non si toccano. **Finché l'autore non decide: niente colore, niente app, niente cambio di Gamma.**
*   *Precisazione di Claude:* "solo per lo sfarfallio" vuol dire CV oltre il 3%, con T0 PASS, tutti i grigi dal 90% al 30% letti e linearità entro il 2%. Se manca una di queste cose ci si ferma subito.

**Esito (2026-12-29):** T2 FAIL solo per lo sfarfallio, in `oggi-1` e `oggi-2`; T0, T1, T4 e T5 PASS; la scala 10/40/120 è ripetibile (INFO). I tempi non spostano la gamma, ma con quelli di oggi l'app rifiuterebbe la misura. Numeri in `docs/validation/m5b.md`. **Fermi: decide l'autore.** Ha deciso di continuare senza l'app: sezione qui sotto.

## Il resto della serata, senza l'app (autore, 2026-12-29, scritto prima di `comando`)

1.  **`comando`,** con i tempi di oggi (8,33/33,3/133 ms), per T3. Cambia solo Gamma, di una posizione: il menu della LG ha **tre valori, 1.9, 2.2 e 2.4** (letti dall'autore); da **2.4** a **2.2**. La regola di T3 è quella scritta nell'ADR 0032.
2.  **`comando-100`,** senza rimettere Gamma in mezzo, a 10/40/120 ms, in `out/lg-extra`: **solo INFO**. Poi il codice dell'app, sul PC, confronta `tempi-100-bis` (prima) e `comando-100` (dopo): deve dare un confronto e gli stessi numeri dello script.
3.  L'autore rimette Gamma a 2.4 e lo rilegge.
4.  **Colore,** con i tempi di oggi e le regole della sezione "Colore". Se il ritorno non sta entro 0,010: nessun verdetto e Colore torna al valore iniziale. **Il limite non si allarga.**
5.  **`inclinata`,** poi **`storta`,** come da piano. `storta` si rilegge anche col codice dell'app: deve dire "zona non riempita", non "sfarfallio".
6.  Alla fine l'autore rimette i menu che decide lui e li rifotografa (prende il posto di "come nelle foto del passo 1").

**Previsione del consigliere, STIMATA:** con Gamma 2.2 la gamma media scende da circa 2,42 a circa **2,2**, tra 2,15 e 2,30. Solo INFO: il verdetto di T3 resta quello scritto.

**Esito (2026-12-29, dopo le catture; `docs/validation/m5b.md`):**

*   T3 PASS (26,94%), T6 PASS (60,5–61,3%). Previsione giusta: gamma media 2,269 con i tempi di oggi, 2,268 a 10/40/120.
*   Il codice dell'app sul PC confronta `tempi-100-bis` e `comando-100` con gli stessi numeri dello script, e per `storta` dice "zona non riempita".
*   Colore: ritorno valido (−0,003). **Candidato, INFO: 47** (somma media 0,999; 1,085 a 50). La media nasconde uno squilibrio, verde +19% e rosso −14%, che Colore non corregge. **L'autore lascia Colore 50** e tutti gli altri valori di partenza.
*   `inclinata` rifatta come `inclinata-2`: la prima è risultata dritta. La seconda è inclinata lungo il lato corto, non quello lungo.

**L'app, dopo stasera e prima della release, con un ADR a parte (autore):**

*   il limite dello sfarfallio resta **3%**;
*   se la scala 8,33/33,3/133 lo supera, l'app usa 10/40/120. Claude propone se sceglierla con una prova breve all'inizio o facendo ripetere la misura;
*   la scala usata si scrive nel CSV e nel risultato, e il prima / dopo si fa solo con la stessa scala;
*   T4 dice "resta la scala di oggi" perché confronta solo i numeri della gamma: **l'app su questa TV la rifiuta comunque**, per lo sfarfallio. La regola di T4 non lo vede;
*   la prova con l'app vera sulla LG si fa un'altra sera. Fino ad allora il prima / dopo dell'app su una TV vera resta NON VERIFICATO.

## Colore (B7): regole scritte prima delle catture

**Domanda:** sulla LG, con quale valore di Colore il rosso, il verde e il blu pieni sommati fanno la luce del bianco? **Solo INFO:** decide l'autore, nessun valore cambia da solo.

**Video:** `0-saturazione-sdr-h264.mp4`, H.264 High 4.0, 1920×1080, 8 bit, ID 0 **versione 8**, creato dal consigliere dell'autore con il nostro `gen.py`. Manifest: `tools/v0/saturazione-h264.json`. sha256 `80bc836dcabe4893fb0f78fc8fff51810f39b7146773d5942697910565a8b8a2`.

*   **Controllato (2026-12-29):** il manifest rifatto da `saturazione.json` è identico, il video rifatto con `gen.py` ha lo stesso sha256, `verify.py` è OK, la copia sulla chiavetta è uguale. Ordine e durate delle patch sono quelli della versione 1. Nessun altro video di laboratorio usa la versione 8.
*   **Arrotondamento a 8 bit (CALCOLATO):** su una TV perfetta la somma dell'H.264 fa 1,001 di media, ma 1,004 / 0,993 / 1,005 in R, G e B. L'HEVC fa 1,000 di media, da 0,998 a 1,001. Una differenza sotto lo 0,7% in un canale può quindi venire dal video.
*   **HEVC e H.264 restano distinti:** gli script leggono la versione nel preambolo e scrivono il nome del video. `m5b_saturazione.py` rifiuta una cartella con tutti e due, `somma_sdr.py` rifiuta catture della LG fatte con video diversi. Gli altri script SDR accettano ancora solo la versione 1. Le soglie non cambiano.

**Base, QN90A in Film SDR** (45 / 25, Colore 25; `out/calibrazione-sdr/colore`, 2026-12-23, MISURATO):

| Cattura | R | G | B | Somma media |
|---|---|---|---|---|
| `film-1` | 0,988 | 0,985 | 1,064 | **1,012** |
| `film-2` | 0,989 | 0,987 | 1,065 | **1,014** |

È fatta con il video **HEVC**: il confronto HEVC / H.264 sul colore è **NON VERIFICATO**. Resta la base anche se dal 2026-12-29 Film SDR è a **40 / 30** (ADR 0056): a 40 / 30 la somma è **NON VERIFICATA** e non si rifà, perché il confronto è solo indicativo (autore). In più i due pannelli hanno spettri diversi: il confronto tra le due TV è **indicativo** e da lì non si regola la tinta.

**Catture,** dopo la gamma, con Gamma rimesso com'era, e prima di `inclinata` e `storta`; il telefono non si tocca:

1.  `colore-a`: Colore com'è nelle foto del passo 3b;
2.  `colore-b`: Colore spostato di 5, se la scala è 0–100. **Giù** se la somma media di `colore-a` è sopra 1, **su** se è sotto;
3.  `colore-c`, solo se serve: il valore stimato da `crossing()`, cioè dove la retta tra i due punti fa 1, arrotondato all'intero;
4.  `colore-a2`: ritorno al valore iniziale.

**Regole (autore):**

*   **Ritorno valido** se la somma media di `colore-a2` è entro **0,010** da quella di `colore-a`. Se no, **nessun verdetto**.
*   **Candidato:** il valore di Colore misurato con la somma media più vicina a 1. Si riportano anche R, G e B separati.
*   Le patch al 50% dipendono anche dalla gamma: si riportano, **non decidono**.
*   Le regole non cambiano dopo aver visto i dati.

**Precisazioni di Claude, scritte prima delle catture e approvate dall'autore (2026-12-29):**

*   `colore-c` si fa se il valore stimato non è già stato misurato e sta tra 0 e 100. Se tra `colore-a` e `colore-b` la somma cambia di 0,010 o meno la stima non dice niente: si passa al ritorno.
*   Il valore iniziale si giudica con `colore-a`; `colore-a2` serve solo al ritorno.
*   Se la scala di Colore non è 0–100, di quanto spostarlo lo decide l'autore, prima di `colore-b`.
*   I tempi di posa sono quelli di `oggi-1`: lo script legge i canali deboli solo a 133 ms. Se T4 esce "SCALA 100 HZ" o "NON DECISO" ci si ferma prima di `colore-a` e decide l'autore.

## Conseguenze

*   La prova dice che la gamma si legge su una seconda TV **dalla USB e con l'H.264**. Non dice niente sulla LG con l'HEVC o con una console via HDMI: NON VERIFICATO.
*   Sul QN90A l'H.264 è fuori limite al 90% rispetto all'HEVC (A4 FAIL, ADR 0042). Sulla LG non si saprà se succede lo stesso. Non tocca T0–T6, che confrontano solo catture fatte con lo stesso video.
*   Un candidato di Colore vale solo per la LG, in quella modalità e dalla USB.
*   Le impostazioni dell'immagine possono essere diverse tra USB e HDMI: i menu si fotografano e si cambiano con il video USB aperto.

## Controllato prima di andare alla LG

*   **`seconda_tv.py`, T2:** prendeva i codici dei grigi dalla versione 1 (HEVC), quindi con l'H.264 avrebbe dato un FAIL falso. Ora usa quelli della versione letta nel preambolo, con un test per tutte e due. Le soglie non cambiano. Su `out/h264/h264` e `out/h264-ripetizione/h264`: 20 patch, 8 grigi, T2 PASS.
*   **App:** il suo codice (`core`) legge la versione 2 dal preambolo e dà gli stessi numeri dello script: 49 catture vere, 4999 numeri, 0 diversi, comprese le due H.264 (`gradlew :core:realCaptures`; tolleranze in `docs/validation/m5b.md`). L'app intera sul telefono con l'H.264 non ha ancora fatto una misura: si vede sulla LG.

## Serata con l'app vera sulla LG: regole (autore, 2026-12-30), scritte prima della serata

Video `12-gamma-sdr-h264.mp4` dalla chiavetta. I passi citati per numero sono quelli della scaletta di quella sera, non pubblicata.

**PASS se tutte e cinque:**

1.  **Tempi:** l'app arriva a 10/40/120, con la prova breve oppure con la regola 9 dopo un rifiuto. Se serve la regola 9, si scrive.
2.  **Letture:** le misure "prima" e "dopo" sono accettate, con almeno 7 grigi su 8.
3.  **Numeri:** app e script danno gli stessi, con la tolleranza già usata (ADR 0036: rapporti entro lo 0,01%, gamme entro 0,001).
4.  **Prima / dopo:** il confronto compare, e la gamma media, passando il menu da 2.4 a 2.2, **scende di 0,15, entro 0,05** (cioè tra 0,10 e 0,20).
5.  **Telefono sul bordo:** l'app dice "zona non riempita".

**Solo previsioni, non PASS / FAIL:** medie 2,42 con Gamma 2.4 e 2,27 con 2.2, entro 0,05.

**Se manca solo il grigio al 20% non è un fallimento:** il 29 dicembre era poco sopra il minimo di luce che l'app accetta.

**Condizioni:** Retroilluminazione 80 e Contrasto 80 come il 29 dicembre, TV accesa da almeno 30 minuti.

**Precisazioni di Claude, scritte prima anche queste:**

*   La regola 10 (lettura parziale, ADR 0058) porta a 10/40/120 come la 9: vale lo stesso per il punto 1, e si scrive. La misura parziale fatta con i tempi vecchi non conta come "prima".
*   Al punto 4 si usano le due medie che mostra il confronto, fatte sugli stessi grigi.
*   Se la prova sceglie 8,33/33,3/133 e la misura passa intera, il punto 1 è **FAIL**: non si ripete la prova per cercare un PASS.
*   Una cattura riuscita male per un gesto (Play in ritardo, telefono urtato, app chiusa) si rifà **una volta** e si scrive. Alla seconda ci si ferma.
*   Nessuna soglia cambia dopo aver visto i dati. Se un punto fallisce, ci si ferma e decide l'autore.

### Aggiunte dopo la revisione del metodo (autore, 2026-12-30), sempre prima della serata

*   **Nero / bianco oltre 0,20%** nella misura "prima" o "dopo": si controllano mira e buio prima di continuare. Il 29 dicembre era tra 0,143% e 0,148%, a telefono dritto.
*   **Grigio al 90%:** una differenza sotto 0,05 rispetto al 29 dicembre **non dice niente** (`docs/validation/limiti-del-metodo.md`). App e script devono comunque coincidere anche lì.

**Prova 2, telefono poco fuori posto. È un'informazione e NON fa parte del PASS che sblocca la release.** Dopo aver rimesso Gamma a 2.4 e prima della prova grossa sul bordo.

*   **Come:** il telefono si sposta di lato finché, nell'anteprima, il bordo del rettangolo bianco tocca appena la zona gialla. Due misure con l'app: **`fuori`**, il bordo è appena fuori dalla zona; **`dentro`**, il bordo è appena dentro. Stessi tempi 10/40/120. Si salva una foto dell'anteprima prima di ognuna.
*   **Confronto** con la misura "prima" (Gamma 2.4), media sugli stessi grigi.
*   **PASS**, per ogni misura: è rifiutata, **oppure** la media resta entro 0,03 da "prima".
*   **FAIL:** l'app l'accetta e la media si sposta di più. Si annota nero / bianco, lo si scrive nel README, e un eventuale limite si decide **dopo**, con un ADR.
*   **Previsione:** FAIL possibile per `dentro`, con nero / bianco sopra lo 0,25%.
*   Qui nero / bianco oltre 0,20% **non** ferma la prova: è quello che si vuole vedere.
*   Se una misura viene male per un gesto si rifà una volta. Se manca il tempo, la prova 2 si salta e si scrive "non fatta": la prova sul bordo viene prima.

### Ordine della serata (autore, 2026-12-30, scritto prima di iniziare)

Tutto in una serata sola. LG accesa da oltre 2 ore, Retroilluminazione 80 e Contrasto 80 (dichiarato da lui): il riscaldamento è fatto. **Le regole qui sopra non cambiano,** cambia solo l'ordine.

*   **A. Release:** passi 1–9 della scaletta, poi il **12** (telefono sul bordo). I file si copiano sul PC e si controllano prima di andare avanti.
*   **B. Prova 2:** passi 10 e 11, con il telefono rimesso prima al centro.
*   **C. Extra, solo INFO, fuori dal PASS:**
    *   telefono rimesso al centro, Gamma 2.4, tempi 10/40/120: una terza misura intera con l'app, `centro-2`;
    *   video in pausa sul primo rettangolo bianco, solo "Prova i tempi" con Retroilluminazione **100, poi 60, poi 80**, 2 minuti di attesa dopo ogni cambio. Se a 100 l'app sceglie 8,33/33,3/133, anche una misura intera, `retro-100`.
*   **D. Chiusura:** Retroilluminazione 80, Contrasto 80, Gamma 2.4, Colore 50, riletti con l'autore. La LG si spegne solo quando i file sono sul PC, completi e leggibili.

**Se in A l'app rifiuta, si blocca o dà un numero diverso dallo script:** si salvano CSV, foto dello schermo e log. Poi, **prima di smontare**, due catture intere del video 12 H.264 con `cattura.py` a 10/40/120, una con Gamma 2.4 e una con 2.2 (`out/app-lg-diagnosi`). **Non trasformano un FAIL in PASS:** servono a cercare la causa dopo. In quel caso gli extra si saltano. Nessun codice nuovo dell'app senza l'ok dell'autore.

Precisazioni di Claude, scritte prima:

*   "L'app rifiuta" non comprende i rifiuti previsti: quello per lo sfarfallio che porta a 10/40/120 (regole 9 e 10 dell'ADR 0058) e "zona non riempita" al passo 12.
*   **Limite dell'ordine nuovo:** il passo 12 ora viene prima della prova 2, quindi `fuori` e `dentro` si confrontano con una "prima" fatta con il telefono in un altro montaggio. `centro-2` dice quanto pesa rimetterlo al centro.

### Esito della serata (2026-12-30)

**PASS, cinque punti su cinque.** Numeri e limiti in `docs/validation/m5b.md`, "App vera sul telefono".

*   **A:** tempi 10/40/120 scelti dalla prova breve, senza rifiuti; 8 grigi su 8; app e script uguali; la media scende di 0,154; telefono sul bordo rifiutato.
*   **B, prova 2:** PASS. `fuori` accettata a +0,005, `dentro` rifiutata. Nessuna misura tra l'1% e il 3% di riempimento: lì l'errore previsto dalla simulazione resta NON VERIFICATO.
*   **C, INFO:** `centro-2` +0,017. Sfarfallio 1,5% a Retroilluminazione 100, 4,2% e 4,0% a 80, 6,0% a 60. A 100 l'app ha scelto 8,33/33,3/133: misura intera `retro-100`, +0,007 da `centro-2`.
*   **D:** menu riletti dall'autore, file copiati e riaperti. Nessuna cattura rifatta, nessun codice cambiato, diagnosi non servita.
*   **Ricontrollo:** il consigliere dell'autore ha rifatto il controllo dai CSV: PASS confermato, cinque punti su cinque (riferito dall'autore, 2026-12-31).
