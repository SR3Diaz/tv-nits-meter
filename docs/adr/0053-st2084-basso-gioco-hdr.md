# ADR 0053 — Gioco HDR in local dimming Basso: ST.2084 a 0 o a −1?

*   **Stato:** accettato (regole dell'autore, 2026-12-27), scritto prima delle catture. Limite dell'inclinazione portato a 0,08 e poi rimesso a 0,04 la sera stessa; fascia "al limite" aggiunta prima delle catture HDR (sezione 3d). **Esito (2026-12-28): il verdetto delle regole è ST.2084 −1** (sezione 6). **L'autore usa −2, scostamento deciso dopo aver visto i dati, definitivo solo dopo la prova a occhio** (sezione 7)
*   **Data:** 2026-12-27
*   **Fonte:** ADR 0050 (serie con Basso, calcolo dell'errore, inclinazione), ADR 0052 (ST.2084 in Alto; in Basso non era stato provato)
*   **Priorità:** l'autore riapre il QN90A solo per questa domanda. Non blocca la release

**Scopo:** scegliere ST.2084 tra **0 e −1** (e −2, solo se serve: sezione 3c) in Gioco HDR con local dimming **Basso** e picco 1000. Finora con −1 c'è solo il punto a 203 nits, non la curva (autore). Il valore di riferimento è 0 e resta 0 se le regole non dicono altro.

## 1. I video

Solo laboratorio, solo da Kodi. Finestra al 10%, picco 1000 con la scala per Kodi, MaxCLL 402, MaxFALL 41, gli stessi gradini da 10 a 2000 nits.

| Sfondo | File | Preambolo |
|---|---|---|
| nero | `f2-nero-1000-nits.mp4` (ADR 0050) | ID 0, versione 4 |
| grigio, circa 40 nits | `f2-grigio-1000-nits.mp4` (ADR 0050) | ID 0, versione 5 |
| **5 nits** (4,991, codice 281) | **`f2-cinque-1000-nits.mp4`**, nuovo, `tools/v0/fase2-cinque.json` | ID 0, **versione 7** |

*   Il video nuovo è `f2-grigio-1000` con un altro sfondo: dentro la finestra è uguale, anche il ritorno a 203 nits tra un gradino e l'altro. La versione 7 non è usata da nessun altro video con ID 0, quindi lo script rifiuta gli scambi.
*   **Sincronia (Claude, verificato prima di generare il video).** Un cambio di luce si vede se vale almeno il 10% del preambolo: circa 430 DN/s nelle catture vere del 27 dicembre.
    *   I gradini a 10 e 20 nits si riconoscono: stanno tra due tratti a 203 nits, circa 11000 DN/s.
    *   **Il tratto iniziale di assestamento era a rischio.** In `f2-grigio` ha la luce dello sfondo. A 5 nits varrebbe circa 250 DN/s (STIMATO dal gradino a 10 su nero): il primo cambio non si vedrebbe e la cattura si perderebbe.
    *   Quindi in quel tratto, 8 secondi, **il rettangolo resta a 40 nits** come in `f2-grigio`; solo lo sfondo è a 5. Non è un gradino e non si misura.
    *   Provato su catture finte, anche con i toni scuri il 40% sotto la PQ. Su una cattura vera è NON VERIFICATO: se si perde, lo script lo dice e non dà numeri.

## 2. Impostazioni e ordine

**Fisse:** Gioco HDR, local dimming Basso, Game HDR acceso, Xbox 0 / 1000 / 1000, Contrasto 50, Luminosità 50, Colore 25, Dettaglio ombre 0, guadagno 0/0/0, Caldo2, Spazio colore Auto. **Cambia solo ST.2084** (e Dettaglio ombre solo nel passo della sezione 3e, Contrasto in quello della 3f, Contrasto e local dimming in quello della 3g).

| | Cartella in `out/st-basso` | ST.2084 | Sfondo |
|---|---|---|---|
| 0 | `inclinazione` (video 12, Gioco SDR a Luminosità 30) | — | — |
| 1 | `nero-1000` | 0 | nero |
| 2 | `grigio-1000` | 0 | grigio |
| 3 | `cinque-1000` | 0 | 5 nits |
| 4 | `cinque-1000-st-1` | −1 | 5 nits |
| 5 | `grigio-1000-st-1` | −1 | grigio |
| 6 | `nero-1000-st-1` | −1 | nero |
| — | `cinque-1000-st-2`, `grigio-1000-st-2`, `nero-1000-st-2`: **solo se servono** (sezione 3c) | −2 | 5 nits, grigio, nero |
| 7 | `cinque-1000-ritorno` | 0 | 5 nits |

**Controllo di Gioco SDR,** dopo il primo passaggio a −1 e prima della cattura 4: i valori non devono essere cambiati, soprattutto **BT.1886 a −1**. Se sono cambiati, ci si ferma.

## 3. Regole (autore)

1.  **Inclinazione:** quadranti del video 12 entro **0,04**, come nell'ADR 0050. Si controlla **durante i 30 minuti di riscaldamento** (sezione 3b). Poi il telefono non si tocca: se succede, il controllo si ripete. **Le sette catture HDR partono solo a TV accesa da 30 minuti.**
2.  **Ritorno:** la cattura 7 uguale alla 3 entro il **2%**. Se no la serata non vale e ST.2084 torna a 0.
3.  **Errore di forma** dalla PQ da 50 a 1000 nits, con la scala migliore per ogni cattura (ADR 0050, regola 4).
4.  **Ombre:** media degli scarti dalla PQ a 10, 20 e 50 nits, con la stessa scala.
5.  **Decide lo sfondo a 5 nits. Vince −1 solo se valgono tutte e due:**
    *   a) con ST 0 le ombre sono in media **oltre +15%**;
    *   b) con ST −1 l'errore è più basso di **almeno 2 punti**.

    In tutti gli altri casi **resta 0**.
6.  **Se vince −1** ma su nero il gradino a 10 o a 20 nits è **oltre il 20% sotto la PQ**, ci si ferma: decide l'autore.
7.  Si riportano sempre la luce assoluta a 203 nits e la luce massima rispetto a ST 0.
8.  Nero e grigio si riportano, ma non decidono (salvo la regola 6).
9.  Durante la serata non si cambiano soglie e non si cancella niente. Una cattura da rifare si sposta in `out/st-basso-scartate`.

Precisazioni di Claude, scritte prima delle catture:

*   **Il ritorno guarda tutti i gradini, anche 10 e 20 nits.** Negli ADR 0050 e 0052 partiva da 50, ma qui le ombre decidono. Il 27 dicembre, su nero, 10 e 20 nits tornavano entro lo 0,9%.
*   La media delle ombre ha il segno: uno scarto sopra e uno sotto si compensano. I singoli gradini si riportano.
*   "Luce assoluta" è in DN/s del telefono, MISURATA. Non è in nits.
*   Un gradino non leggibile in una delle sette catture: quella cattura è da rifare, nessun verdetto finché manca. Senza inclinazione PASS, nessun verdetto.
*   **Telefono toccato a serie HDR già iniziata:** dopo il nuovo PASS si rifanno anche le catture HDR già fatte (le vecchie tra le scartate). Con il telefono in due posizioni ST 0 e −1 non si confrontano.
*   Si giudica il verde.

Lo script è `tools/v0/st_basso.py`: usa le funzioni di `picco_fase2.py` e `picco_alto.py`. Passi: `tools/v0/README.md`, sezione 18.

## 3b. Inclinazione durante il riscaldamento, e controllo rapido della mira (autore, 2026-12-27, aggiunta prima delle catture)

**Perché:** perdere meno tempo a raddrizzare il telefono.

*   **Il video 12 intero decide sempre,** con il limite di 0,04 invariato. Si fa durante il riscaldamento.
*   **Il controllo rapido è solo un aiuto per la mira e non dà nessun PASS.** Circa 15 secondi su un bianco fermo in Gioco SDR, senza sincronia: `tools/v0/mira.py`, cartelle numerate in `out/st-basso-mira`. Stampa i quattro quadranti divisi per la loro media e lo scarto dalla forma buona.
*   **Forma buona,** ordine del sensore (alto sx, alto dx, basso sx, basso dx): **1,020 / 1,000 / 1,003 / 0,975**, scarto massimo **0,01** per quadrante. Vale solo per questo telefono e questo montaggio.
*   **Da che parte pende il telefono non lo dice.** In nessuna cattura storta il verso era stato scritto, quindi non si può collegare con certezza un quadrante a un lato. Dal secondo tentativo scrive "migliora" o "peggiora" rispetto a quello prima; "come prima" se lo scarto cambia meno di 0,002 (Claude: in una cattura ferma i bianchi variano fino a 0,0026).

**Numeri ricontrollati sui bianchi del video 12 (MISURATI):**

| Cattura | Quadranti / media | Scarto massimo | Controllo rapido | Video 12, differenza di gamma |
|---|---|---|---|---|
| `luminosita-30-scartate/l25-inclinato` | 1,072 / 1,000 / 1,012 / 0,916 | 0,059 | lontano | 0,100, fuori |
| `luminosita-30-scartate/l25-alto-basso` | 1,046 / 1,030 / 0,977 / 0,948 | 0,029 | lontano | 0,084, fuori |
| `luminosita-30/l25` | 1,022 / 0,995 / 1,011 / 0,972 | 0,009 | vicino | 0,035, dentro |
| `luminosita-30/l30` | 1,022 / 0,995 / 1,012 / 0,971 | 0,009 | vicino | 0,036, dentro |
| `hdr10plus-film-scartate/inclinazione-1` | 1,015 / 0,995 / 1,009 / 0,981 | 0,006 | vicino | **0,046, fuori** |
| `hdr10plus-film-scartate/inclinazione-2` | 1,026 / 1,000 / 1,006 / 0,968 | 0,007 | vicino | **0,055, fuori** |
| `hdr10plus-film/inclinazione` | 1,018 / 1,002 / 1,001 / 0,978 | 0,003 | vicino | 0,037, dentro |
| `picco-fase2/inclinazione` | 1,019 / 1,002 / 1,002 / 0,978 | 0,003 | vicino | 0,029, dentro |

**Limiti:**

*   **Trova solo un telefono molto storto.** Le due scartate di `hdr10plus-film-scartate` sembrano buone: "vicino" non vuol dire che il video 12 passerà.
*   **Può sbagliare anche al contrario.** Il 23 dicembre, con un altro montaggio, lo scarto era 0,014–0,021 e il video 12 era dentro (0,024–0,036). "Lontano" non vuol dire che non passerà.
*   La forma buona viene dalle catture qui sopra: il ricontrollo non è una prova indipendente.
*   Il limite di 0,04 viene da catture fatte quasi tutte a TV calda. Che il PASS preso durante il riscaldamento valga anche dopo è NON VERIFICATO; il telefono però resta fermo.

## 3c. Passo facoltativo: ST.2084 a −2 (autore, 2026-12-27, aggiunta prima delle catture)

*   **Quando si fa:** solo se −1 vince con le regole della sezione 3 e, sullo sfondo a 5 nits, le ombre a −1 (media a 10, 20 e 50 nits) sono ancora **oltre +5%**.
*   **Catture,** dopo le sei della sezione 2 e **prima del ritorno** a ST 0, che resta l'ultima: `cinque-1000-st-2`, `grigio-1000-st-2`, `nero-1000-st-2`.
*   **−2 batte −1** solo se sullo sfondo a 5 nits l'errore è più basso di **almeno 2 punti**. Altrimenti resta −1.
*   **Se con −2 su nero** il gradino a 10 o a 20 nits è **oltre il 20% sotto la PQ**, ci si ferma: decide l'autore.

Precisazioni di Claude, scritte prima delle catture:

*   Prima del ritorno la vittoria di −1 è **provvisoria**: serve solo a decidere se fare il passo. Se poi il ritorno non passa, non vale né −1 né −2.
*   Se con −1 su nero ci si deve già fermare (regola 6), −1 non ha vinto e il passo non si fa.
*   Il limite del 20% su nero a −2 conta se −2 batte −1, come nella regola 6. Se non lo batte resta −1 e lo scarto su nero si riporta soltanto.
*   Se il passo serviva ma manca una delle tre catture, resta −1 e si scrive che −2 non è misurato.
*   Per −2 in Basso il consigliere non ha dato previsioni.

## 3d. Limite dell'inclinazione: 0,08 proposto e ritirato, e fascia "al limite" (autore, 2026-12-28)

**Aggiornamento: il limite resta 0,04 (autore).** Il quarto tentativo ha dato **0,019** (quadranti 2,153 / 2,172 / 2,154 / 2,171, MISURATO), dentro il limite di sempre: lo 0,08 non è servito a nessun risultato. L'autore l'ha ritirato dopo aver visto quel numero, con la prima cattura HDR in corso e non ancora letta. La fascia "al limite" sulle ombre resta. Sotto c'è il testo com'era stato scritto.

### Testo di prima, superato per il limite

**Cambiato dopo i tentativi di inclinazione e prima delle catture HDR.** Tre tentativi erano già falliti; il quarto era in corso o appena finito e il suo esito non era stato letto. Nessuna cattura HDR esisteva.

*   **Il limite passa da 0,04 a 0,08, solo per questa serata.** Per gli altri ADR resta 0,04.
*   Se il quarto tentativo è entro 0,08 vale e non si rifà. Il valore misurato si scrive nei risultati.
*   **"Al limite":** se le ombre a ST 0 su 5 nits (regola 5a) cadono entro **3 punti dal +15%**, cioè tra +12% e +18%, si scrive "al limite" e decide l'autore.
*   Il ritorno entro il 2% non cambia: serve a scoprire se il telefono si è mosso.

**Motivo dell'autore:** ST 0 e −1 si confrontano con il telefono fermo, quindi l'inclinazione è uguale in tutte le catture e in gran parte si annulla. Il 26 dicembre una differenza di 0,084 spostava la gamma di 0,022 (ADR 0049), circa il 3% nelle ombre (STIMATO), contro differenze attese del 10–15%.

**Tentativi scartati (MISURATI, `out/st-basso-scartate`):**

| Tentativo | Differenza di gamma | Bordi lunghi, differenza di luce sul bianco | Grigio più scuro / bianco |
|---|---|---|---|
| `inclinazione-1` | 0,050 | +2,9% | 0,03145 |
| `inclinazione-2` (finale del video tagliato, gli 8 grigi ci sono) | 0,070 | +5,6% | 0,03206 |
| `inclinazione-3` | 0,087 | +8,8% | 0,03281 |

Precisazioni di Claude, scritte prima di leggere il quarto esito:

*   **Si annulla nel confronto tra 0 e −1, non nelle regole con un limite assoluto** rispetto alla PQ: +15% (5a), +5% (3c) e 20% su nero (6). Per la 5a c'è la fascia "al limite"; per le altre due no.
*   Tra il primo e il terzo tentativo il grigio più scuro in SDR è salito del 4,3% rispetto al bianco (MISURATO): lo stesso ordine del 3% stimato. In HDR è NON VERIFICATO.
*   "Al limite" vale anche se la condizione b non è soddisfatta. Se capita, l'autore decide **prima del ritorno**, perché scegliendo −1 può servire il passo a −2.

## 3e. Passo facoltativo: ST.2084 −2 con Dettaglio ombre +1 (autore, 2026-12-28)

**Quando è arrivata la regola:** durante la cattura a −2 su 5 nits, ancora in corso o appena finita, con il risultato non ancora letto; prima di quella su nero a −2. I risultati a 0 e a −1 erano già noti, compreso il −18,1% a 10 nits su nero a −1.

*   **Quando si fa:** solo se −2 batte −1 sullo sfondo a 5 nits, ma su nero il gradino a 10 o a 20 nits è **oltre il 20% sotto la PQ**.
*   **Due catture,** prima del ritorno a ST 0: `nero-1000-st-2-ombre-1`, poi `cinque-1000-st-2-ombre-1`.
*   **È un candidato solo se valgono tutte e due:**
    *   a) su nero 10 e 20 nits tornano entro il **−20%**;
    *   b) su 5 nits l'errore resta almeno **2 punti** sotto quello di −1.

    Altrimenti si scarta e **resta −1**.
*   **Se passa è comunque INFO:** decide l'autore dopo la prova a occhio.
*   Prima del ritorno Dettaglio ombre torna a **0**, confermato dall'autore.

Precisazioni di Claude, scritte nello stesso momento:

*   Questo passo prende il posto del "ci si ferma" della sezione 3c per il nero a −2. Se serviva ma manca una delle due catture, vale ancora la 3c: decide l'autore.
*   Finché l'autore non ha fatto la prova a occhio, il valore da lasciare sulla TV è −1 con ombre 0.
*   Il ritorno a ST 0 si fa con ombre 0: non dice niente su quanto si ripetono le catture con ombre +1.

### Come è andato il passo 3e (scritto prima del ritorno a ST 0)

A ST −2 su nero 10 e 20 nits erano a −28,7% e −26,6%; con ombre +1 a **−20,0% e −21,3%** (MISURATO). La condizione a) non è soddisfatta: **il candidato è scartato, resta −1**. La cattura a 5 nits con ombre +1 non si fa (autore): servivano tutte e due le condizioni, quindi non poteva cambiare l'esito.

## 3f. ST.2084 −2 a Contrasto 43 su nero, solo INFO (autore, 2026-12-28, scritto prima della cattura)

*   **Una sola cattura,** prima del ritorno: `nero-1000-st-2-contrasto-43`. Gioco HDR, Basso, ST.2084 −2, **Contrasto 43**, Dettaglio ombre 0, sfondo nero.
*   **Previsione del consigliere (STIMATA dai dati in Alto):** stessa forma di ST −1 a Contrasto 50, con 10 nits circa a **−18%**; luce a 203 nits circa **25% più bassa** rispetto a ST −2 a Contrasto 50.
*   **Si riporta:** tutti i gradini contro ST −1 e ST −2 a Contrasto 50, luce a 203 nits e massima, quanti gradini si distinguono sopra i 1000 nits (ognuno oltre il 2% sopra il precedente, come nell'ADR 0052).
*   **Non cambia il verdetto: resta −1.** Se la forma è diversa dalla previsione di oltre **5 punti** a 10 o a 20 nits, decide l'autore se misurare anche i 5 nits.
*   Poi Contrasto 50, ombre 0, ST.2084 0, confermati dall'autore, e il ritorno.

Precisazione di Claude: per la forma prevista si usa lo scarto dalla PQ misurato stasera a ST −1 su nero, −18,1% a 10 nits e −16,6% a 20.

## 3g. ST.2084 −2 a Contrasto 43 in Alto su nero, solo INFO (autore, 2026-12-28, scritto prima della cattura)

**Quando:** scritta mentre era in corso la cattura della sezione 3f, con il risultato non ancora letto.

*   **Domanda:** a Contrasto 43 i gradini sopra i 1000 nits restano distinti **anche su nero**?
*   **Una sola cattura,** prima del ritorno, telefono fermo: `nero-1000-st-2-contrasto-43-alto`. Gioco HDR, local dimming **Alto**, ST.2084 −2, Contrasto 43, Dettaglio ombre 0, il resto come stasera, `f2-nero-1000-nits.mp4`.
*   **Confronto:** Alto, ST −2, Contrasto 50, su nero, del 27 dicembre (`out/picco-fase2-alto/nero-1000-st-2`): errore 3,22%, si ferma a 1103 nits, 1 gradino distinto su 5 (MISURATI, riletti stasera). È un'altra serata: si confrontano la forma e i gradini distinti; la luce assoluta è solo un'indicazione.
*   **Previsione del consigliere (STIMATA dal grigio in Alto):** errore circa 6%, 10 nits circa +6%, 20 nits circa 0%, luce a 203 nits circa 25% più bassa.
*   **Si riporta:** scarto dalla PQ di tutti i gradini, luce a 203 nits e massima, dove si ferma, gradini distinti sopra i 1000 nits e se qualcuno è saturo.
*   **È INFO: non cambia il verdetto su Basso.** Nessun'altra cattura in Alto stasera.
*   Poi **Basso, ST.2084 0, Contrasto 50, ombre 0**, confermati uno per uno dall'autore, e il ritorno su 5 nits.

Precisazione di Claude: dopo ogni cambio di local dimming si aspettano **2 minuti**, come nell'ADR 0052. Vale anche prima del ritorno.

## 4. Previsioni del consigliere dell'autore, STIMATE, scritte prima

*   **ST −1:** errore circa 6% su nero e 8,5% su grigio; a 10 nits circa −17% su nero e +40% su grigio; luce a 203 nits circa −6%; massimo uguale.
*   **ST 0 su 5 nits:** errore tra 5 e 8%, 10 nits tra 0 e +20%. **Fiducia bassa.**

Per confronto, MISURATI il 27 dicembre a ST 0: errore 4,1% su nero e 12,4% su grigio; a 10 nits circa −4% e +60% (`docs/validation/m5b.md`).

## 5. Limiti

*   **Una cattura per caso.** Il ritorno controlla solo lo sfondo a 5 nits a ST 0.
*   **5 nits è uno sfondo scelto da noi,** non la media di un gioco. Un altro sfondo può dare un'altra risposta.
*   Il telefono vede solo la finestra: aloni e dettagli piccoli nelle ombre non si misurano.
*   MaxCLL e MaxFALL non sono veri per queste immagini; contano perché sono uguali nei tre video.
*   Picco 1000, local dimming Basso, Kodi, questa TV. Kodi non è un gioco (ADR 0050, sezione 4).
*   I rapporti sono MISURATI, i nits sono nominali.

## 6. Esito (2026-12-28)

**In Gioco HDR con local dimming Basso il valore di riferimento di ST.2084 passa da 0 a −1.** Numeri in `docs/validation/m5b.md`.

*   Ritorno PASS (0,5%). Su 5 nits: ombre a ST 0 +32,9%, errore da 10,51% a 6,05%. Su nero a −1: −18,1% a 10 nits, dentro il limite per 1,9 punti.
*   −2 è più vicino alla PQ su 5 nits (2,03%) ma su nero è troppo scuro (−28,7%); con ombre +1 resta fuori a 20 nits (−21,3%): scartato.
*   Contrasto resta 50 e Dettaglio ombre 0. Contrasto 43 è solo INFO: in Basso e in Alto distingue i 5 gradini sopra i 1000 nits, ma a 203 nits la luce scende di circa il 30%.
*   Film HDR non cambia: ST 0.

## 7. Scostamento: l'autore usa ST.2084 −2 (2026-12-28)

**Decisione dell'autore, presa dopo aver visto i dati. Non è il verdetto delle regole, che resta −1: −1 è il suo piano B.**

*   **Valore da usare in Gioco HDR:** ST.2084 **−2**. Il resto non cambia: Basso, Contrasto 50, Dettaglio ombre 0, Colore 25, Xbox 0 / 1000 / 1000.
*   **Motivo dell'autore:** nelle scene di gioco reali il nero assoluto è raro, e su sfondo a 5 e a 40 nits l'errore a −2 è 2,0% e 2,1%, contro 6,1% a −1 (MISURATO).
*   **Che cosa accetta:** su nero puro 10 e 20 nits sono a −28,7% e −26,6%, oltre il limite del −20%; l'errore su nero è 10,96%. La luce a 203 nits è più bassa di ST 0 del 13–15%, la massima è uguale (MISURATO).
*   **Sulla TV è a −2,** riletto nel menu dall'autore a fine serata (2026-12-28).
*   **Definitivo solo dopo la prova a occhio.** Se non convince si torna a −1.
*   Che il nero assoluto sia raro nei giochi è un giudizio dell'autore, non misurato.

## Alternative

*   **Assestamento con il rettangolo a 5 nits,** copia letterale di `f2-grigio`: respinta, perde la sincronia (sezione 1).
*   **Abbassare la soglia dei cambi di luce:** respinta, varrebbe anche per le catture già fatte.
