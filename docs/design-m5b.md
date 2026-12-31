# M5b — gamma SDR, curva PQ a gradini e prove sui metadati HDR

*   **Autore:** SR3Diaz (scritto da Claude)
*   **Stato:** approvato dall'autore il 2026-12-17 (ADR 0020, punto 3), con le risposte a QB1–QB5 qui sotto. Decisioni negli ADR 0024 e 0025. **Revisione della gamma dopo il passo 2** approvata dall'autore il 2026-12-18 (sezione 7, ADR 0026). **Prima della release restano solo B1, B2 e la parte di B5 sul video 12:** B3, B4, i video 5–11 (Curva PQ, QB3) e le prove R1–R8 passano a dopo, e la gamma si misura senza calibrazione (autore, 2026-12-20, ADR 0032). Dove questo documento dice altro vale l'ADR
*   **Data:** 2026-12-17
*   **Dal 2026-12-22 la gamma non chiede più la calibrazione** (ADR 0032, 0034 e 0036): dove questo documento dice "con la calibrazione della sessione" o parla dei nits del bianco, per la prima release valgono quegli ADR
*   **Fonti:** ADR 0020, 0022, 0023; `docs/design.md` (sezioni 2, 4, 5, 7); `docs/validation/m5.md`; una ricerca sui metadati HDR, non pubblicata, qui citata come **la ricerca**
*   **Modalità di riferimento:** Film (Movie), ADR 0022 e 0023. La calibrazione si fa sempre in Film, dalla chiavetta USB.

Questo documento è il progetto: niente codice e niente video. Le decisioni sono negli ADR 0024 (scala lenta, gradino singolo, soglia di acceso della gamma) e 0025 (video 4–11, metadati di prova, formato del CSV); la riga M5b del design punta qui.

--------------------------------------------------------------------------------

## In breve

La M5b aggiunge all'app due misure nuove e produce i dati per le domande aperte della ricerca:

1.  **Gamma SDR.** Un video SDR con grigi dal 90% al 20%, ognuno tra due bianchi. L'app mostra per ogni grigio il rapporto col bianco (MISURATO), la gamma punto per punto e lo scarto da una gamma obiettivo (2,2 o 2,4). Mostra anche i nits del bianco (STIMATI) rispetto a un bianco obiettivo. Serve a regolare il Game mode: si cambia un'impostazione della TV, si rimisura, si confronta.
2.  **Curva PQ a gradini.** Un video HDR10 con 12 patch al 10%, da 100 a 10000 nits. L'app mostra dove la TV smette di salire: è il valore da cercare nella calibrazione HDR dell'Xbox.
3.  **Varianti dei metadati.** La stessa curva PQ in 7 video che cambiano solo i metadati (mastering 700, 1000, 4000, 10000; MaxCLL 402 o 10000; metadati assenti). Rispondono alle prove 1, 2, 4, 5 e 7 della ricerca.

Per la gamma serve una scala di esposizioni nuova, più lenta: tre tempi multipli di 1/120 s (8,33, 33,3 e 133 ms). È la parte con il rischio più alto e si prova per prima, con l'app di cattura della v0, prima di scrivere il codice dell'app.

## Obiettivi

*   **B-G1 — Gamma SDR misurata.** Con la calibrazione della sessione (Film, HDR10, USB) e il telefono fermo, l'app misura il video della gamma in qualunque modalità SDR, Game mode via Xbox compreso. Per ogni grigio dà il rapporto col bianco e la gamma punto per punto (MISURATI). Dà anche la gamma media, lo scarto da una gamma obiettivo e i nits del bianco (STIMATI).
*   **B-G2 — Regolazione a giri.** Dopo i risultati, "Rimisura" riparte con gli stessi obiettivi e la stessa calibrazione. Ogni giro dura circa 4 minuti. L'app non dice quale manopola girare, perché l'effetto di Luminosità e Contrasto sul QN90A in Gioco non è verificato. Mostra in che verso sono il bianco e i mezzitoni rispetto all'obiettivo.
*   **B-G3 — Curva PQ a gradini.** Per ogni patch dà il rapporto con la patch a 203 della calibrazione (MISURATO), i nits (STIMATI) e il massimo della scala.
*   **B-G4 — Dati per la ricerca.** Le prove 1–8 della ricerca hanno un esito INFO in `docs/validation/m5b.md`, oppure "non fatta" con il motivo. Le regole di lettura sono scritte qui, prima delle misure.

## Non obiettivi

*   **Saturazione dei colori nell'app:** dopo la release (ADR 0020). Prima si prova fuori dall'app, sezione 8.
*   **Nero, contrasto e grigi sotto il 20%.** Il grigio al 10% vale circa lo 0,3–0,6% del bianco, sotto la copertura della scala e vicino alla soglia di acceso (sezione 4). Fuori dalla M5b.
*   **Gamma con il termine del nero (BT.1886 completa).** Il nero non si misura (design, Non-Goals): l'obiettivo è una legge di potenza pura.
*   **Bilanciamento del bianco.** Solo luminanza, solo verde, come nel resto dell'app.
*   **Consigli automatici su quale impostazione cambiare**, e un giudizio "gamma OK" con una tolleranza. Non c'è una tolleranza validata: l'app mostra numeri e verso.
*   **Supporto di Filmmaker nell'app.** Resta il punto 4 dell'ADR 0023, prima della release. La M5b raccoglie solo dati INFO con l'app della v0 (prova R3).
*   **Leggere i metadati mandati dall'Xbox** (prova 6 della ricerca): senza un HDFury non si può. Resta NON VERIFICATO, salvo un menu della TV che li mostri (domanda QB4).
*   **Un vero HGIG sul QN90A.** Il QN90A ha Game HDR, che non è HGIG (QB4): la M5b misura come cambia la TV con Game HDR, non il comportamento HGIG.
*   **Colorimetro** (prova 9): solo se l'autore ne trova uno in prestito, come nell'ADR 0020.

## Domande per l'autore (risposte del 2026-12-17)

*   **QB1 — Gamma obiettivo.** Due scelte, 2,2 e 2,4. *Risposta:* sì.
*   **QB2 — Bianco obiettivo.** *Risposta:* il valore iniziale dipende dalla gamma: **2,2 → 200 nits, 2,4 → 160 nits**. Poi l'app ricorda l'ultimo bianco usato per ciascuna gamma.
    *   200 è vicino al bianco SDR misurato in Gioco nella M5 (197–204 nits STIMATI).
    *   **160 non è il bianco di riferimento della stanza buia.** Per quella la raccomandazione ITU-R BT.2035 indica 100 nits (fonte non controllata in questa sessione: NON VERIFICATO). 160 è il bianco più basso che, con gamma 2,4, tiene il grigio al 20% dentro la copertura stimata della scala lenta: 160 × 0,1998^2,4 ≈ 3,4 nits, contro un limite di circa 2,8 (sezione 2).
    *   Con un bianco obiettivo più basso, l'avviso di copertura prima del Play dice quali grigi resterebbero senza numero se la TV seguisse l'obiettivo (CUJ 6, punto 3).
*   **QB3 — Varianti nella release.** *Risposta:* sì, tutti e 7. L'app li riconosce dal preambolo. Nel README i video 7–11 stanno in una sezione a parte, "prove sui metadati": chi vuole solo misurare usa il 5 ("come il video 1") e il 6 ("come il video 2").
*   **QB4 — Menu del QN90A.** *Risposta in parte* (dichiarazione dell'autore, vista sul menu della sua TV, 2026-12-17):
    *   il QN90A **non ha "HDR Tone Mapping"**: le scelte Statico e dinamico ci sono solo su modelli successivi;
    *   c'è **Game HDR**, che non è un vero HGIG: il tone mapping resta attivo, solo diverso. R7 lo prova come "Game HDR acceso e spento".

    Il resto lo porta l'autore con le foto prima del passo 6: nomi esatti in Gioco (Luminosità, Contrasto, Gamma, Dettaglio ombre, Livello del nero HDMI), Gioco sulla chiavetta USB, un menu che mostri i metadati HDR del segnale.
*   **QB5 — Tempo alla TV.** Due sere, circa 50 minuti in Film e circa 60 in Gioco, più una sera breve per la prova del rischio (passo 2). *Risposta:* sì.

## Percorsi dell'utente

### CUJ 6: regolare il Game mode SDR con la gamma

1.  Calibrazione in Film, HDR10, dalla chiavetta (CUJ 1). Il telefono non si muove più.
2.  La TV passa all'ingresso dell'Xbox, in Gioco, SDR. Nel campo della modalità l'utente scrive le impostazioni ("Gioco, Luminosità 45, Contrasto 50").
3.  Preme **Gamma SDR**. Sceglie la gamma (2,2 o 2,4) e il bianco obiettivo in nits. Il bianco obiettivo parte da 200 nits con gamma 2,2 e da 160 con 2,4, poi dall'ultimo usato per quella gamma (QB2). L'app mostra la copertura della scala lenta ("bianco fino a circa X nits, grigi da circa Y nits", STIMATI) e avvisa se il bianco obiettivo è fuori. Avvisa anche quando bianco e gamma obiettivo portano qualche grigio sotto la copertura: per esempio "con 120 nits e gamma 2,4 il grigio al 20% (circa 2,5 nits) resterebbe senza numero". Il conto è bianco × V^gamma con i valori obiettivo, quindi l'avviso è STIMATO.
4.  Play sul video `4-gamma-sdr.mp4`, zero tocchi, circa 4 minuti.
5.  Risultati, in una tabella:
    *   per ogni grigio: segnale (%), rapporto col bianco, gamma del punto, scarto dall'obiettivo (MISURATI);
    *   gamma media (MISURATA) contro l'obiettivo, con il verso: "mezzitoni più chiari" o "più scuri";
    *   bianco in nits (STIMATO) contro l'obiettivo, con lo scarto in %;
    *   variazione dei bianchi lungo il video (MISURATA), come controllo di stabilità.
6.  L'utente cambia un'impostazione, aggiorna il campo della modalità e preme **Rimisura**. Il giro ricomincia dal punto 4.

### CUJ 7: curva PQ e picco per l'Xbox

1.  Calibrazione in Film (CUJ 1).
2.  TV nella modalità da provare. Su Xbox: Gioco, impostazioni fissate prima, come dice la ricerca.
3.  Preme **Curva PQ**, poi Play su uno dei video 5–11. L'app riconosce quale dal preambolo.
4.  Risultati: tabella delle 12 patch con nits nominali, rapporto (MISURATO), nits (STIMATI), scarto dal PQ e metadati del video. Sotto, il massimo della scala con la patch a cui arriva. Il testo dice che è il valore vicino al quale cercare MaxTML nella calibrazione dell'Xbox. Che con HGIG questo valore non cambi il bianco è una deduzione NON VERIFICATA, scritta come tale.

## Piano tecnico

### 1. Video nuovi (`patterns/manifest.json`)

Formato e preambolo come nella sezione 7 del design: preambolo invariato, `gapS` 5 s, finestre al 10% su nero. I video 1–3 **non cambiano**. Cambiarli sposterebbe l'impronta del manifest e i confronti con i CSV della M4 e della M5 (alternativa H). Gli ID 4–11 stanno nei 4 bit del preambolo (massimo 15).

**`4-gamma-sdr.mp4`** (ID 4, `bt709`, senza metadati HDR, circa 3,7 minuti). Finestre al 10%. Codici a range limitato: codice = round(64 + 876 · V). Il calcolo usa la V esatta del codice, (codice − 64)/876, come per il PQ.

| Segmento | Codice | V esatta | Durata |
|---|---|---|---|
| Bianco | 940 | 1,0000 | 5 s |
| Grigio 90% | 852 | 0,8995 | 8 s |
| Bianco | 940 | 1,0000 | 5 s |
| Grigio 80% | 765 | 0,8002 | 8 s |
| … così via per 70% (677), 60% (590), 50% (502), 40% (414), 30% (327) | | | |
| Grigio 20% | 239 | 0,1998 | 8 s |
| Bianco | 940 | 1,0000 | 5 s |

*   **9 bianchi e 8 grigi alternati** (ADR 0020). Ogni grigio si confronta con la media dei due bianchi vicini, così il riscaldamento e la deriva della TV, che sono lenti, si annullano.
*   **Dal chiaro allo scuro.** Se il grigio al 20% cade sotto la soglia di acceso (sezione 4), si perde solo lui e il bianco finale. Tutti i grigi prima restano validi.
*   **5 s e 8 s:** due segmenti vicini differiscono sempre di oltre il 25% (A3). Un tratto perso fa uscire dalla tolleranza proprio il tratto dopo.
*   **Codici verificati** come oggi da `verify.py` sul video decodificato. `test_manifest.py` controlla in più che i grigi scendano, che siano alternati ai bianchi e che il primo e l'ultimo segmento siano bianchi.

**Curva PQ a gradini** (ID 5–11, `pq`, circa 3,3 minuti ciascuno). Tutti e 7 i video hanno **gli stessi segmenti**; cambiano solo i metadati. 12 patch al 10%, durate alternate di 8 s e 10,5 s:

| Nits | 100 | 203 | 300 | 400 | 500 | 600 | 700 | 800 | 1000 | 2000 | 4000 | 10000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Codice Y | 509 | 573 | 609 | 636 | 657 | 674 | 689 | 701 | 723 | 789 | 855 | 940 |
| Nits esatti | 99,9 | 203,7 | 300,8 | 401,5 | 501,7 | 600,3 | 703,0 | 797,4 | 1004,2 | 2003,7 | 4014,7 | 10000 |

Codici calcolati con la formula della sezione 2; `test_manifest.py` li confronta con colour-science come per gli altri.

| ID | File | Mastering (max) | MaxCLL | MaxFALL | A cosa serve |
|---|---|---|---|---|---|
| 5 | `5-scala-pq-m1000.mp4` | 1000 | 402 | 41 | Come il video 1. Controllo: la patch a 203 deve dare circa 1 (B4) |
| 6 | `6-scala-pq-m10000.mp4` | 10000 | 10000 | 10000 | Come il video 2. Controllo: deve rifare c ≈ 0,92 (B4) |
| 7 | `7-scala-pq-m700.mp4` | 700 | 402 | 41 | Serie del mastering; proposta dell'autore (todo) |
| 8 | `8-scala-pq-m4000.mp4` | 4000 | 402 | 41 | Serie del mastering (ricerca, prova 1) |
| 9 | `9-scala-pq-m10000-cll402.mp4` | 10000 | 402 | 41 | Solo il mastering cambia rispetto al 5 |
| 10 | `10-scala-pq-m1000-cll10000.mp4` | 1000 | 10000 | 10000 | Solo MaxCLL e MaxFALL cambiano rispetto al 5 |
| 11 | `11-scala-pq-sconosciuti.mp4` | assente | 0 | 0 | Metadati "sconosciuti" (ricerca, prova 1) |

*   **Un fattore alla volta.** I video 5, 7, 8 e 9 cambiano solo il mastering (700, 1000, 4000, 10000) con MaxCLL e MaxFALL fissi. 5 contro 10 cambia solo MaxCLL e MaxFALL. 6 contro 11 dice se 10000 è trattato come "sconosciuto".
*   **I metadati sono scelti per la prova, non ricavati dal contenuto**: in tutti e 7 le patch arrivano a 10000 nits. `test_metadati_coerenti_con_il_contenuto` resta com'è per i video 1–4. Per i video 5–11 il test controlla invece che i metadati siano esattamente quelli della tabella. Il controllo non si indebolisce: cambia il riferimento, e lo dice l'ADR 0025.
*   **Video 11 senza SEI del mastering e con MaxCLL e MaxFALL a 0.** Che x265 lo permetta, e che il QN90A entri comunque in HDR10, è NON VERIFICATO. Il primo punto si controlla sulla documentazione di x265 (Context7) al passo 1, il secondo con il badge alla TV. Se non si può, il video 11 esce con un ADR.
*   **Stessa durata per tutti e 7.** `test_manifest.py` lo controlla: così la cattura sa quando fermarsi prima di aver letto l'ID.

### 2. Scala lenta per la gamma

**Dal 2026-12-29 (ADR 0058)** c'è una seconda scala, 10/40/120 ms, scelta da una prova breve quando con questa lo sfarfallio supera il 3%.

**Il problema.** Il bianco SDR del QN90A è circa 200 nits, il grigio al 20% circa 4–6 nits (gamma 2,2–2,4). La scala di misura di oggi copre circa 36–3840 nits: i grigi sotto il 50% circa ne restano fuori. In più, i tempi brevi (0,1–2 ms) sono quelli che in Filmmaker hanno dato sfarfallio (CV 35% a 2,2 ms, `m5.md`). La frequenza PWM del Game mode non è nota.

**La scala.** Tre gradini ×4, **8,33, 33,3 e 133,3 ms** (1, 4 e 16 periodi di 1/120 s), ISO minimo, fissi e non centrati su k.
*   Multipli di 1/120 s: ogni gradino copre un numero intero di periodi di un PWM a 120, 240, 480 o 960 Hz, quindi lo sfarfallio si annulla dentro il frame. Che il Game mode del QN90A usi una di queste frequenze è NON VERIFICATO: lo dice il CV, misurato e mostrato come oggi.
*   Il gradino più lungo è 133 ms, sotto i 143 ms della calibrazione. Con 143 ms il preambolo si legge e il ritmo scende a 11,6 frame al secondo (ADR 0016). Un quarto gradino da 533 ms renderebbe illeggibili gli impulsi da 0,4 s (alternativa B).
*   Copertura sul Find X9, STIMATA dai frame del giorno 2 della M5 (patch a 203,7 nits: 143 DN sopra il nero a 8,95 ms, fondo scala 959 DN):

| | Nits (STIMATI) |
|---|---|
| Gradino da 133 ms al 3% del fondo scala (grigio più scuro misurabile) | circa 2,8 |
| Due gradini validi (8,33 e 33,3 ms) | circa 11–290 |
| Gradino da 8,33 ms all'80% (bianco più luminoso misurabile) | circa 1170 |

*   L'app calcola la copertura con la k della sessione e la mostra prima di partire (CUJ 6, punto 3). Su un telefono più sensibile la finestra scende: se il bianco obiettivo ne esce, l'avviso compare prima del Play.

**Gradino singolo.** Con tre gradini, la regola di oggi ("almeno 2 gradini validi") lascerebbe fuori i grigi sotto circa 11 nits. Per il solo video della gamma la regola diventa:
*   una patch ha un numero con **almeno 1 gradino valido**;
*   il rapporto grigio/bianco attraversa i gradini, da quello del bianco a quello del grigio. Ogni coppia di gradini vicini attraversata (8,33↔33,3 e 33,3↔133) deve avere almeno un controllo di linearità OK nella stessa cattura, sulle patch che hanno 2 gradini validi (controllo A1, entro il 2%). Altrimenti il grigio prende `NON_LINEARE`. Dentro una patch ogni coppia di tempi validi vicini deve stare entro il 2%, non solo la mediana di tutte (ADR 0028);
*   i grigi di mezzo (40–70%) hanno sempre 2 gradini validi su una delle due coppie: la linearità si misura dentro ogni cattura, non si suppone.

Il rapporto resta MISURATO perché la catena dei gradini è controllata nella stessa cattura, come oggi tra due gradini vicini. La regola cambia una soglia della misura (`MIN_VALID_STEPS`), quindi va nell'ADR 0024. In più si applica il doubt-driven-development, perché tocca misura e sfarfallio.

La prova B3 controlla la scala lenta contro quella veloce: il bianco del video della gamma contro la finestra al 10% del video 3, nella stessa sessione.

### 3. Formule della gamma

Per ogni grigio i, con S la media dei frame validi dal secondo 1, come per S_203 (sezione 2 del design):

*   rapporto col bianco (MISURATO): r_i = S_i / media(S dei bianchi vicini validi). Se uno dei due bianchi non ha numero, si usa l'altro; se non ce l'ha nessuno, il grigio prende il motivo del bianco;
*   gamma del punto (MISURATA): γ_i = ln r_i / ln V_i;
*   gamma media (MISURATA): la retta per l'origine nel piano (ln V, ln r), cioè γ = Σ ln r_i · ln V_i / Σ (ln V_i)², sui grigi con OK;
*   scarto dall'obiettivo (MISURATO): d_i = r_i / V_i^γ_obiettivo − 1. Positivo vuol dire più chiaro dell'obiettivo;
*   bianco (STIMATO): L_bianco = k · media(S dei bianchi), con l'ipotesi di O2;
*   stabilità dei bianchi (MISURATA): (max − min) / media degli S dei 9 bianchi.

Cosa misura davvero: la catena lettore + TV. Se l'Xbox manda i livelli in un range diverso da quello che la TV si aspetta (livello del nero HDMI), la gamma misurata lo include. I risultati lo dicono in una riga.

Riempimento: come per le finestre, rispetto alla patch a 203 della calibrazione, anche lei al 10% (ADR 0013). Lo spettro (`SPETTRO_DIVERSO`) tocca solo i nits del bianco, non i rapporti, perché grigi e bianco sono nella stessa modalità.

### 4. Riconoscere le patch del video della gamma

*   **Soglia di acceso: 1 nit** (STIMATO, con la k della sessione) invece di circa 10. Il grigio al 20% vale circa 4–6 nits con un bianco a 200. Con la scala lenta il rumore del nero vale circa 0,2–0,5 nits sul gradino da 8,33 ms (STIMATO dal "nero sotto 3 nits nel 99% dei frame" della v0, a tempi molto più brevi). `Segmenter.segment` riceve già la soglia come parametro (`onS`): cambia solo il valore passato. La nuova costante `GAMMA_ON_NITS` sta in `Thresholds.kt`, con l'ADR 0024.
*   **Limite dichiarato:** con un bianco sotto circa 100 nits e una gamma 2,4 o più, il grigio al 20% scende verso 1 nit e può perdersi. Grazie all'ordine dal chiaro allo scuro si perdono solo lui e l'ultimo bianco.
*   **Rischio:** un nero sollevato (livello del nero HDMI sbagliato tra Xbox e TV) sopra 1 nit tiene "acceso" anche il nero tra le patch. Il risultato è `SINCRONIA_PERSA` su tutto il video. Il "Cosa fare" di `SINCRONIA_PERSA` per la gamma nomina il livello del nero HDMI. La prova del passo 2 misura il nero in Gioco via Xbox prima di scrivere il codice.
*   Preambolo, abbinamento in ordine e tolleranza del 10% sulle durate restano quelli di oggi.
*   Video 12: se la patch nera finale non è riconosciuta, tutta la cattura è `SINCRONIA_PERSA`. Lo stesso se dopo l'ultimo bianco si ripetono patch nera e bianco: il lettore è tornato indietro (ADR 0028).

### 5. Curva PQ: cosa mostra l'app

*   Scala di misura di oggi (36–3840 nits), regole di oggi. Ogni patch è una lettura come le finestre, con picco (primi 3 s) e niente sustained.
*   Per ogni patch: nits nominali, rapporto con S_203 della calibrazione (MISURATO), nits (STIMATI), scarto dal PQ (nits STIMATI / nits esatti − 1).
*   Il **massimo della scala**: il valore più alto tra le patch con OK, e la patch più bassa che ci arriva entro il 2%. Il 2% non è una soglia di misura: è solo un modo di nominare la patch, ed è scritto nei risultati.
*   La patch a 203 della scala è una patch come le altre. Non diventa c, così `cWarnings` non confronta video con metadati diversi.
*   Metadati del video riconosciuto (dal manifest) in cima ai risultati.

### 6. Cosa cambia nei file

| Parte | File | Cambio |
|---|---|---|
| Pattern | `manifest.json`, `gen.py`, `verify.py`, `test_manifest.py` | Sequenze 4–11; ruoli `gammaWhite`, `gammaGrey`, `pqStep`; mastering assente in un video PQ; controlli della sezione 1. Generazione in CI solo a mano, come oggi |
| `core` | `Manifest.kt` | Ruoli nuovi; nessun campo nuovo oltre a quelli della tabella |
| | `ExposureLadder.kt` | `forGamma`: i tre gradini fissi della sezione 2 e la loro copertura |
| | `Gamma.kt` (nuovo, circa 60 righe) | Formule della sezione 3 e regola del gradino singolo |
| | `Measurement.kt`, `Reading.kt` | Letture della curva PQ con il codice della patch; `Reading` prende il campo `code` |
| | `Thresholds.kt` | `GAMMA_ON_NITS` = 1,0, `GAMMA_STEPS_S` = 1/120 · {1, 4, 16}, `GAMMA_MIN_VALID_STEPS` = 1. Tutte provvisorie, ADR 0024 |
| | `Csv.kt` | `schemaVersion` 3: colonne `code`, `ratio_white`, `gamma`; intestazione con `gammaTarget` e `whiteTargetNits`. **Il lettore accetta 2 e 3**, così i CSV della M4 e della M5 restano confrontabili (le colonne mancanti sono vuote) |
| | `Repeatability.kt`, `Measurement.cWarnings` | Leggono solo i CSV dei video 2 e 3: le 12 patch al 10% della scala non devono finire nella dispersione della finestra al 10% |
| App | `MainActivity`, `RunActivity`, `ResultsActivity`, layout, `strings.xml` (it e en) | Pulsanti **Gamma SDR** e **Curva PQ**; scelta della gamma e campo del bianco obiettivo, ricordati come la TV; tabella della gamma e tabella della curva; "Rimisura". **Grafici sopra le tabelle** (approvati il 2026-12-19): gamma di ogni grigio contro la linea obiettivo; curva PQ, nits misurati (STIMATI) contro nominali, assi logaritmici e diagonale del PQ. View con `onDraw`, nessuna libreria |
| Documenti | ADR 0024, 0025; design (riga M5b, sezione 7, Non-Goals); `docs/validation/m5b.md`; README nella M6, con i video 7–11 in una sezione a parte "prove sui metadati" (QB3) | |

Il codice nuovo sta quasi tutto in `core` ed è scritto con il TDD. L'app raccoglie i frame e mostra i risultati, come oggi.

### 7. Gamma senza nero puro (approvata il 2026-12-18; ADR 0026)

**Perché.** Al passo 2 (`docs/validation/m5b.md`) il video 4, con finestre circondate di nero puro, ha dato in Gioco via Xbox una gamma di 2,46 con BT.1886 0 e di 2,95 con BT.1886 −2 e la Luminosità a 20. Decisione dell'autore: su una TV con local dimming la gamma misurata su nero puro non vale, e il passo 3 resta fermo finché la gamma non è affidabile. Serve un video che tenga le zone accese e l'APL (il livello medio dell'immagine) fermo, così vale anche sugli OLED con l'ABL. Il limite dei 4 nits (scelta A dell'autore) resta: un grigio sotto il 3% del fondo scala a 133 ms non ha numero.

**Misure di riferimento sul QE50QN90A (50 pollici, 110,7 × 62,3 cm):** finestra al 10% di 35,0 × 19,7 cm, con il centro a 9,8 cm dal bordo più vicino; finestra al 25% di 55,3 × 31,1 cm, con il centro a 15,6 cm. "APL della luce" è la media della luce sullo schermo rispetto al bianco, calcolata con gamma 2,2 nominale. Con il video 4 va dallo 0,3% (grigio al 20%) al 10% (bianco).

**Opzioni.** Tutte con gli stessi grigi del video 4 (90%–20%) alternati al bianco, bianchi da 5 s e grigi da 8 s (A3), nessun nero dopo il preambolo, e la patch nera nel contesto (8 s, tra gli ultimi due bianchi).

| | 1. Sfondo fisso | 2. APL costante, finestra al 10% (**consigliata**) | 3. APL costante, finestra al 25% |
|---|---|---|---|
| Sfondo | grigio fisso al 40% (codice 414) | cambia con la finestra perché l'APL della luce resti al 18%: dal 33% (codice 356, col bianco) al 48% (codice 482–485, col grigio al 20% e col nero) | come la 2 con l'APL al 30%: dal 29% (codice 320) al 66% (codice 642) |
| APL della luce | dal 12% al 22% (circa ×1,8) | 18% fisso | 30% fisso |
| Pro | Il più semplice: un codice solo, sfondo sempre uguale | ABL e decisioni sulla scena fermi; finestra al 10% come tutti gli altri video, quindi il riempimento relativo dell'ADR 0013 vale com'è | Centro più lontano dal bordo: meno alone dallo sfondo sul punto misurato; mira più facile |
| Contro | L'APL cambia ancora: su OLED l'ABL può muoversi tra bianco e grigio | Lo sfondo cambia a ogni segmento; col grigio al 20% lo sfondo è circa 7 volte più luminoso della finestra, quindi l'alone conta (lo misura la patch nera) | APL alto: su OLED l'ABL abbassa il bianco (fermo, ma più basso); finestra diversa dalla calibrazione: il riempimento relativo è da verificare |

**Scelta: la 2** (QC2, autore). L'APL del 18% è in **luce lineare**, calcolata dai codici con gamma 2,2 nominale e con l'area vera della finestra (formula e livelli nell'ADR 0026): sfondo al codice 355 col bianco, 486 con la patch nera; assestamento a schermo intero al codice 466. È l'unica che tiene ferme insieme l'APL e la finestra al 10% di tutti gli altri video. L'APL al 18% sta sotto la zona in cui l'ABL degli OLED lavora forte (STIMATO, NON VERIFICATO). Il punto debole è l'alone, che la patch nera rende visibile. Se la patch nera mostra troppa luce parassita, si passa alla 3.

**Patch nera nel contesto.** Finestra nera (codice 64) con lo sfondo all'APL di prova, 8 s, poi un bianco da 5 s. Il rapporto nero/bianco misura l'alone del pannello, i riflessi nell'obiettivo a 2 cm e la fioritura del local dimming. Di solito sta molto sotto il 3% del fondo scala: si riporta come INFO, "STIMATO fuori dalla zona valida". **Non si sottrae dai grigi** senza un'altra decisione (autore).

**Come si riconoscono le patch senza il nero in mezzo.**
*   **Preambolo invariato**, su nero, con la soglia di acceso di tutti i video (`ON_NITS`, circa 10 nits), poi 5 s di nero. Poi 8 s di assestamento all'APL di prova (nessuna misura) e la sequenza; dopo l'ultimo bianco, 5 s di nero.
*   **Fronti al posto dei tratti accesi.** Un fronte è un cambio di S di almeno il 10% tra la mediana dei 3 frame utili prima e dei 3 dopo, che dura almeno 3 frame utili. Il cambio più piccolo tra segmenti vicini è bianco contro grigio al 90%: 21% con gamma 2,2, 17% con gamma 1,8.
*   **Frame utile** (solo per i fronti): non saturo e sopra lo 0,2% del fondo scala. Il grigio al 20% sotto il 3% trova comunque i suoi fronti: al passo 2 era all'1,8% a 133 ms, cioè circa 17 DN sopra il nero, contro un rumore della media di circa 0,04 DN (nero tra le patch, passo 2). Non ha però un numero (limite dei 4 nits).
*   **Durate in ordine entro il 10%** (D2, `SYNC_TOL`), come oggi. Il grigio al 20% ha un frame utile ogni 3 (circa 0,27 s): l'errore sulla durata arriva a circa 0,3 s su 5 s (6%), dentro il 10%.
*   **`Segmenter`**: un secondo modo, scelto dal campo `surround` della sequenza. Il modo di oggi non cambia, quindi calibrazione e misura restano come sono. TDD e doubt-driven-development.
*   **ADR 0024:** tolta `GAMMA_ON_NITS` (1 nit), perché la soglia serve solo al preambolo; sparisce il rischio "nero sopra 1 nit". Costanti nuove, provvisorie: `EDGE_MIN_CHANGE` = 10%, `EDGE_MIN_FRAC` = 0,2%. Copertura calcolata con la k della sessione (2,8 nits nel progetto, circa 4,0 al passo 2). Scala lenta e gradino singolo invariati.
*   Respinte: separatori a un livello fisso, perché i grigi al 20% e al 30% stanno sotto qualunque separatore utile; segmentazione solo per tempo, perché un lettore che rallenta sposta tutto senza accorgersene.

**Come si comporta il metodo su altre TV.**
*   **OLED (ABL):** con l'APL fermo anche l'ABL resta fermo, quindi i rapporti col bianco vicino restano puliti. Il nero è vero nero: la patch nera misura solo l'alone del vetro e i riflessi dell'obiettivo. L'ASBL (calo lento dopo minuti di immagine ferma) si annulla coi bianchi alternati; che non scatti con segmenti di 5–8 s è NON VERIFICATO. Lo sfarfallio degli OLED non sempre è a multipli di 120 Hz: lo dice il CV, come oggi.
*   **LCD senza local dimming:** la retroilluminazione è una sola, quindi già il video 4 era valido e il video nuovo dà la stessa gamma. Il nero del pannello (circa 1/1000–1/5000 del bianco, STIMATO) è una parte piccola ma non nulla del grigio al 20%: la patch nera lo mostra. Questo spiega gamme più basse in fondo alla scala (BT.1886 tiene conto del nero).
*   **LCD con oscuramento globale (edge-lit, "contrasto dinamico"):** la luce segue l'APL di tutto lo schermo; con l'APL fermo resta ferma.

**Prova alla TV (passo 2b), criteri fissati qui prima della misura.** TV accesa da almeno 30 minuti, Gioco via Xbox, impostazioni del caso 1 del passo 2 (Contrasto 20, Luminosità 28, Dettaglio ombre +1, BT.1886 0), telefono fermo per tutta la prova. Calibrazione: video 1 in Film da USB all'inizio, per i nits STIMATI. Analisi con l'app della v0 e con lo script del passo 2, esteso ai fronti.

| ID | Cosa | Soglia |
|---|---|---|
| C1 | **Ripetibilità:** video 12 due volte di fila, local dimming Basso | gamma media entro **0,02** tra le due. Se no, C2 non si giudica |
| C2 | **Indipendenza dal local dimming:** video 12 con local dimming Basso e con Alto, in Gioco (QC1: cambia una sola cosa) | gamma media entro **0,05**, e ogni grigio con un numero in tutte e due entro **0,10** |
| C2-controllo | Video 4 con local dimming Basso e Alto, stesse impostazioni | **C2 vale solo se** la gamma media del video 4 cambia tra Basso e Alto di **oltre 0,05**. Se no, C2 è "non giudicabile", non PASS (autore, scritto prima della misura): vorrebbe dire che il local dimming non sposta la gamma nemmeno su nero, e la prova non distingue i due video |
| INFO | Video 4 contro video 12, stesse impostazioni | Quanto pesa il nero puro |
| INFO | Patch nera nel contesto | Rapporto nero/bianco, STIMATO fuori dalla zona valida |

*   **Perché 0,05:** al passo 2 un rapporto ripetuto si sposta di circa lo 0,2%, cioè circa 0,003 di gamma sul grigio al 20%. Uno scatto di BT.1886 ha cambiato la gamma di circa 0,25 (con anche la Luminosità cambiata, NON VERIFICATO). 0,05 è circa un quinto di uno scatto: sotto ciò che l'utente può regolare, quindi la differenza non cambia la sua scelta. Sul grigio al 20% vale circa l'8% di luce. Lo 0,10 per grigio è il doppio, perché i grigi scuri hanno meno frame validi.
*   **Esito.** C1 e C2 PASS: la gamma del video 12 è affidabile su questa TV, e il passo 3 riparte con il video 12. C2 FAIL: si torna al progetto. Un criterio si cambia dopo aver visto i dati solo con un ADR (ADR 0015).
*   **Tempo:** 5 catture da circa 3 minuti (video 12 due volte con Basso, video 12 con Alto, video 4 con Basso e con Alto), più la calibrazione e i cambi di impostazione: circa 30 minuti.

**Domanda D: ISO più alto solo sulla scala lenta.** Risposta dell'autore: niente ISO diverso, il limite dei 4 nits resta. L'ADR 0002 vieta l'ISO nei calcoli perché il suo errore entra nei rapporti tra frame con ISO diversi. Se tutta la scala lenta, bianchi e grigi, stesse allo stesso ISO (per esempio 400), il rapporto grigio/bianco non vedrebbe l'errore e il limite scenderebbe da circa 4 a circa 1 nit. Il bianco in nits però servirebbe la k a ISO 100: l'errore dell'ISO nominale (0,3–0,5 EV) entrerebbe nei nits, contro l'ADR 0002. Resterebbe possibile solo con i nits del bianco presi dalla scala di oggi in un secondo passaggio, respinto (alternativa D). La linearità del sensore a ISO 400 è NON VERIFICATA.

**Risposte dell'autore (2026-12-18).**
*   **QC1.** In Gioco il local dimming non si spegne: C2 si fa con Basso contro Alto, con il video 4 di controllo (tabella sopra).
*   **QC2.** Opzione 2, APL al 18% in luce lineare.
*   **QC3.** Il video 4 esce dall'app prima della release se C2 passa e il video 12 riconosce le patch anche in Film. Dati e file restano in git e in `m5b.md`. **Fatto il 2026-12-23:** la sequenza sta in `tools/v0/video-4.json`.

### 8. Saturazione SDR: Gioco vicino a Film (approvata il 2026-12-19, ADR 0029)

**Scopo.** Trovare il valore di Colore che in Gioco SDR dà i colori più vicini a Film SDR con Colore 25. Solo app di cattura della v0 e uno script in `tools/v0`.

**Prima di cominciare, uguali nelle due modalità:** Spazio colore Auto, Tono colore Caldo2, Tinta, ottimizzatore del contrasto e funzioni automatiche spenti, local dimming Basso. L'autore fotografa i menu, compresi i valori dei 2 punti in Film e in Gioco. Gioco: Contrasto 13, Luminosità 25, ombre −1. Film: Contrasto 43, Luminosità 20, ombre 0. BT.1886 0 in tutte e due.

#### 8.1 Il video

`0-saturazione-sdr.mp4`, ID 0, manifest a parte `tools/v0/saturazione.json`, `bt709`, **circa 2 minuti e 40 secondi**. Finestra al 10% come nel video 12, nessun nero tra le patch.

| Ordine | Segmenti (8 s, 5 s, 8 s) | Poi |
|---|---|---|
| Inizio | assestamento, 8 s | bianco 75%, 5 s |
| 1 | rosso 100%, ciano 100%, magenta 50% | bianco 75%, 5 s |
| 2 | verde 100%, magenta 100%, giallo 50% | bianco 75%, 5 s |
| 3 | blu 100%, giallo 100%, ciano 50% | bianco 75%, 5 s |
| 4 | rosso 50%, blu 50%, verde 50% | bianco 75%, 5 s |
| Fine | grigio 37,5%, 8 s | bianco 75%, 5 s |

*   **Segnale:** il canale più alto è sempre al 75%. Al 100% di saturazione gli altri sono a 0, al 50% sono a 37,5%. Così resta spazio sopra: se Colore è troppo alto, il canale principale sale invece di fermarsi.
*   **APL al 18% in luce lineare**, come nel video 12. Per i colori la luce è 0,2126·R^2,2 + 0,7152·G^2,2 + 0,0722·B^2,2. Lo sfondo resta grigio, dal codice 424 (bianco) al 481 (blu).
*   **Grigio al 37,5%:** serve a correggere la gamma diversa delle due modalità.
*   Due segmenti vicini hanno durate diverse di oltre il 25% (A3) e non sono mai dello stesso colore. Almeno un canale cambia di circa il 75% a ogni passaggio (STIMATO con filtri del sensore inventati).

**ID.** 0 alla saturazione, 13 al video 203, 14 alla misura rapida, 15 libero (ADR 0029).

#### 8.2 I calcoli

Tempi 8,33, 33,3 e 133,3 ms, S = (media − nero) / tempo, dal secondo 1 di ogni patch, separata per R, G e B.

1.  **x = S della patch / S del bianco al 75%**, canale per canale. Il bianco si interpola nel tempo tra i due più vicini.
2.  **Correzione della gamma, solo per le patch al 50%.** Con q = x del grigio al 37,5%, il valore di Film da raggiungere in Gioco è x_Film(50%) + (q_Gioco − q_Film) · (1 − x_Film(100%) dello stesso colore). Usa la gamma misurata nello stesso video. Senza, la sola gamma darebbe E di circa 0,02 anche con colori perfetti (STIMATO).
3.  **E di una patch** = radice della somma dei quadrati delle tre differenze (R, G, B) tra Gioco e Film. **E di una cattura** = media quadratica sulle 12 patch. E = 0,05 vuol dire una differenza tipica del 5% del bianco.
4.  **Controllo secondario (INFO), in Film e in Gioco:** x di rosso + verde + blu al 100%. Vicino a 1 in ogni canale: i colori si sommano bene. Sopra 1 e in discesa quando Colore scende: Colore è alto. Lontano da 1 con ogni valore di Colore: i colori non si sommano su questa TV, e la correzione del punto 2 vale meno.

**Rosso e blu del sensore sono lineari?** Finora era controllato solo il verde. Sulle catture già fatte, con gli stessi limiti del verde (MISURATO):

| Controllo | Rosso | Verde | Blu | Limite |
|---|---|---|---|---|
| Pendenza, 2 catture di linearità della v0 | 0,998–1,000 | 1,002–1,003 | 1,001–1,002 | 0,98–1,02 |
| Residuo massimo | 0,65% | 0,48% | 0,82% | 2% |
| Coppie di tempi vicini, 16 catture del video 12 | 0,46% | 0,80% | 0,57% | 2% |

Il nero di rosso e blu sta entro 0,02 DN da 64, quindi si può usare quello del verde. Sul bianco la linearità passa. Sulle patch colorate si ricontrolla in ogni cattura (S1).

#### 8.3 L'ordine alla TV

Tutto dall'Xbox con VLC, telefono mai toccato, TV accesa da 30 minuti.

1.  **Film, Colore 25:** video della saturazione. È il riferimento.
2.  **Bianco in Gioco, 2 punti, solo guadagno.** Video in pausa sul bianco al 75%, catture di circa 10 secondi. Si cambia il guadagno finché R/G e B/G sono quelli di Film. Oggi in Film R/G è il 7,2% più alto: si abbassano insieme verde e blu, perché alzando il rosso si rischia di tagliarlo vicino al bianco. Al massimo 6 tentativi.
    *   **Luminosità:** si scrive quella del bianco al 75% in Gioco prima e dopo il guadagno (rapporto MISURATO). Il Contrasto non si tocca per tutta la serata: se il bianco cala troppo, decide l'autore alla fine.
    *   **Controllo:** un bianco troppo scuro si rifiuta, ma un grigio scambiato per il bianco no. Lo script scrive la luminosità rispetto a Film: deve essere circa l'80% (STIMATO), con un grigio sarebbe molto meno.
    *   **Se la pausa di VLC lascia scritte sulla patch:** niente pausa. Si cattura solo l'inizio del video, fino al primo bianco (circa 60 secondi invece di 10).
3.  **Colore in Gioco: prima 23 e 25**, per sapere subito se il metodo li distingue (S3). Se non ci riesce ci si ferma. Poi 20, 22 e 24.
4.  **Valori in più**, solo se servono (8.5).
5.  **Gamma in Gioco** con il valore scelto: video 12.
6.  **Film, Colore 25, seconda volta.** Alla fine e non subito dopo la prima: così controlla anche se in tutta la serata si è spostato qualcosa.

**L'offset non si tocca** (autore). Rispetto al proprio bianco, in Film il grigio al 40% ha il 6,5% in meno di blu e in Gioco l'1,6% in meno (MISURATO). Copiarlo con l'offset porterebbe in Gioco un difetto di Film e sposterebbe la gamma. La correzione del punto 2 lavora canale per canale e ne tiene già conto.

#### 8.4 Prove di validità, soglie scritte prima

| ID | Prova | Soglia | Se non passa |
|---|---|---|---|
| S1 | Linearità di R, G e B tra tempi vicini, in ogni patch. Vale solo per i canali sopra il 3% del fondo scala in tutti e due i tempi | entro il 2% (A1, invariata) | quella patch esce da tutti i confronti, così E usa sempre le stesse patch; se sono più di 2 su 12, la cattura si rifà |
| S2 | Film due volte | E tra le due ≤ 0,010, e nessuna patch oltre 0,020 | si rifà Film una volta. Se non passa contro la prima, la serata non vale |
| S3 | **Colore 23 contro 25** in Gioco | E tra le due ≥ 0,030 e almeno 3 volte quella di S2; rosso, verde e blu al 100% più luminosi con 25 | **il metodo non vale: nessun valore scelto** |
| S4 | Bianco al 75% di Gioco contro Film | R/G e B/G entro l'1% | si tiene lo scatto più vicino e lo si scrive |
| S5 | Gioco col valore migliore contro Film | E ≤ il maggiore tra uno scatto di Colore e 0,05 | il risultato è "il più vicino, ma non uguale a Film" |
| S6 | Gamma di Gioco alla fine | media entro 0,05 da 2,18, ogni grigio entro 0,10 dalla cattura 13 / 25 / −1 | si ritocca la gamma, decide l'autore |

*   **Canali deboli.** Un canale sempre sotto il 3% del fondo scala si legge a 133 ms (ADR 0029, punto 3). Non fa scartare la patch; il report li elenca.
*   **Uno scatto** = media di E(23, 24) ed E(24, 25). Il 5% è il limite provvisorio dell'autore (STIMATO).
*   **Perché 0,030.** Se uno scatto vale il 2–4% del colore (ipotesi), tra 23 e 25 E sarebbe 0,035–0,08 (STIMATO). I rapporti R/G sul bianco si ripetono entro circa lo 0,15% (MISURATO), quindi 0,010 per S2 lascia margine.
*   Ogni cattura ripetuta resta nel report, con il motivo.

#### 8.5 Come si sceglie il valore

1.  Si disegna E² contro Colore e vale il **minimo della parabola**, arrotondato allo scatto intero più vicino. Solo se il minimo cade circa a metà tra due scatti (parte decimale tra 0,4 e 0,6) vince **il più basso**: il difetto di partenza è l'effetto neon. Se quel valore non è stato misurato (21), si misura.
2.  Se il minimo è 20 o 25, si prova anche 18 o 27, per non scegliere un estremo.

**Se i colori chiedono valori diversi.** La stessa parabola si fa per ognuno dei sei colori.

*   Valori entro 2 scatti tra loro: si tiene quello generale.
*   Più di 2 scatti: si tiene lo stesso quello generale, che è il compromesso con l'errore totale più piccolo, e il report dice quali colori restano lontani e di quanto. Colore è un comando solo e non può correggerli tutti.
*   Se un colore resta oltre il limite di S5 anche col suo valore migliore, la causa non è Colore. Candidati: Tinta, oppure Spazio colore Auto che si comporta in modo diverso nelle due modalità (NON VERIFICATO). In questa sessione non si toccano: si decide dopo, con i dati.

#### 8.6 Quanto dura (STIMATO)

| | Catture | Minuti |
|---|---|---|
| Film, prima e dopo | 2 | 9 |
| Bianco, catture brevi | 2–6 | 5–12 |
| Colore 23, 25, 20, 22, 24 | 5 | 23 |
| Gamma | 1 | 5 |
| Valori in più | 0–2 | 0–9 |
| **Totale** | **8–10 intere, 2–6 brevi** | **circa 45–60** |

Circa 4,5 minuti per cattura intera, cioè il ritmo della regolazione del 2026-12-19. In più 30 minuti di riscaldamento e il montaggio del telefono.

#### 8.7 Cosa si scrive

*   `gen.py` e `verify.py`: finestra con Cb e Cr; i video 1–12 restano identici. `tools/v0/saturazione.json` con i suoi test.
*   `tools/v0/m5b_saturazione.py` con i test su tracce finte, fissato con un commit **prima** della serata. Riusa le funzioni di `analyze_dng.py` e `m5b_passo2.py`.
*   Dopo: esiti in `docs/validation/m5b.md` e CSV accanto.

**NON VERIFICATO:** che la pausa di VLC non copra la patch, quanto sposta uno scatto del guadagno, che il local dimming tratti allo stesso modo le patch colorate nelle due modalità, che VLC sull'Xbox non cambi i colori.

## Prove alla TV

### Criteri (fissati qui, prima delle misure)

> **Esito per il video 12 (2026-12-23):** B1, B2 e B5 PASS, con catture scelte dopo averle viste e soglie invariate (ADR 0047). B5 senza le condizioni in nits.

Come nella M5 (ADR 0015 e 0021), un criterio si cambia dopo aver visto i dati solo con un ADR che lo dice. B1, B2, B3 e B5 sono stati riscritti per il video 12 il 2026-12-19, dopo il passo 2b (ADR 0028).

| ID | Cosa | Soglia | Dove |
|---|---|---|---|
| B1 | **Ripetibilità della gamma.** Video 12 due volte di fila, telefono e impostazioni invariati | per ogni grigio con OK in entrambe, rapporto col bianco entro il 2% tra le due | Gioco via Xbox |
| B2 | **Sensibilità.** Terza cattura del video 12, dopo le due di B1, con una sola impostazione cambiata di uno scatto (scelta dall'autore, annotata) | almeno un grigio si sposta più del doppio dello scarto massimo di B1 | Gioco via Xbox |
| B3 | **Scala lenta contro scala veloce.** Bianco del video 12 contro il picco della finestra al 10% del video 3, in Gioco e in Film, ogni volta nella stessa modalità e sessione, local dimming Basso. Con Alto non si giudica | entro il 3% in tutte e due le modalità. Se non passa **resta FAIL**: la ripetizione con il video 4 e l'app della v0 serve solo a capire la causa | Gioco via Xbox e Film |
| B4 | **Curva PQ coerente con la calibrazione.** Video 5 in Film: patch a 203 entro il 3% da 1; 203/100 e 400/203 entro il 5% da 2,039 e 1,971 (come K1). Video 6 in Film: patch a 203 entro il 3% dalla c del video 2 della stessa sessione | come scritto | Film da USB |
| B5 | **Sincronia.** Ogni video nuovo riconosciuto almeno una volta senza `SINCRONIA_PERSA` né `VIDEO_NON_VALIDO`. Con gamma 2,2 e bianco vicino a 200 nits il grigio al 20% ha un numero. Con gamma 2,4 e bianco vicino a 160 nits hanno un numero i grigi dal 90% al 30%; il 20% può restare senza, se l'avviso prima del Play lo dice (QB2) | tutti | Film da USB (5–11), Gioco via Xbox (12, 5, 6) |

Perché il 2% di B1: tre calibrazioni di fila col telefono fermo danno 0,95% su S_203 (`m5.md`). Un rapporto dentro la stessa cattura annulla la deriva, quindi il 2% lascia circa il doppio di margine. Il 3% di B3 copre in più la differenza tra picco e media, fino allo 0,8% nella v0.

**Fatto quando:** B1–B5 hanno un esito (PASS o FAIL) con i dati in `docs/validation/m5b.md`, le prove R1–R8 hanno un esito INFO o "non fatta" con il motivo, e ci sono gli screenshot.

### Prove della ricerca (INFO, regole di lettura scritte prima)

Prima di tutte le prove della ricerca, la TV resta accesa almeno 30 minuti (riscaldamento: circa −1% ogni 10 minuti nella prima mezz'ora, `m5.md`). Il video 5 si cattura all'inizio e alla fine di ogni serie. Se la sua patch a 203 si sposta più dell'1%, le differenze tra video sotto il 2% non si leggono. "Uguale" qui vuol dire entro il 2%, il doppio della ripetibilità di fila.

| ID | Prova della ricerca | Come si fa | Come si legge |
|---|---|---|---|
| R1 | 1: quale campo usa Samsung, e se 10000 vale come "sconosciuto" | Video 5–11 in Film da USB, telefono fermo | Patch a 203 (e 300–600) di 7, 5, 8, 9 diverse tra loro: conta il mastering. 10 diversa da 5: contano MaxCLL e MaxFALL. 11 uguale a 6: 10000 è trattato come sconosciuto |
| R2 | 2: piegatura sopra il ginocchio o calo in blocco | Stesse catture, 6 contro 5 | 100 uguale e 400–600 più bassi: piegatura. 100, 203 e 400 più bassi della stessa quota (entro il 2% tra loro): calo in blocco. Altro: si descrive com'è |
| R3 | 3: Filmmaker contro Film | App di cattura della v0 con i tre tempi della scala lenta, passati con adb; video 1 e video 6 in Filmmaker e in Film, telefono fermo; analisi a mano sui frame, come il confronto Film/Filmmaker della M5 | CV per gradino; 203/100 e 400/203; patch a 203 del video 6 (la c di Filmmaker); patch alte fino a circa 1170 nits. Solo INFO: serve al punto 4 dell'ADR 0023, non decide il supporto |
| R4 | 4: inversione 171/199 in Gioco via Xbox | Video 5 e 6 uno dopo l'altro, contrasto 50 e ST.2084 +2, **foto delle impostazioni prima di ogni cattura** | Patch a 203 del 6 sopra quella del 5 di oltre il 2%: l'inversione si conferma. Se no, non si conferma |
| R5 | 5: TV o console | Video 5 e 6 in Gioco dalla chiavetta nella TV, stesse impostazioni di R4. Solo se la TV permette Gioco sulla chiavetta (QB4) | Stesso verso di R4: lo fa la TV. Verso diverso: lo fa l'Xbox |
| R6 | 6: cosa manda l'Xbox | Solo il menu della TV, se esiste (QB4) | Se il menu non c'è, NON VERIFICATO |
| R7 | 7: Game HDR acceso e spento (sul QN90A non c'è un vero HGIG, QB4) | Video 5 e 6 via Xbox, con Game HDR acceso e poi spento | "Acceso" non vuol dire HGIG: il tone mapping della TV resta attivo, solo diverso. Si legge solo se Game HDR cambia il modo in cui la TV usa i metadati: con Game HDR acceso, 5 uguale a 6 vuol dire che con Game HDR la TV non distingue i due metadati; 5 diverso da 6 che li distingue ancora. Lo stesso confronto con Game HDR spento dice se l'opzione cambia qualcosa. In nessun caso si conclude che la TV "segue il PQ fino al picco e poi taglia" come un HGIG |
| R8 | 8: valori della calibrazione Xbox | L'autore legge MinTML, MaxTML e MaxFFTML (LB+RB+LT+RT) con local dimming Basso e Alto, dopo aver fissato le impostazioni | Confronto con il massimo della curva PQ (video 6) nelle stesse impostazioni. Solo INFO |

R6 e R8 non chiedono catture. La prova 9 (colorimetro) non è in programma.

## Alternative considerate

*   **A. Gamma con la scala di misura di oggi.** Nessun codice per la scala, ma copre da circa 36 nits: si perdono i grigi sotto il 40–50% e restano i tempi brevi che sfarfallano. Respinta.
*   **B. Scala lenta a 4 gradini (8,33–533 ms) con la regola dei 2 gradini.** Copre da circa 2,8 nits senza cambiare la regola. Ma un frame da 533 ms non distingue gli impulsi da 0,4 e 0,8 s del preambolo, e sposta le durate lette oltre la tolleranza del 10%: servirebbe un preambolo più lento solo per la gamma. Respinta per il codice in più nel preambolo e nella segmentazione.
*   **C. ISO più alto per la gamma.** Tempi brevi e ritmo pieno, ma i nits del bianco servirebbero la k a un altro ISO, che non c'è (ADR 0002: l'ISO non entra nei calcoli). Respinta.
*   **D. Due passaggi (scala chiara e scala scura).** Due Play per ogni giro di regolazione. Respinta: il giro deve essere uno.
*   **E. Grigi a schermo intero.** L'ABL cambierebbe con il livello del grigio e sporcherebbe la gamma, e il riferimento del riempimento sarebbe diverso. Respinta: finestre al 10%, come l'ancora.
*   **F. Un bianco solo all'inizio e alla fine.** Video più corto, ma la deriva non si annulla grigio per grigio. Respinta: l'ADR 0020 chiede grigi alternati al bianco.
*   **G. Patch nuove dentro il video 2.** Un video in meno, ma cambia l'impronta del manifest e il video 2 non si confronta più con la M4 e la M5. Respinta (sezione 1).
*   **H. Un giudizio "gamma OK" con una tolleranza.** Nessuna tolleranza è validata: l'app mostra numeri e verso. Respinta.
*   **I. Supporto di Filmmaker nell'app con la scala lenta.** Sul Find X9 la patch a 400 della calibrazione avrebbe un solo gradino valido, e servirebbe la regola del gradino singolo anche in calibrazione. Rimandata al punto 4 dell'ADR 0023, con i dati di R3.

## Rischi

| Rischio | Impatto | Contromisura |
|---|---|---|
| Nero sopra 1 nit in Gioco via Xbox (livello del nero HDMI) | Alto: sincronia persa su tutta la gamma | Prova del passo 2 prima del codice; "Cosa fare" che nomina il livello del nero; se serve, soglia rivista con l'ADR 0024 |
| Sfarfallio anche con tempi multipli di 1/120 s (PWM del Game mode non noto) | Medio: `BANDING` sulla gamma | Il CV si misura al passo 2; se supera il 3%, la scala si rivede prima del codice |
| Regola del gradino singolo nasconde un errore di linearità | Medio | Controllo di ogni coppia di gradini attraversata nella stessa cattura; B3 contro la scala veloce; doubt-driven-development |
| Riscaldamento della TV durante le prove della ricerca | Medio sulle differenze sotto il 2% | TV accesa da 30 minuti; video 5 all'inizio e alla fine di ogni serie |
| x265 non scrive un video PQ senza mastering, o la TV non entra in HDR10 | Basso | Documentazione di x265 al passo 1, badge alla TV; se non va, il video 11 esce con un ADR |
| Gioco non attivabile sulla chiavetta | Basso: R5 non si fa | QB4; R5 "non fatta" con il motivo |
| Durata delle sere alla TV (circa 1 ora) | Medio: errori di procedura | Due sere separate; foto delle impostazioni prima di ogni cattura in Gioco |
| CSV della M4 e della M5 non più confrontabili con la `schemaVersion` 3 | Medio: si perde la storia di G4 | Il lettore accetta 2 e 3 (test con un CSV vero della M5) |

## Piano a passi

Ogni passo finisce con test, `floor-guard` e `honesty-check`, revisione e commit locale. Push solo col sì dell'autore (CANCELLO 4).

0.  **Approvazione** di questo progetto e risposte a QB1–QB5. ADR 0024 (scala lenta, gradino singolo, soglia di acceso della gamma) e 0025 (video 4–11, metadati di prova, `schemaVersion` 3). Riga M5b del design.
1.  **Pattern** (pytest prima): manifest 4–11, `gen.py`, `verify.py`, `test_manifest.py`. x265 senza mastering verificato su Context7. Video generati e verificati sul PC. Alla TV: badge HDR10 sui video 5–11, SDR sul 4.
2.  **Prova del rischio, senza codice dell'app** (sera breve, dopo il "via" dell'autore). App di cattura della v0 con i tempi 8,33, 33,3 e 133,3 ms:
    *   video 4 in Gioco via Xbox, due volte: con il bianco della TV vicino a 200 nits (gamma 2,2) e vicino a 160 nits (gamma 2,4, QB2). Si guardano ritmo dei frame, nero tra le patch, CV per gradino e grigio al 20% sopra il 3%;
    *   R3 (Filmmaker contro Film).

    Analisi a mano sui frame. **Si va avanti solo se** il nero sta sotto 0,5 nits, il CV sotto il 3% e il grigio al 20% sopra il 3% sul gradino da 133 ms, in tutti e due i casi. Altrimenti si torna al progetto prima del codice. Se passa solo il caso a 200 nits, il bianco iniziale di 160 si rivede con l'autore.
2b. **Gamma senza nero puro (sezione 7, ADR 0026):** video 12, poi prova alla TV con i criteri C1 e C2, prima del codice dell'app.
3.  **`core`** con il TDD; doubt-driven-development su gamma, gradino singolo e soglia di acceso. Copertura ≥ 90%.
3d. **Saturazione SDR** (autore, 2026-12-19), prima dell'app: prova con l'app della v0 e uno script, non nell'app (sezione 8 e ADR 0029, approvati il 2026-12-19).
4.  **App**: pulsanti, scelte, tabelle e grafici, stringhe. `adb install`, screenshot.
5.  **Sera 1, Film da USB:** calibrazione, video 2 (per B4), video 5–11 (B4, B5, R1, R2), video 5 alla fine.
6.  **Sera 2, Gioco:** calibrazione in Film da USB, poi ingresso Xbox. Gamma: B1, B2, B5; video 3 per B3; R4, R7, R8; poi R5 se si può.
7.  **Chiusura:** `docs/validation/m5b.md` con i CSV, comando del drift report da dare all'autore, `/ponytail-debt`, CANCELLO 3.

## Cose NON VERIFICATE da cui dipende il progetto

*   Che il Game mode del QN90A usi un PWM multiplo di 120 Hz (passo 2).
*   Il livello del nero in Gioco via Xbox tra una patch e l'altra (passo 2).
*   Che x265 scriva un video PQ senza SEI del mastering, e che il QN90A lo mostri in HDR10 (passo 1).
*   Nomi esatti nel menu del QN90A in Gioco di Luminosità, Contrasto, Gamma, Dettaglio ombre e Livello del nero HDMI; Gioco sulla chiavetta; un menu dei metadati (QB4, foto prima del passo 6). Game HDR c'è e "HDR Tone Mapping" no: dichiarazione dell'autore, non una misura.
*   Il bianco di 100 nits di BT.2035 per la stanza buia (QB2).
*   Che il Media Player dell'Xbox passi i codici SDR senza cambiarli. La gamma misurata è comunque quella della catena lettore + TV, e i risultati lo dicono.
*   La copertura della scala lenta sugli altri telefoni: si calcola con la k della sessione e si mostra prima del Play.
