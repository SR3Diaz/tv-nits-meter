# Report M5b: gamma SDR, curva PQ a gradini, metadati HDR

Progetto: `docs/design-m5b.md` (approvato il 2026-12-17). Telefono Oppo Find X9 (CPH2797), camera 2; TV Samsung QE50QN90A. Le scale S, i rapporti, i CV e la gamma sono MISURATI; i nits sono sempre STIMATI.

**A quali valori si riferiscono le misure SDR.** Tutte le misure di questo report fatte fino al 2026-12-20 valgono per le impostazioni scritte accanto a ognuna. Quelle definitive di allora erano Gioco 13 / 38 / ombre −1 / Colore 21 e Film 43 / 20 / ombre 0 / Colore 25 (Contrasto / Luminosità). Sono di nuovo i valori di riferimento dal 2026-12-22 (ADR 0034). I valori diversi dell'ADR 0033 non sono mai stati misurati.

**Come leggere la gamma della TV.** Quella di Gioco SDR è circa 2,17 ± 0,04 (STIMATO, ADR 0034). Le tre cifre delle tabelle servono solo a confrontare catture della stessa sera.

**Nota sul riempimento (2026-12-29):** i valori di riempimento dello script scritti in questo report prima di questa data, serata LG compresa, erano calcolati con la **media** dei frame. Da oggi lo script usa la **mediana**, come `core` (decisione dell'autore, ADR 0058). I numeri già scritti restano com'erano.

## Video

Impronta del manifest nei CSV: `dadfd6d6…` nella M4 e nella M5, `3bcf7808…` dal passo 1 della M5b, `1b210dae…` dal video 12 (ADR 0026, 2026-12-18), con le sequenze 1–11 invariate, `935f957a…` dall'H.264 (ADR 0042, 2026-12-22) e `a75d4b6e…` dal 2026-12-23, senza il video 4 (QC3): le altre sequenze sono invariate. Le sequenze dei video 1–3 sono identiche, e i file dei video 1–3 sono identici byte per byte a quelli della M0. Impronte dei video: `m5b-video.sha256` (tutti provati alla TV: 1–11 entro il 2026-12-18, il 12, di 159,2 s, il 2026-12-19).

## Passo 2 — prova del rischio (2026-12-18)

**Come.** App di cattura della v0 (`tools/v0/capture`, invariata) con i tempi 8,333, 33,333 e 133,333 ms, ISO 100. Lanciata da Claude con adb, solo dopo il "via" dell'autore. Telefono sul treppiede, mai toccato tra le catture. TV accesa circa 10 minuti prima della prima cattura. Lettore sull'Xbox: VLC (dichiarazione dell'autore del 2026-12-19), quindi la gamma misurata comprende VLC. Livello del nero HDMI (TV e Xbox): non controllato. Local dimming Basso in Gioco: secondo l'autore non si può spegnere. Analisi: `tools/v0/m5b_passo2.py` (riusa `analyze_dng.py`), dati in `m5b-2026-12-18-passo2.csv`. Le catture complete hanno tutte `failures=0`, `orphans=0` e `stop=Finito`.

**k della sessione.** Viene dalla patch a 203 del video 1 in Film da USB, con lo stesso telefono fermo: k = 0,01859 nits per DN/s (STIMATA, ipotesi O2). Riscontro: la patch a 10000 del video 6 (finestra al 10%) dà 983 nits STIMATI, come la finestra al 10% della M5 (983, `m5.md`).

**Due errori durante le catture, corretti nell'analisi:**
*   Il primo bianco misurato (42 nits) era un impulso del preambolo, cioè un grigio al codice 509 (circa 51%). Le misure successive sono state fatte sul bianco vero.
*   Durante le catture Claude ha stimato i bianchi con la k presa dal design (143 DN a 8,95 ms, sezione 2 di `design-m5b.md`) e ha detto all'autore "230" e "160 nits". Con la k di stasera gli stessi bianchi valgono **335 e 233 nits STIMATI**. Il valore del design non torna stasera: S_203 = 10957 DN/s, cioè circa 98 DN a 8,95 ms. La copertura del design dipende quindi dalla sessione. Stasera il 3% del fondo scala a 133 ms vale circa **4,0 nits STIMATI**, non 2,8.

### Condizione per andare avanti (design-m5b, passo 2)

| | Caso "2,2" (Gioco via Xbox, BT.1886 0, Luminosità 28) | Caso "2,4" (BT.1886 −2, Luminosità 20) | Soglia |
|---|---|---|---|
| Nero tra le patch a 133 ms, massimo dei frame (STIMATO) | 0,005 nits | 0,003 nits | sotto 0,5: **PASS / PASS** |
| CV per gradino, massimo su tutte le patch | 0,22% | 0,61% | sotto il 3%: **PASS / PASS** |
| Grigio al 20% a 133 ms, mediana della frazione del fondo scala | 5,2% | 1,8% | sopra il 3%: **PASS / FAIL** |
| Ritmo dei frame | 10,78 al secondo | 10,67 al secondo | INFO |
| Frame validi nei primi 3 s, minimo per patch | 10 (grigio al 20%) | 0 (grigio al 20%); 10 senza di lui | INFO |
| Bianco (media dei 9, STIMATO) e stabilità (max − min) / media | 335 nits, 0,07% | 233 nits, 0,15% | INFO |
| Linearità A1 tra gradini vicini, massimo in valore assoluto | 0,71% | 0,74% | INFO (soglia A1 2%) |
| Gamma media, retta per l'origine | **2,46** | **2,95** | INFO |

**Esito: la condizione non passa.** Il caso "2,4" ha il grigio al 20% sotto il 3% a 133 ms. Il resto passa in tutti e due i casi: il nero tra le patch resta lontano da 1 nit, quindi la soglia di acceso di 1 nit regge, e lo sfarfallio non si vede. Per il design si torna al progetto prima del codice. La decisione è dell'autore.

Gamma per grigio (MISURATA, γ_i = ln r_i / ln V_i, r col bianco medio dei due vicini):

| Grigio | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% |
|---|---|---|---|---|---|---|---|---|
| Caso "2,2" | 2,280 | 2,504 | 2,548 | 2,542 | 2,547 | 2,492 | 2,481 | 2,410 |
| Caso "2,4" | 2,644 | 2,799 | 2,889 | 2,920 | 2,987 | 2,958 | 2,957 | — (sotto il 3%) |

**Lettura (INFO):**
*   La regola dell'autore (in Gioco BT.1886 0 vale circa 2,2; ogni scatto cambia la gamma di circa 0,1) **non è confermata** su questa catena: BT.1886 0 dà 2,46. Passando a BT.1886 −2 con la Luminosità da 28 a 20 la gamma sale di circa 0,5. Sono cambiate due impostazioni insieme: quanto viene dalla sola BT.1886 (circa 0,25 a scatto, se la Luminosità non tocca la gamma) è NON VERIFICATO.
*   Cause possibili, tutte NON VERIFICATE: il local dimming Basso con una finestra al 10% su nero (ipotesi dell'autore: le zone si spengono sul nero tra le patch), il livello del nero HDMI non controllato, la catena Xbox + TV. La gamma misurata è quella della catena lettore + TV, con questo video.
*   Il forum dichiara circa 200 nits di paper white con le impostazioni del caso "2,2". Stasera il bianco al 10% su nero vale 335 nits STIMATI. Pattern e TV sono diversi (secondo l'autore il 65 pollici ha un altro pannello), quindi i numeri non sono confrontabili.
*   Telefono: i gradini vicini concordano entro lo 0,8% su ogni patch con due gradini validi, e il grigio al 60% del caso "2,2" ha tutti e tre i gradini validi (A1 −0,02%). La catena dei gradini del gradino singolo (ADR 0024) regge in queste catture.

### R3 — Filmmaker contro Film (INFO)

Video 1 e 6 dalla chiavetta della TV, telefono fermo, prima Film poi Filmmaker. La k di ogni modalità viene dal proprio video 1.

| | Film | Filmmaker |
|---|---|---|
| CV per gradino, massimo (video 1 e 6) | 0,32% | 0,33% |
| 203/100 (atteso 2,039) | 2,006 | 2,006 |
| 400/203 (atteso 1,971) | 1,984 | 1,983 |
| c = S_203 del video 6 / S_203 del video 1 | 0,921 | 0,921 |
| S_203, Filmmaker rispetto a Film | — | −0,6% |

Patch del video 6 (mastering 10000), nits STIMATI in Film. In Filmmaker sono uguali entro lo 0,2%, ciascuna con la k della propria modalità:

| Nominali | 100 | 203,7 | 301 | 401 | 502 | 600 | 703 | 797 | 1004 | 2004 | 4015 | 10000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Film | 98,6 | 187,6 | 261,6 | 328,7 | 390,0 | 439,4 | 492,0 | 526,4 | 594,3 | 734,4 | 853,4 | 982,8 |

*   Con tempi multipli di 1/120 s lo sfarfallio di Filmmaker non compare: CV 0,33% contro il 35% a 2,2 ms della M5. È compatibile con un PWM a 120 Hz, che resta NON VERIFICATO.
*   Dalla patch a 500 in su c'è un solo gradino valido (8,33 ms); il 33 ms è sopra l'80%. Anche la patch a 400 del video 1 ha un solo gradino valido, in tutte e due le modalità, come previsto dall'alternativa I del design per Filmmaker. Serve al punto 4 dell'ADR 0023; non decide il supporto.
*   c = 0,921 come nella M5 (0,92, K4): il mastering a 10000 abbassa tutta la curva in tutte e due le modalità.

## Passo 2b — gamma senza nero puro (2026-12-19)

**Come.** Video 12 (APL al 18% in luce lineare, ADR 0026) e video 4 di controllo, in Gioco dall'Xbox con VLC, file su SSD. Stessa app della v0 e stessi tempi del passo 2 (8,333, 33,333 e 133,333 ms, ISO 100). TV accesa da 40 minuti (autore), livello del nero HDMI "Auto" (autore, non è detto se su TV, Xbox o tutti e due), telefono sul treppiede mai toccato tra le catture. Impostazioni dei criteri, confermate dall'autore dal menu: Contrasto 20, Luminosità 28, Dettaglio ombre +1, BT.1886 0. Le 19 catture analizzate hanno tutte `failures=0`, `orphans=0` e `stop=Finito`.

**Analisi fissata prima delle misure** (`tools/v0/m5b_passo2.py`, commit `88484c2`). Dopo aver visto i dati sono stati aggiunti solo gli elenchi delle catture: calcoli, soglie e criteri non sono cambiati. Dati: `m5b-2026-12-19-passo2b.csv` (criteri), `m5b-2026-12-19-passo2b-bt2.csv` (impostazioni sbagliate, INFO), `m5b-2026-12-19-regolazione.csv` (INFO).

**Nits.** Nessuna calibrazione in questa sessione: i nits usano la k del passo 2, presa con un altro montaggio del telefono, e sono STIMATI e solo indicativi. A parità di video e impostazioni il telefono ha visto il 17% (BT.1886 0) e il 20% (BT.1886 −2) di luce in meno del passo 2: se la TV non è cambiata, i nits veri sono più alti di circa il 20–25%. Gamma, rapporti e CV sono MISURATI e non usano k.

### Criteri (sezione 7 del progetto)

| ID | Misura | Soglia | Esito |
|---|---|---|---|
| C1, video 12 due volte, local dimming Basso | gamma media 2,098 e 2,095: differenza 0,002 | entro 0,02 | **PASS** |
| C2-controllo, video 4 con Basso e Alto | 2,461 e 2,240: differenza 0,221 | oltre 0,05 | **PASS**, C2 è giudicabile |
| C2, video 12 con Basso e Alto | gamma media: differenza 0,021 e 0,023 (contro le due catture Basso); per grigio al massimo 0,059 e 0,061 | entro 0,05 e 0,10 | **PASS** |

Gamma per grigio:

| Cattura | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% | Media |
|---|---|---|---|---|---|---|---|---|---|
| Video 12, Basso, prima | 2,143 | 2,182 | 2,152 | 2,136 | 2,136 | 2,105 | 2,101 | 2,078 | 2,098 |
| Video 12, Basso, seconda | 2,141 | 2,181 | 2,150 | 2,133 | 2,134 | 2,103 | 2,099 | 2,075 | 2,095 |
| Video 12, Alto | 2,202 | 2,199 | 2,205 | 2,170 | 2,131 | 2,136 | 2,131 | 2,093 | 2,119 |
| Video 4, Basso | 2,263 | 2,509 | 2,542 | 2,533 | 2,549 | 2,484 | 2,480 | 2,416 | 2,461 |
| Video 4, Alto | 2,113 | 2,257 | 2,187 | 2,203 | 2,210 | 2,196 | 2,223 | 2,276 | 2,240 |

**Lettura:**
*   Su questa TV, con queste impostazioni, la gamma del video 12 quasi non dipende dal local dimming; quella del video 4 sì, circa dieci volte di più. Il passo 3 può ripartire con il video 12.
*   Tra Basso e Alto il bianco del video 12 sale del 62% (MISURATO come rapporto), la gamma media di 0,02.
*   INFO, video 4 contro video 12 con Basso: il nero puro intorno alza la gamma media di 0,36. Il video 4 ripete il 2,46 del passo 2 anche con il telefono rimontato.
*   INFO, patch nera nel contesto: 0,023% del bianco con Basso e 0,010% con Alto, STIMATO fuori dalla zona valida, non sottratto.
*   CV per gradino al massimo 0,35%; A1 al massimo 0,77%.
*   I fronti hanno trovato tutti i segmenti in tutte le 16 catture del video 12, anche in Film. Durate entro il 7,4% (tolleranza 10%, caso peggiore nella regolazione): le costanti dell'ADR 0026 reggono, ma sulle durate il margine non è largo.
*   La gamma comprende VLC e l'Xbox. Quanto pesino è NON VERIFICATO.

### Impostazioni sbagliate nelle prime tre catture (INFO)

Le prime tre catture sono state fatte con BT.1886 −2 e Luminosità 20: se n'è accorto l'autore guardando il menu dopo la terza. Non contano per i criteri e le prove sono state rifatte da capo. Gamma media: video 12 **2,518** e **2,516**, video 4 **2,961** (al passo 2, stesse impostazioni, 2,953). Anche qui il nero puro alza la gamma, di 0,44. Il grigio al 20% è rimasto sotto il 3% del fondo scala e non ha un numero: medie su 7 grigi.

### Prove non riuscite o non fatte

*   **Altro lettore sull'Xbox:** Screenbox mostra il video tutto nero, cattura scartata. Secondo l'autore gli altri lettori provati dicono che il formato non è supportato.
*   **Video dalla USB della TV in Gioco: non fatta.** Secondo l'autore Gioco si attiva solo se lo chiede l'HDMI. Vale anche per R5.

### Regolazione dell'autore verso 2,2 e 2,4 (INFO)

Video 12, BT.1886 0, local dimming Basso, via Xbox con VLC. Una cattura per riga, quindi senza ripetizione; in C1 i singoli grigi si ripetevano entro 0,003.

| Modalità | Contrasto | Luminosità | Ombre | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% | Media |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Gioco | 20 | 28 | 0 | 2,094 | 2,168 | 2,147 | 2,139 | 2,139 | 2,123 | 2,133 | 2,122 | 2,128 |
| Gioco | 0 | 50 | +1 | 2,183 | 2,179 | 2,154 | 2,124 | 2,075 | 2,093 | 2,084 | 2,043 | 2,071 |
| Gioco | 0 | 50 | 0 | 2,237 | 2,224 | 2,190 | 2,153 | 2,100 | 2,133 | 2,147 | 2,128 | 2,135 |
| Gioco | 0 | 50 | −1 | 2,244 | 2,244 | 2,221 | 2,174 | 2,131 | 2,174 | 2,207 | 2,212 | 2,197 |
| Gioco | 13 | 38 | +1 | 2,104 | 2,164 | 2,155 | 2,131 | 2,117 | 2,096 | 2,093 | 2,059 | 2,084 |
| Gioco | 13 | 38 | 0 | 2,149 | 2,172 | 2,181 | 2,153 | 2,129 | 2,132 | 2,136 | 2,126 | 2,133 |
| **Gioco** | **13** | **38** | **−1** | 2,162 | 2,175 | 2,182 | 2,174 | 2,163 | 2,167 | 2,181 | 2,190 | **2,181** |
| Gioco | 8 | 43 | −1 | 2,122 | 2,212 | 2,196 | 2,173 | 2,140 | 2,166 | 2,188 | 2,186 | 2,180 |
| **Gioco** | **13** | **25** | **−1** | 2,160 | 2,171 | 2,175 | 2,166 | 2,158 | 2,160 | 2,182 | 2,190 | **2,179** |
| Gioco | 16 | 25 | −1 | 2,163 | 2,175 | 2,177 | 2,156 | 2,149 | 2,154 | 2,173 | 2,178 | 2,170 |
| **Film** | 43 | 20 | 0 | 2,320 | 2,389 | 2,394 | 2,383 | 2,422 | 2,404 | 2,451 | 2,388 | **2,409** |

*   **Dettaglio ombre** muove soprattutto i grigi scuri: ogni scatto verso il basso alza la gamma del grigio al 20% di 0,04–0,09.
*   **La sola Luminosità**, da 38 a 25 con Contrasto 13, sposta la gamma al massimo di 0,008; il bianco scende del 36%.
*   **Combinazione più piatta in Gioco:** Contrasto 13, ombre −1. Tutti i grigi tra 2,16 e 2,19, cioè al massimo il 3,7% di luce in più del 2,2.
*   **Sotto il 20% non c'è nessuna misura.** Con ombre −1 l'autore vede il nero "a malapena" ma non schiacciato, a occhio su un video di AVS Forum.
*   La regola dell'autore (in Gioco BT.1886 0 vale circa 2,2 e −2 circa 2,4) con il video 12 torna entro 0,12: 2,10 con ombre +1 e 2,52. Con il video 4 non tornava.

## Passo 3 — `core` contro lo script, sulle stesse catture

**Tolleranza scritta prima del confronto (2026-12-19).** `core` e `m5b_passo2.py` applicano le stesse regole (ADR 0024, 0026) agli stessi frame, quindi devono coincidere a meno degli arrotondamenti del CSV dello script. Per ogni cattura del video 12:

*   stesse patch riconosciute e stessi grigi con un numero;
*   S di ogni patch entro lo **0,01%**;
*   gamma di ogni grigio e gamma media entro **0,001**.

Una differenza più grande è un difetto da spiegare, non una tolleranza da allargare. Differenze volute, dichiarate prima: `core` aggiunge `POCHI_FRAME`, la catena dei gradini e il riempimento sui bianchi (ADR 0027), che possono solo togliere un numero. Queste catture non hanno una calibrazione della stessa sessione: il confronto usa la k del passo 2 e non controlla il riempimento.

**Esito (2026-12-19; rifatto uguale dopo le correzioni della revisione e dopo le regole dell'ADR 0028): dentro la tolleranza in tutte le 16 catture del video 12** (3 dei criteri, 2 con le impostazioni sbagliate, 11 della regolazione). Frame per frame dai `frames.csv` della v0, con un test provvisorio che non sta nel repository.

| | Tolleranza | Scarto massimo |
|---|---|---|
| S di ogni patch | 0,01% | sotto 10⁻¹³% |
| Gamma di ogni grigio e gamma media | 0,001 | sotto 10⁻¹⁴ |
| Patch riconosciute e grigi con un numero | uguali | uguali |

*   `POCHI_FRAME` e la catena dei gradini non hanno tolto nessun numero: almeno 12 frame nella media di ogni patch con un numero, A1 per coppia di gradini al massimo 0,80%. Senza numero solo il grigio al 20% delle due catture con BT.1886 −2, come nello script.
*   **Cosa dice:** `core` fa gli stessi conti dello script. Non è una conferma indipendente che la regola sia giusta, perché la regola è la stessa.
*   **Cosa non dice:** il riempimento rispetto alla calibrazione, la k della sessione e i nits del bianco restano NON VERIFICATI su dati veri per il video 12, e così la curva PQ in `core` (provata solo su tracce finte). Si vedono alla TV, passi 5 e 6.
*   **INFO, assestamento della TV.** La media parte dal secondo 1 (`SETTLE_S`, ADR 0012). Partendo dal secondo 3 la gamma di un grigio cambierebbe al massimo di 0,014 in 13 catture su 16; nelle tre con la Luminosità a 50 fino a 0,032, sul grigio al 90%. È un errore piccolo, sempre dallo stesso lato tra catture con le stesse impostazioni; la soglia non cambia.

## Quanto è solida la gamma (2026-12-22, solo al PC, INFO)

Script `tools/v0/gamma_info.py`, sulle 26 catture della gamma già fatte: 21 del video 12 e 5 del video 4. Nessuna soglia e nessun esito cambiano. Tutto MISURATO. Le catture della saturazione non hanno la scala dei grigi, quindi qui non entrano.

| Video 12 | Gamma media | Quadranti, dal più basso al più alto | Nero / bianco | Grigio che si muove di più, 2ª metà contro 1ª | Dal secondo 3 |
|---|---|---|---|---|---|
| **Gioco 13 / 38 / −1, sera** | 2,173 | 2,139–2,206 | 0,025% | −1,5% | +0,005 |
| Gioco 13 / 38 / −1, sessione prima | 2,181 | 2,160–2,203 | 0,025% | −1,7% | +0,004 |
| Film 43 / 20 / 0 | 2,409 | 2,384–2,435 | 0,022% | −0,1% | 0,000 |
| Gioco 20 / 28 / +1, Basso | 2,098 | 2,079–2,117 | 0,023% | −0,3% | 0,000 |
| Gioco 20 / 28 / +1, Alto | 2,119 | 2,108–2,129 | 0,010% | −2,3% | +0,008 |
| Tutte e 21 | | differenza da 0,021 a 0,071 | da 0,010% a 0,029% | fino a −3,2% | da 0,000 a +0,010 |

*   **Numero di grigi:** 8 su 8, tranne le due catture del video 12 e le due del video 4 con BT.1886 −2 (7, manca il 20%). Le loro medie non si confrontano con le altre.
*   **Quadranti:** la metà in alto del sensore dà sempre una gamma più alta. Con il video 4 e local dimming Alto la differenza sparisce (0,001). Perché: ADR 0035.

**Secondo 1 contro secondo 3** (21 catture del video 12):

| | Dal secondo 1 (regola di oggi) | Dal secondo 3 |
|---|---|---|
| Gamma media | — | più alta al massimo di 0,010 |
| Singolo grigio | — | cambia al massimo di 0,031 (90%, Luminosità 50) |
| Luce ancora in movimento, 2ª metà contro 1ª | fino al 3,2% | al massimo 0,3% |
| Fotogrammi nella media di un bianco, caso peggiore | 12 | **5** (`core` ne chiede almeno 10) |
| Fotogrammi nella media di un grigio, caso peggiore | 20 | 14 |

*   **Proposta, da decidere dopo la LG:** se la regola cambia, grigi dal secondo 3 e bianchi dal secondo 1. I bianchi sono già fermi (al massimo 0,31%) e durano solo 5 secondi. Con questa variante la gamma media è la stessa che partendo per tutti dal secondo 3, entro 0,001. La regola oggi **non** cambia.

## Saturazione SDR — Gioco contro Film (sera del 2026-12-19)

> **Nota del 2026-12-23: riferimento del bianco IN DUBBIO, causa NON VERIFICATA.** Molto probabile che il 19 dicembre Film SDR avesse un bilanciamento diverso da 0; dichiarazione dell'autore, coerente con i RAW, valori non noti. L'autore l'ha rimesso a 0 il 2026-12-22, dopo le misure. Il guadagno di Gioco R0 V−11 B−13 potrebbe copiare una regolazione fatta a mano. I valori qui sotto restano come sono stati misurati. Prova e regole: ADR 0045.

**Come.** Progetto: `docs/design-m5b.md`, sezione 8, e ADR 0029, con le soglie scritte prima. Video `0-saturazione-sdr.mp4` dall'Xbox con VLC, app della v0, tempi 8,333, 33,333 e 133,333 ms. TV accesa da 30 minuti e telefono fermo sul treppiede (autore). Tutte le catture usate hanno `failures=0`, `orphans=0` e `stop=Finito`. Dati: `m5b-2026-12-19-saturazione.csv`. I rapporti sono MISURATI; il risultato dice "vicino a Film", non "colore giusto".

**Impostazioni.** Film: Colore 25, Contrasto 43, Luminosità 20, ombre 0. Gioco: Contrasto 13, Luminosità 25, ombre −1. In tutte e due BT.1886 0, Caldo2, Spazio colore Auto, local dimming Basso (dichiarate dall'autore).

| Prova | Esito | Misura |
|---|---|---|
| S1, linearità | **PASS** | al massimo 0,89% (limite 2%), nessuna patch scartata |
| S2, Film due volte, a inizio e fine serata | **PASS** | E 0,0014 (max 0,010), patch peggiore 0,0023 (max 0,020) |
| S3, Colore 23 contro 25 | **PASS** | E 0,056 (min 0,030), primari più luminosi con 25 |
| S4, bianco al 75% contro Film | **FAIL** | R/G −0,07%, B/G −1,06% (max 1%) |
| S5, valore scelto contro Film | **FAIL** | E 0,0511 (max 0,050) |
| S6, gamma alla fine | **PASS** | media 2,173, grigio più lontano 0,052 (max 0,10) |

| Colore in Gioco | 20 | 21 | 22 | 23 | 25 |
|---|---|---|---|---|---|
| E da Film | 0,0514 | **0,0511** | 0,0564 | 0,0692 | 0,1160 |
| Solo patch al 100% | 0,037 | 0,036 | 0,049 | 0,072 | 0,139 |
| Solo patch al 50% | 0,063 | 0,063 | 0,063 | 0,066 | 0,088 |

**Valore scelto: Colore 21** (minimo della parabola a 20,9). È il più vicino a Film, **ma non uguale a Film** (S5 FAIL).

*   **Scostamento dal progetto: Colore 24 non misurato**, deciso dall'autore dopo aver visto 20, 22, 23 e 25. Lo script lo chiede, quindi nel CSV la scelta risulta "MANCA"; il 21 viene dalle stesse funzioni senza quel valore. Con E a 24 a metà tra 23 e 25 il minimo resterebbe a 20,9. Uno scatto, la media di E(23, 24) ed E(24, 25), non è misurato: per S5 vale il limite di 0,050.
*   **20 e 21 sono quasi pari:** la loro distanza da Film differisce di 0,0003, meno della ripetibilità (0,0014).
*   **I colori chiedono valori diversi:** ciano 19,6, rosso e magenta 20,9, blu 21,0, verde 21,2, giallo 23,7. Verde, ciano e giallo restano almeno a 0,050 da Film con ogni valore provato: la causa non è il comando Colore. Candidati NON VERIFICATI: Tinta, o un trattamento diverso dei colori poco saturi.
*   **La correzione della gamma non cambia la scelta:** senza, il minimo sarebbe ancora a 20,9 (E 0,075 invece di 0,051 con Colore 21).
*   **Conferma dell'effetto neon (INFO):** rosso, verde e blu insieme, rispetto al bianco, danno 0,98–1,06 in Film e 1,13–1,27 in Gioco con Colore 25. Con 21 scendono a 1,02–1,08.

**Bianco.** Guadagno dei 2 punti in Gioco R0 V−11 B−13 (prima 0, 0, 0), offset non toccato. R/G passa da −7,05% a −0,07% e B/G da +2,11% a −1,06% rispetto a Film. La luce del bianco al 75% scende dell'8,9%. S4 passava nella prova breve (B/G −0,73%) e con Colore 23 (−0,97%); il guadagno non è stato ritoccato per tenere confrontabili le catture.

**Luminosità 38.** Le catture di Colore sono a 25; la gamma finale è a 38 per scelta dell'autore, che trova 25 troppo scuro. Controllo con una cattura in più (INFO, regola scritta prima, fuori dal CSV): Colore 21 a 38 contro Colore 21 a 25 dà E 0,0024 (max 0,010), patch peggiore 0,0038 (max 0,020), bianco R/G +0,05% e B/G +0,25% (max 1%). **Non è cambiato.** La distanza da Film è 0,0515 (0,0511 a 25). A 38 il bianco al 75% dista da Film R/G −0,02% e B/G −0,82%, ed è l'11% più luminoso di quello di Film. S4 e S5 restano FAIL: si giudicano sulle catture a 25. Gli altri valori di Colore a 38 non sono misurati.

### Spazio colore Auto contro Personalizzato, valori di default (INFO)

Regola scritta prima: uguali se E ≤ 0,010, nessuna patch oltre 0,020 e bianco entro l'1%. Catture fuori dal CSV.

| | E | Patch peggiore | Bianco, scarto massimo | Esito |
|---|---|---|---|---|
| Film, Colore 25 | 0,0005 | 0,0008 | 0,09% | uguali |
| Gioco, Colore 23 | 0,0003 | 0,0005 | 0,07% | uguali |
| Gioco, Colore 21 | 0,0003 | 0,0006 | 0,01% | uguali |

Con Colore 21 la distanza tra Gioco e Film è 0,0511 sia in Auto sia in Personalizzato: pari, quindi si resta su Auto.

### Gamma finale in Gioco, altre quattro regolazioni (INFO)

Video 12, stessa sera, ombre −1 salvo dove scritto, BT.1886 0, Colore 21, guadagno R0 V−11 B−13. Una cattura per riga, senza ripetizione. Solo la prima riga entra in S6. Catture delle altre quattro fuori dal CSV.

| Contrasto | Luminosità | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% | Media | Bianco rispetto a 13 / 38 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **13** | **38** | 2,108 | 2,158 | 2,172 | 2,168 | 2,158 | 2,163 | 2,177 | 2,177 | **2,173** | 100% |
| 13, ombre −2 | 38 | 2,121 | 2,164 | 2,191 | 2,183 | 2,174 | 2,193 | 2,218 | 2,236 | 2,216 | 99,7% |
| 10 | 40 | 2,136 | 2,190 | 2,188 | 2,170 | 2,137 | 2,157 | 2,181 | 2,176 | 2,171 | 98,3% |
| 11 | 38 | 2,186 | 2,206 | 2,198 | 2,179 | 2,142 | 2,155 | 2,184 | 2,178 | 2,174 | 95,3% |
| 40 | 20 | 2,104 | 2,145 | 2,158 | 2,146 | 2,241 | 2,253 | 2,284 | 2,263 | 2,256 | 93,6% |

*   **13 / 38 e 10 / 40 sono pari:** rispetto a una gamma 2,2 esatta i grigi hanno al massimo il 3,7% e il 4,5% di luce in più.
*   **Contrasto 11 non si tiene,** per la regola scritta prima (grigio peggiore al massimo al 3,3% di luce in più): arriva al 4,2%. I grigi chiari sono più vicini a 2,2, quelli al 50% e 40% un po' più lontani. Resta 13 / 38.
*   **Contrasto 40** alza la media ma non in modo uniforme: dal 60% in su la curva resta quasi uguale, dal 50% in giù si scurisce. Il grigio al 20% ha circa il 13% di luce in meno che con 13 / 38, rispetto al proprio bianco. La previsione fatta prima della cattura (media più bassa) era sbagliata.
*   **Dettaglio ombre −2 non si tiene,** per la regola scritta prima (grigio peggiore entro il 3,3% di luce da 2,2, in più o in meno). Dal 90% al 30% tutti i grigi sono più vicini a 2,2 che con −1, ma quello al 20% ha il 5,6% di luce in meno. Resta −1.
*   **Nero vicino al codice 17** (scala a 8 bit): a occhio, su un video di AVS Forum, l'autore non lo vede schiacciato nemmeno con −2. Sotto il 20% continua a non esserci nessuna misura.

## Calibrazione di Gioco SDR a Contrasto 40 (sera del 2026-12-23)

**Come.** Regole nell'ADR 0046, scritte prima; quella della gamma è stata sostituita dall'autore dopo la prima cattura di Gioco. TV accesa da più di 30 minuti (autore), telefono fermo, Xbox con VLC, script `calibrazione_sdr.py`. Impostazioni dichiarate dall'autore: **le foto dei menu non sono state mandate**. Distanze dei bordi del telefono non scritte e mira non controllata sul rettangolo bianco; i quattro quadranti danno gamme entro 0,036. Tutto MISURATO; dice "vicino a Film", mai "colore giusto". File in `out/calibrazione-sdr/` (fuori da git).

**Film, riferimento (45 / 25 / Colore 25, il resto a 0).** Gamma media 2,411, grigi 2,39–2,44, 90% al 77,5% del bianco. Bianco al 75%: R/G 0,416, B/G 0,646. Il 19 dicembre era 0,447 e 0,629: coerente con un Film regolato a mano quella sera, ma non è una prova, perché oggi sono diversi anche Contrasto, Luminosità e posizione del telefono.

**Film ripetuto a fine serata:** E 0,0014 (max 0,010), bianco −0,19% e +0,27% (max 1%). **La serata vale come confronto.**

**Bianco di Gioco contro Film (limite 1%)**

| Guadagno | Cattura | R/G | B/G | Esito |
|---|---|---|---|---|
| 0/0/0 | intera | −0,02% | −1,04% | FUORI |
| **R−1 V−1 B0** | breve, tentativo 1 | −0,08% | −0,47% | entro |
| **R−1 V−1 B0**, BT.1886 −1 | intera | −0,31% | −0,32% | entro |

**Gamma di Gioco (40 / 25, R−1 V−1 B0, Colore 20), obiettivo 2,2**

| Ombre / BT.1886 | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% | Media | Scarto massimo 80–20% | Medio |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 / 0 | 2,096 FUORI | 2,140 | 2,149 | 2,131 | 2,149 | 2,111 | 2,116 | 2,088 | 2,107 | 0,112 FAIL | 0,074 |
| −1 / 0 | 2,084 FUORI | 2,149 | 2,156 | 2,132 | 2,161 | 2,127 | 2,143 | 2,127 | 2,135 | 0,073 PASS | 0,058 |
| **0 / −1** | 2,236 | 2,254 | 2,236 | 2,232 | 2,247 | 2,212 | 2,211 | 2,181 | **2,203** | **0,054 PASS** | **0,030** |

Il secondo e il terzo differiscono di 0,019, meno di 0,02: decide lo scarto medio. In tutte il 90% è ben distinto dal bianco (al massimo 80,2%), nessuna cattura è satura (al massimo 0,24 del fondo scala) e nero / bianco è 0,019–0,020%.

**Colore di Gioco, con guadagno e gamma finali**

| Colore | 20 | **21** | 22 |
|---|---|---|---|
| E da Film | 0,0309 | **0,0243** | 0,0277 |
| E da Film ripetuto | 0,0307 | **0,0241** | 0,0274 |
| Solo patch al 100% (INFO) | 0,0257 | **0,0217** | 0,0316 |

*   **Colore 19 non misurato** (autore), dopo aver visto 20 e 21: andava nella direzione sbagliata. È uno scostamento dalla regola.
*   Le patch al 100% dipendono poco dalla gamma e danno lo stesso valore: la gamma 2,4 di Film non cambia la scelta.
*   Il 19 dicembre la distanza migliore era 0,0511.
*   La gamma della tabella è misurata con Colore 20. Con 21 è uguale entro 0,002 su ogni grigio (A3, qui sotto).

**Dal 2026-12-26 la Luminosità di Gioco SDR è 30** (autore, ADR 0049); il resto è come qui sotto.

**Valori di Gioco SDR DEFINITIVI (autore, "prova a occhio ok", 2026-12-24), "vicino a Film", non "colore giusto":** Contrasto 40, Luminosità 25, Colore 21, ombre 0, BT.1886 −1, guadagno R−1 V−1 B0, offset 0/0/0, local dimming Basso, Caldo2, Spazio colore Auto. Film resta com'è: Contrasto 45, Luminosità 25, Colore 25, il resto a 0.

**Prova a occhio (dichiarata dall'autore, 2026-12-24).** Con BT.1886 −1 e ombre 0, la barra 17 del video Black Clipping di AVS HD 709 si vede ancora; la 16 e quelle sotto restano nere. Scostamenti da quello che era previsto: ha usato questo video **al posto della scena molto scura di un gioco**, e il risultato con BT.1886 0 non è riportato. È una prova a occhio, **non una misura**: dice che su quel video il primo gradino sopra il nero non si perde, non quanto è luminoso, né come si vedono le scene scure dei giochi.

**Nota: Colore 21 o 22? Ricontrollo con dE2000 (2026-12-30, INFO, nessun esito cambia).** Fatto dal consigliere dell'autore sulle stesse catture (`film-1`, `gioco-20`, `gioco-21`, `gioco-22`). dE2000 è una formula che stima quanto l'occhio nota la differenza tra due colori: più basso è, più sono simili. I numeri sono stati ricontrollati: lo script ridà gli stessi, e la formula coincide con quella di `colour-science`.

| dE2000 medio da Film, STIMATO | 20 | **21** | 22 |
|---|---|---|---|
| Metà saturazione (50%) | 1,56 | 1,37 | **1,19** |
| Colori pieni (100%) | **1,03** | 1,07 | 1,17 |
| Tutti e dodici | 1,30 | 1,22 | **1,18** |

*   **Nel totale 21 e 22 sono pari:** 0,04 di differenza, quanto Film misurato due volte (in media 0,04).
*   **A metà saturazione è migliore 22, nei colori pieni 21.** Nei colori pieni anche 20 è alla pari con 21: con un altro modo di passare dai dati del telefono ai colori vince 21 (0,90 contro 0,96).
*   **Contro la teoria (BT.709, gamma 2,2) invece che contro Film** nel totale è un soffio meglio 21: 2,12 contro 2,16.
*   **Perché la scelta di allora dava 21 più netto:** la distanza E pesa la luce, non quanto l'occhio nota la differenza.
*   **Limiti:** metodo scelto dopo aver visto i dati; una cattura per valore; nessun colorimetro, i colori sono ricostruiti dal telefono; 22 non è mai stato misurato a Luminosità 30.
*   **Il valore di riferimento resta 21** (deciso dall'autore, 2026-12-30, ADR 0046). **Dal 2026-12-31 è 22,** scelta dell'autore tra due valori pari (ADR 0060).

### A3: l'app vera alla TV (2026-12-23) — PASS

Prima misura intera dell'app a una TV vera, con il video 12 **originale** (versione 1, HEVC). Gioco con i valori proposti qui sopra, Colore 21, telefono nella stessa posizione. Esito OK, 8 grigi su 8, nessun avviso, nessuna cattura fallita e nessun frame perso.

*   **57 numeri su 57 uguali allo script** (ADR 0036: rapporti entro lo 0,01%, gamme entro 0,001; differenza trovata: zero alla sesta cifra).
*   Gamma media **2,202**; con l'app di cattura della v0, poco prima e con Colore 20, 2,203. Grigio più lontano da 2,2: 0,055 (80%).
*   Vale per una TV, una modalità e un telefono. App e script usano la stessa regola: non è un confronto con uno strumento.

### A4: video H.264 contro HEVC (2026-12-23) — FAIL

Una cattura per video, una dopo l'altra, stesse impostazioni e telefono fermo. Limiti dell'ADR 0042, scritti prima. Tutto MISURATO.

| | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% | Media |
|---|---|---|---|---|---|---|---|---|---|
| HEVC, 4K, 10 bit | 2,236 | 2,254 | 2,236 | 2,231 | 2,246 | 2,211 | 2,210 | 2,179 | 2,201 |
| H.264, Full HD, 8 bit | 2,166 | 2,240 | 2,237 | 2,217 | 2,247 | 2,234 | 2,205 | 2,190 | 2,208 |
| Differenza | **−0,070** | −0,013 | +0,001 | −0,015 | +0,001 | +0,023 | −0,005 | +0,012 | +0,006 |

*   **VLC apre l'H.264** e l'app di cattura legge 8 grigi su 8. La media passa (limite 0,02). Il **90% no** (limite 0,05): vale lo 0,7% di luce rispetto al bianco.
*   **Non è rumore della lettura:** in tre misure HEVC della stessa sera il 90% è cambiato di meno di 0,001. L'H.264 però è stato misurato una volta sola.
*   Con l'H.264 il bianco ha l'1,0% di luce in più e il grigio al 90% l'1,8% in più. Nei due file il codice del 90% e quello del bianco sono gli stessi.
*   **Causa NON VERIFICATA.** Candidati: VLC o l'Xbox che convertono 8 bit e Full HD in modo diverso, o la TV.

**Ripetizione dell'H.264, regola scritta prima di vederla (autore, 2026-12-23).** Una sola cattura in più, stesse impostazioni. A4 resta FAIL in ogni caso: limite invariato, niente media tra le due catture, nessuna terza prova stasera.

*   90% di nuovo oltre 0,05 dall'HEVC: differenza ripetuta, causa NON VERIFICATA.
*   Se rientra: risultato non ripetibile, da capire prima della release.
*   **Il telefono è stato mosso tra la prima coppia e questa cattura** (portato sul bordo e rimesso al centro dall'autore). Il confronto con l'HEVC di prima comprende quindi anche lo spostamento.

**Esito della ripetizione: differenza ripetuta, causa NON VERIFICATA.** 90% a 2,171, cioè **−0,065** dall'HEVC (la prima volta −0,070, limite 0,05). Media 2,208 (+0,007), altri grigi entro 0,025. Le due catture H.264 sono uguali entro 0,005 su ogni grigio, anche con il telefono mosso in mezzo. A4 resta FAIL.

**Una parte della causa (2026-12-30, MISURATO, `limiti-del-metodo.md`, punto 2):** leggendo tutto con il solo tempo da 8,33 ms le differenze al 90% diventano −0,051 e −0,046. Circa **0,02 dei 0,07 viene dai tempi di posa**; il resto è senza causa. A4 resta FAIL, il limite non si riapre.

### B1, B2 e B5 per il video 12 (2026-12-23) — PASS

Catture scelte **dopo averle viste**, soglie invariate (ADR 0047, con tutte le differenze dal criterio scritto). QN90A in Gioco, impostazioni dichiarate dall'autore senza foto. Differenza del rapporto col bianco tra le due catture, MISURATA:

| | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% | Massimo | Soglia |
|---|---|---|---|---|---|---|---|---|---|---|
| B1: `gioco-c40`, poi `hevc` | 0,00% | +0,02% | +0,02% | +0,01% | +0,03% | +0,01% | +0,07% | +0,14% | **0,14%** | entro 2% |
| B2: BT.1886 da 0 a −1 | −1,48% | −2,52% | −3,08% | −4,99% | −6,54% | −8,84% | −10,90% | −13,98% | **13,98%** | oltre 0,29% |

*   **B1:** Colore 21; prima cattura dell'app vera, seconda dell'app della v0.
*   **B2:** Colore 20, catturata prima di B1 invece che dopo.
*   **B5:** video 12 riconosciuto in tutte e quattro, 8 grigi su 8. Le condizioni in nits **non sono verificate**: la release è senza nits.

### A5: telefono fuori posto (2026-12-23) — PASS

App vera, video 12 HEVC, telefono spostato di lato apposta: il bordo del rettangolo bianco passava a circa metà della zona gialla. Risposta: **NON_RIEMPITA**, "centra il telefono", nessun numero di gamma né sullo schermo né nel CSV. Preso per buono, avrebbe dato una gamma media di 1,14, sbagliata (script, INFO).

**Solo un errore grosso.** Uno spostamento piccolo e il telefono storto restano NON VERIFICATI: la prova sulla LG (B5) resta obbligatoria.

## Picco in Gioco HDR, fase 1 (2026-12-26)

Regole dell'ADR 0048, scritte prima. CSV: `m5b-2026-12-26-picco-gioco-hdr.csv`. Catture in `out/picco-gioco-hdr/`. Gioco HDR da Kodi, local dimming Basso, Contrasto 50, Luminosità 50, ST.2084 0, ombre 0, Colore 25. Telefono fermo. TV in uso da circa due ore.

| Cattura | Game HDR | Xbox | Video | Picco dichiarato | MaxCLL / MaxFALL |
|---|---|---|---|---|---|
| a, b | acceso | 0/1000/1000 | `5k-scala-pq-kodi` | 1000 | 402 / 41 |
| c | acceso | 0/1000/1000 | `6-scala-pq-m10000` | altissimo (10000 nel file) | 10000 / 10000 |
| g | acceso | 0/1000/1000 | `9-scala-pq-m10000-cll402` | altissimo (10000 nel file) | 402 / 41 |
| d | acceso | **0/400/400** | `5k-scala-pq-kodi` | 1000 | 402 / 41 |
| e | **spento** | 0/1000/1000 | `5k-scala-pq-kodi` | 1000 | 402 / 41 |
| f | **spento** | 0/1000/1000 | `6-scala-pq-m10000` | altissimo | 10000 / 10000 |
| h | **spento** | 0/1000/1000 | `9-scala-pq-m10000-cll402` | altissimo | 402 / 41 |

**Ripetibilità: PASS**, b contro a al massimo 0,3% (limite 2%).

**Limite:** il telefono era inclinato, ma fermo per tutte le catture (autore). I confronti tra catture valgono; la vicinanza alla PQ può contenere un po' di quell'errore.

1.  **Kodi usa la calibrazione dell'Xbox? No.** Con l'Xbox a 400 invece di 1000 la curva cambia al massimo dello 0,9% (limite 4%).
2.  **Game HDR acceso, la TV guarda il picco dichiarato? Sì.** Fino a −21,8% a 1000 nits. Il video 9, che cambia solo il picco, fa lo stesso del 6 (entro lo 0,7%): conta il picco del mastering. Un effetto di MaxCLL e MaxFALL qui non si vede.
3.  **Game HDR spento, la TV guarda il picco dichiarato? Sì, e di più.** Fino a −34,7% a 1000 nits. Il 6 e il 9 danno la stessa curva entro lo 0,9%.

Luce assoluta, con il gradino a 203 di a = 1 (MISURATA):

| Gradino (nits nominali) | PQ esatta | a | b | c | g | d | e | f | h |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 0,490 | 0,468 | 0,468 | 0,525 | 0,528 | 0,468 | 0,411 | 0,513 | 0,512 |
| 204 | 1,000 | 1,000 | 1,000 | 1,171 | 1,170 | 1,000 | 0,942 | 1,013 | 1,013 |
| 301 | 1,477 | 1,540 | 1,538 | 1,754 | 1,754 | 1,527 | 1,511 | 1,431 | 1,432 |
| 401 | 1,971 | 2,110 | 2,105 | 2,315 | 2,319 | 2,107 | 2,093 | 1,830 | 1,847 |
| 502 | 2,463 | 2,578 | 2,569 | 2,644 | 2,650 | 2,566 | 2,500 | 2,160 | 2,167 |
| 600 | 2,947 | 2,931 | 2,921 | 2,911 | 2,907 | 2,903 | 2,790 | 2,417 | 2,421 |
| 703 | 3,451 | 3,293 | 3,287 | 3,156 | 3,141 | 3,267 | 3,017 | 2,640 | 2,633 |
| 797 | 3,914 | 3,662 | 3,657 | 3,348 | 3,344 | 3,646 | 3,306 | 2,722 | 2,712 |
| 1004 | 4,930 | 4,698 | 4,691 | 3,675 | 3,684 | 4,685 | 4,507 | 2,945 | 2,944 |
| 2004 | 9,836 | 4,784 | 4,774 | 4,476 | 4,477 | 4,762 | 4,753 | 3,361 | 3,367 |
| 4015 | 19,709 | 4,787 | 4,773 | 4,746 | 4,730 | 4,752 | 4,744 | 3,663 | 3,662 |
| 10000 | 49,091 | 4,792 | 4,787 | 4,777 | 4,746 | 4,754 | 4,758 | 4,743 | 4,733 |

Confronti (MISURATI):

| Gradino | b / a | d / a | c / a | g / a | e / a | f / e | h / e |
|---|---|---|---|---|---|---|---|
| 100 | +0,0% | +0,0% | +12,1% | +12,7% | −12,3% | +24,9% | +24,7% |
| 204 | +0,0% | +0,0% | +17,1% | +17,0% | −5,8% | +7,5% | +7,5% |
| 301 | −0,1% | −0,8% | +14,0% | +13,9% | −1,8% | −5,3% | −5,3% |
| 401 | −0,3% | −0,1% | +9,7% | +9,9% | −0,8% | −12,6% | −11,8% |
| 502 | −0,3% | −0,5% | +2,6% | +2,8% | −3,0% | −13,6% | −13,3% |
| 600 | −0,3% | −0,9% | −0,7% | −0,8% | −4,8% | −13,4% | −13,2% |
| 703 | −0,2% | −0,8% | −4,2% | −4,6% | −8,4% | −12,5% | −12,7% |
| 797 | −0,1% | −0,4% | −8,6% | −8,7% | −9,7% | −17,6% | −18,0% |
| 1004 | −0,1% | −0,3% | −21,8% | −21,6% | −4,1% | −34,7% | −34,7% |
| 2004 | −0,2% | −0,5% | −6,4% | −6,4% | −0,6% | −29,3% | −29,2% |
| 4015 | −0,3% | −0,7% | −0,9% | −1,2% | −0,9% | −22,8% | −22,8% |
| 10000 | −0,1% | −0,8% | −0,3% | −1,0% | −0,7% | −0,3% | −0,5% |

| | Dove la luce non sale più di oltre il 2% |
|---|---|
| a, b (acceso, picco 1000) | 2000; a 1000 mancano ancora il 2,0% e il 2,1%, quindi al limite |
| d (acceso, picco 1000, Xbox a 400) | 1000 |
| e (spento, picco 1000) | 2000 (tra 1000 e 2000 sale del 5,5%) |
| c, g (acceso, picco altissimo) | 4000 |
| f, h (spento, picco altissimo) | sale fino a 10000 |

**INFO, Game HDR spento contro acceso (e / a):** più scuro fino al 12,3% a 100 nits e al 9,7% a 800. Il massimo resta uguale entro l'1%.

**Limiti**

*   **Kodi non è un gioco.** Mostra come reagisce la TV, non quali metadati manda un gioco. Un gioco può usare la calibrazione dell'Xbox anche se Kodi non lo fa.
*   Il segnale HDMI non è stato letto. Kodi manda il picco 10000 volte troppo grande; i file `5k` lo compensano. Che alla TV arrivi proprio 1000 è NON VERIFICATO; per il 6 e il 9 si può dire solo "picco altissimo".
*   Finestra al 10% su nero, local dimming Basso, questa TV. Con zone più grandi o scene vere può essere diverso.
*   Nessun gradino tra 1000 e 2000 nits.
*   Una cattura per caso, tranne a e b. a e b sono vicine nel tempo; d, fatta circa 20 minuti dopo, torna entro lo 0,9%.
*   Impostazioni dichiarate dall'autore, senza foto. Si giudica il verde. Nessun colorimetro: i nits sono nominali o STIMATI, i rapporti sono MISURATI.

### Luminosità 30 contro 25 in Gioco SDR (2026-12-26) — PASS, scelta 30

Regola dell'ADR 0049, scritta prima. Video 12 HEVC, Xbox con VLC, Contrasto 40, Colore 21, ombre 0, BT.1886 −1, guadagno R−1 V−1 B0, local dimming Basso (dichiarati dall'autore). Tutto MISURATO.

| | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% | Media |
|---|---|---|---|---|---|---|---|---|---|
| Luminosità 25 | 2,179 | 2,228 | 2,208 | 2,219 | 2,235 | 2,200 | 2,199 | 2,169 | **2,190** |
| Luminosità 30 | 2,226 | 2,249 | 2,221 | 2,230 | 2,244 | 2,207 | 2,203 | 2,170 | **2,194** |
| Differenza | +0,047 | +0,021 | +0,013 | +0,011 | +0,009 | +0,007 | +0,004 | +0,001 | +0,004 |

| Regola, scritta prima | Risultato | Limite | Esito |
|---|---|---|---|
| Riferimento: media a 25 contro il 23 dicembre (2,202) | −0,012 | 0,02 | **PASS**, al terzo tentativo |
| Tutti gli 8 grigi vicini a 2,2, a 30 | il più lontano 0,049 (80%) | 0,10 | **PASS** |
| Media a 30 contro 25 | +0,004 | 0,02 | **PASS** |
| Grigio al 90% distinto dal bianco | 79,0% della sua luce | 90% | **PASS** |

*   **Luce del bianco: +21,2%** a 30. Nero / bianco 0,016% in tutte e due.
*   **Tre tentativi per la 25,** raddrizzando il telefono ogni volta: media 2,169, 2,180, 2,190; differenza tra i quadranti 0,100, 0,084, 0,035 (il 23 dicembre 0,030). Le prime due erano fuori limite. Tra la 25 valida e la 30 il telefono è rimasto fermo.
*   Game HDR era spento nelle prime due; nelle ultime due non è stato confermato.
*   **Bianco:** da 25 a 30, R/G e B/G cambiano al massimo dello 0,28% sui grigi e dello 0,63% sul bianco pieno (MISURATO; il consigliere dell'autore, sugli stessi RAW: 0,25% e 0,6%).
*   **Colore a Luminosità 30:** non verificato quella volta; controllato il 2026-12-27, vedi in fondo. Una cattura per valore.
*   **Scelta dell'autore (2026-12-26): 30.** Film resta a 25.

### HDR10+ in Film HDR, dalla USB (2026-12-27) — la curva cambia, HDR10+ è più vicino alla PQ

Regole dell'ADR 0051, scritte prima. Due video con immagini identiche: A solo HDR10 (mastering 4000, MaxCLL 2004, MaxFALL 201), B uguale più HDR10+ con le statistiche vere di ogni gradino. TV accesa da più di 30 minuti (autore). Film, Contrasto 50, Luminosità 50, Colore 25, Dettaglio ombre 0, Tinta 0, ST.2084 0, local dimming Basso; menu uguale con A e con B (autore). Script `hdr10plus_film.py`.

| Regola, scritta prima | Risultato | Limite | Esito |
|---|---|---|---|
| Inclinazione, video 12 in Film SDR | quadranti da 2,350 a 2,388: 0,037 | 0,04 | **PASS**, al terzo tentativo (prima 0,046 e 0,055) |
| A prima e dopo, da 50 nits in su | al massimo −0,3% | 2% | **PASS** |
| B contro la media delle due A, da 50 a 1000 nits | fino a **+60,4%**, a 1000 nits | 4% | **CAMBIA** |
| Errore di forma dalla PQ, da 50 a 1000 nits | A **20,9%**, B **4,3%** | 2 punti | **B, HDR10+, è più vicino** |
| La TV mostra HDR10+ con B? | sì (autore) | | |

Luce divisa per il gradino a 203 della stessa cattura (MISURATA); nelle ultime due colonne la luce assoluta:

| Gradino (nits nominali) | PQ esatta | A prima | B | A dopo | A dopo / A prima | B / media delle A |
|---|---|---|---|---|---|---|
| 10 | 0,049 | 0,063 | 0,057 | 0,063 | +0,4% | −0,4% |
| 20 | 0,099 | 0,118 | 0,108 | 0,119 | +0,4% | −0,2% |
| 50 | 0,246 | 0,281 | 0,257 | 0,281 | +0,2% | +0,2% |
| 100 | 0,490 | 0,528 | 0,496 | 0,528 | +0,0% | +2,7% |
| 204 | 1,000 | 1,000 | 1,000 | 1,000 | +0,1% | +9,4% |
| 401 | 1,971 | 1,726 | 1,918 | 1,724 | −0,0% | +21,6% |
| 600 | 2,947 | 2,290 | 2,814 | 2,285 | −0,1% | +34,6% |
| 703 | 3,451 | 2,551 | 3,253 | 2,547 | −0,1% | +39,6% |
| 797 | 3,914 | 2,742 | 3,667 | 2,735 | −0,1% | +46,5% |
| 904 | 4,439 | 2,922 | 4,116 | 2,913 | −0,2% | +54,3% |
| 1004 | 4,930 | 3,052 | 4,473 | 3,046 | −0,1% | +60,4% |
| 1103 | 5,417 | 3,192 | 4,469 | 3,181 | −0,2% | +53,4% |
| 1200 | 5,890 | 3,270 | 4,469 | 3,257 | −0,3% | +49,8% |
| 1346 | 6,608 | 3,415 | 4,465 | 3,403 | −0,2% | +43,3% |
| 1495 | 7,337 | 3,518 | 4,462 | 3,503 | −0,3% | +39,0% |
| 2004 | 9,836 | 3,745 | 4,462 | 3,728 | −0,3% | +30,6% |

*   **Con HDR10 semplice** la luce sale piano fino a 2000 nits, e dai 400 in su sta molto sotto la PQ. **Con HDR10+** segue la PQ da vicino e si ferma a 1000 nits: da lì in su i gradini hanno la stessa luce.
*   Il gradino a 203 di B è più luminoso del 9,4% di quello di A: le colonne divise per il 203 non mostrano questa differenza, l'ultima sì.
*   Nella posa da 8,33 ms, la più breve, nessun pixel è saturo (al massimo 578 su 1023): il tetto di B non viene dal telefono.

**Limiti**

*   **I metadati sono nostri, non quelli di un film,** e senza una curva già pronta (ADR 0051, sezione 4). Con un film vero può essere diverso: NON VERIFICATO.
*   A dichiara un mastering di 4000 nits. In Gioco HDR la curva dipende da quel picco (ADR 0048): con un video da 1000 nits il distacco può essere più piccolo. NON VERIFICATO.
*   Si vede che la curva cambia, non quale valore dell'HDR10+ conta.
*   Sopra i 1000 nits B dà a tutti i gradini la stessa luce: i dettagli lì non si distinguono. La regola giudica solo da 50 a 1000.
*   Finestra al 10% su nero, local dimming Basso, questa TV. Una cattura sola di B. Si giudica il verde. I nits sono nominali.

### Picco in Gioco HDR, fase 2, serie su nero (2026-12-27) — vince 1000, manca la verifica su grigio

Regole dell'ADR 0050, scritte prima. Kodi sull'Xbox, finestra al 10% su nero. Game HDR acceso, Xbox 0 / 1000 / 1000, Contrasto 50, Luminosità 50, Colore 25, ST.2084 0, ombre 0, guadagno 0, local dimming Basso, Caldo2, Spazio colore Auto (dichiarati dall'autore). Telefono mai toccato dopo la prova HDR10+ dello stesso giorno (autore). Script `picco_fase2.py`.

| Regola, scritta prima | Risultato | Limite | Esito |
|---|---|---|---|
| Inclinazione, video 12 in Gioco SDR a Luminosità 30 | quadranti da 2,154 a 2,183: 0,029 | 0,04 | **PASS** |
| 1000 all'inizio e alla fine, da 50 nits in su | al massimo −0,6%, a 703 nits | 2% | **PASS** |
| Errore più basso, da 50 al picco | **1000**, 4,1%; pari 800 e 600 | 2 punti | **1000** |
| Confronto alla pari, da 50 a 600 | 1000 a 4,4%, il migliore è 2000 con 3,8% | 2 punti | **PASS** |
| Verifica su grigio, 1000 e 800 | non fatta: l'autore si è fermato qui | 2 punti | **MANCA** |

Errori MISURATI; luce massima divisa per il gradino a 203 della prima cattura a 1000:

| Picco dichiarato | Errore da 50 al picco | Errore da 50 a 600 | INFO, da 50 a 1000 | Luce massima | Si ferma a (nits) |
|---|---|---|---|---|---|
| 600 | 4,5% | 4,5% | 4,2% | 4,83 | 1004 |
| 800 | 4,3% | 4,5% | 4,1% | 4,83 | 1103 |
| **1000** | 4,1% | 4,4% | 4,1% | 4,83 | 1004 |
| 1200 | 6,7% | 4,5% | 4,6% | 4,82 | 1103 |
| 1500 | 12,8% | 4,4% | 7,3% | 4,82 | 1200 |
| 2000 | 19,0% | 3,8% | 11,2% | 4,81 | 1495 |
| 1000 fine | 4,2% | 4,5% | 4,2% | 4,83 | 1004 |

Luce assoluta, con il gradino a 203 della prima cattura a 1000 = 1 (MISURATA):

| Gradino | PQ esatta | 600 | 800 | 1000 | 1200 | 1500 | 2000 | 1000 fine | Fine / inizio |
|---|---|---|---|---|---|---|---|---|---|
| 10 | 0,049 | 0,046 | 0,046 | 0,046 | 0,046 | 0,046 | 0,046 | 0,046 | +0,5% |
| 20 | 0,099 | 0,091 | 0,091 | 0,091 | 0,091 | 0,091 | 0,091 | 0,091 | −0,0% |
| 50 | 0,246 | 0,234 | 0,235 | 0,234 | 0,234 | 0,234 | 0,234 | 0,234 | −0,2% |
| 100 | 0,490 | 0,471 | 0,470 | 0,469 | 0,470 | 0,470 | 0,471 | 0,470 | +0,1% |
| 204 | 1,000 | 1,002 | 1,002 | 1,000 | 1,003 | 1,003 | 0,995 | 1,000 | +0,0% |
| 401 | 1,971 | 2,128 | 2,125 | 2,121 | 2,121 | 2,115 | 1,953 | 2,125 | +0,2% |
| 600 | 2,947 | 2,940 | 2,944 | 2,940 | 2,914 | 2,863 | 2,642 | 2,937 | −0,1% |
| 703 | 3,451 | 3,301 | 3,318 | 3,316 | 3,301 | 3,175 | 2,845 | 3,296 | −0,6% |
| 797 | 3,914 | 3,677 | 3,687 | 3,683 | 3,662 | 3,426 | 3,061 | 3,669 | −0,4% |
| 904 | 4,439 | 4,185 | 4,177 | 4,178 | 4,107 | 3,809 | 3,373 | 4,183 | +0,1% |
| 1004 | 4,930 | 4,742 | 4,732 | 4,746 | 4,548 | 4,174 | 3,639 | 4,747 | +0,0% |
| 1103 | 5,417 | 4,823 | 4,820 | 4,834 | 4,810 | 4,534 | 3,926 | 4,825 | −0,2% |
| 1200 | 5,890 | 4,811 | 4,827 | 4,826 | 4,809 | 4,755 | 4,182 | 4,813 | −0,3% |
| 1346 | 6,608 | 4,814 | 4,825 | 4,819 | 4,816 | 4,816 | 4,547 | 4,816 | −0,1% |
| 1495 | 7,337 | 4,823 | 4,812 | 4,804 | 4,821 | 4,820 | 4,748 | 4,817 | +0,3% |
| 2004 | 9,836 | 4,831 | 4,812 | 4,815 | 4,815 | 4,812 | 4,815 | 4,825 | +0,2% |

Scarto dalla PQ, con la scala migliore di ogni cattura; tra parentesi i gradini che non contano per quel picco:

| Gradino | 600 | 800 | 1000 | 1200 | 1500 | 2000 | 1000 fine |
|---|---|---|---|---|---|---|---|
| 10 | (−6,2%) | (−5,1%) | (−4,7%) | (−2,1%) | (+5,9%) | (+19,2%) | (−4,1%) |
| 20 | (−7,0%) | (−5,8%) | (−5,3%) | (−2,3%) | (+5,5%) | (+18,1%) | (−5,2%) |
| 50 | −4,6% | −3,2% | −2,5% | +0,3% | +8,6% | +21,1% | −2,6% |
| 100 | −3,8% | −2,6% | −2,0% | +1,4% | +9,3% | +22,6% | −1,7% |
| 204 | +0,5% | +1,8% | +2,5% | +6,1% | +14,4% | +27,1% | +2,6% |
| 401 | +8,3% | +9,6% | +10,3% | +13,9% | +22,4% | +26,6% | +10,6% |
| 600 | +0,1% | +1,6% | +2,3% | +4,6% | +10,9% | +14,5% | +2,3% |
| 703 | (−4,0%) | −2,3% | −1,5% | +1,2% | +4,9% | +5,3% | −2,0% |
| 797 | (−5,8%) | −4,2% | −3,5% | −1,0% | −0,2% | −0,2% | −3,8% |
| 904 | (−5,4%) | (−4,4%) | −3,5% | −2,1% | −2,1% | −3,0% | −3,3% |
| 1004 | (−3,5%) | (−2,4%) | −1,3% | −2,4% | −3,4% | −5,7% | −1,2% |
| 1103 | (−10,7%) | (−9,5%) | (−8,5%) | −6,0% | −4,5% | −7,5% | (−8,6%) |
| 1200 | (−18,1%) | (−16,7%) | (−16,0%) | −13,6% | −7,9% | −9,3% | (−16,2%) |
| 1346 | (−26,9%) | (−25,8%) | (−25,2%) | (−22,9%) | −16,9% | −12,1% | (−25,2%) |
| 1495 | (−34,0%) | (−33,3%) | (−32,9%) | (−30,5%) | −25,0% | −17,4% | (−32,6%) |
| 2004 | (−50,7%) | (−50,3%) | (−49,8%) | (−48,2%) | (−44,2%) | −37,5% | (−49,7%) |

*   **600, 800 e 1000 danno la stessa curva** entro lo 0,5% da 50 nits in su, meno di quanto si spostano i due 1000 (0,6%). Tra i tre la scelta non si vede. L'ordine nella classifica viene soprattutto da quanti gradini conta ogni picco.
*   **Dal 1200 in su** la TV comprime prima: a 1000 nits la luce è più bassa del 4,2% (1200), del 12,1% (1500) e del 23,3% (2000).
*   **La luce massima è la stessa per tutti,** entro lo 0,4%: il picco dichiarato cambia dove ci si arriva, non quanto.
*   Dove "si ferma" tra 1000 e 1100 è al limite del 2% (ADR 0048): 1004 per 600 e 1000, 1103 per 800, con curve uguali.
*   Nella posa più breve nessun pixel è saturo (al massimo 600 su 1023).

**Limiti:** quelli dell'ADR 0050, sezione 4. In particolare i picchi si giudicano su gradini diversi, e **Kodi non è un gioco**: che 1000 sia il valore giusto per la calibrazione dell'Xbox è NON VERIFICATO. Le immagini sono identiche: quale video era aperto lo dice solo il nome letto dall'autore. Si giudica il verde, i nits sono nominali.

### Gioco HDR: verifica su grigio, Colore, local dimming Alto e ST.2084 (2026-12-27) — picco 1000 confermato; Alto con ST −2 "candidato", INFO

Regole negli ADR 0050 e 0052. Kodi, picco 1000, finestra al 10%, impostazioni della serie su nero, telefono mai toccato (autore). "Basso" è local dimming Basso a ST.2084 0. Script `picco_fase2.py` e `picco_alto.py`. Rapporti MISURATI, nits nominali.

| Prova | Risultato | Esito |
|---|---|---|
| Verifica su grigio, 1000 contro 800 | 12,36% e 12,38% | **PASS**, picco 1000 confermato |
| Colore 25 contro 26, in Basso | somma 0,999 e 1,028; errore dei dodici colori 0,076 e 0,085 | **resta 25** |
| Ritorno a Basso dopo Alto | al massimo −0,8% (limite 2%) | **PASS** |
| Alto contro Basso, ST 0 | nero 10,01% contro 4,16%; grigio 13,22% contro 12,28% (da 50 a 904 nits) | **INFO, nessun verdetto:** su grigio in Alto i gradini da 1000 in su sono saturi per il telefono |
| Alto con ST −2 contro Basso | nero 3,22% contro 4,16%; grigio 5,61% contro 12,28% (da 50 a 904 nits) | **candidato, INFO:** decide l'autore dopo la prova a occhio |
| Contrasto 43 contro 50, Alto, ST −2, su grigio | 10,10% contro 5,61% | **resta 50** |
| Colore 25 in Alto con ST −2 | somma 0,988 (da 0,97 a 1,03), errore dei dodici colori 0,046 | INFO |

**1000 su nero,** errore da 50 a 1000 nits; luce con il gradino a 203 di Basso = 1; scarto dalla PQ in %, con la scala migliore:

| Cattura | Errore | Luce max | Si ferma a | Distinti >1000 |
| --- | --- | --- | --- | --- |
| Basso | 4,16% | 1,00 | 1004 | 0 su 5 |
| Ritorno | 4,10% | 1,00 | 1103 | 1 su 5 |
| Alto ST 0 | 10,01% | 1,50 | 1103 | 1 su 5 |
| Alto ST −2 | 3,22% | 1,49 | 1103 | 1 su 5 |

| Nits | PQ | Basso | Ritorno | Alto ST 0 | Alto ST −2 |
| --- | --- | --- | --- | --- | --- |
| 10 | 0,049 | 0,046 | 0,046 | 0,089 | 0,062 |
| 20 | 0,099 | 0,091 | 0,092 | 0,173 | 0,118 |
| 50 | 0,246 | 0,234 | 0,235 | 0,437 | 0,325 |
| 100 | 0,490 | 0,470 | 0,471 | 0,833 | 0,668 |
| 204 | 1,000 | 1,000 | 1,002 | 1,622 | 1,389 |
| 401 | 1,971 | 2,124 | 2,122 | 3,076 | 2,802 |
| 600 | 2,947 | 2,936 | 2,932 | 4,208 | 4,095 |
| 703 | 3,451 | 3,295 | 3,306 | 4,660 | 4,516 |
| 797 | 3,914 | 3,668 | 3,680 | 5,201 | 5,067 |
| 904 | 4,439 | 4,182 | 4,173 | 6,077 | 5,956 |
| 1004 | 4,930 | 4,746 | 4,707 | 7,045 | 6,964 |
| 1103 | 5,417 | 4,824 | 4,793 | 7,251 | 7,193 |
| 1200 | 5,890 | 4,812 | 4,796 | 7,216 | 7,173 |
| 1346 | 6,608 | 4,814 | 4,809 | 7,208 | 7,179 |
| 1495 | 7,337 | 4,815 | 4,799 | 7,223 | 7,195 |
| 2004 | 9,836 | 4,824 | 4,798 | 7,232 | 7,184 |

| Nits | Basso | Ritorno | Alto ST 0 | Alto ST −2 |
| --- | --- | --- | --- | --- |
| 10 | −4,1 | −3,5 | +20,4 | −8,4 |
| 20 | −5,2 | −4,4 | +17,1 | −11,6 |
| 50 | −2,6 | −2,2 | +18,3 | −2,9 |
| 100 | −1,7 | −1,5 | +13,3 | +0,2 |
| 204 | +2,6 | +2,8 | +8,2 | +2,2 |
| 401 | +10,6 | +10,5 | +4,1 | +4,6 |
| 600 | +2,3 | +2,1 | −4,8 | +2,2 |
| 703 | −2,0 | −1,7 | −9,9 | −3,7 |
| 797 | −3,8 | −3,6 | −11,4 | −4,8 |
| 904 | −3,3 | −3,6 | −8,7 | −1,3 |
| 1004 | −1,2 | −2,0 | −4,7 | +3,9 |
| 1103 | −8,6 | −9,2 | −10,7 | −2,3 |
| 1200 | −16,2 | −16,5 | −18,3 | −10,4 |
| 1346 | −25,2 | −25,3 | −27,2 | −20,1 |
| 1495 | −32,6 | −32,9 | −34,3 | −27,9 |
| 2004 | −49,7 | −50,0 | −51,0 | −46,3 |

**1000 su grigio,** errore e scala da 50 a 904 nits, gli stessi gradini per tutti ("Basso 800" è il picco 800):

| Cattura | Errore | Luce max | Si ferma a | Distinti >1000 |
| --- | --- | --- | --- | --- |
| Basso | 12,28% | 1,00 | 1004 | 0 su 5 |
| Basso 800 | 12,44% | 1,00 | 1004 | 0 su 5 |
| Alto ST 0 | 13,22% | almeno 1,38 | non si sa | 0, 5 saturi |
| Alto ST −2 | 5,61% | almeno 1,36 | non si sa | 0, 5 saturi |
| ST−2, Contrasto 43 | 10,10% | almeno 1,46 | non si sa | 4, 1 saturi |

| Nits | PQ | Basso | Basso 800 | Alto ST 0 | Alto ST −2 | ST−2, Contrasto 43 |
| --- | --- | --- | --- | --- | --- | --- |
| 10 | 0,049 | 0,075 | 0,075 | 0,119 | 0,084 | 0,068 |
| 20 | 0,099 | 0,137 | 0,137 | 0,216 | 0,158 | 0,127 |
| 50 | 0,246 | 0,306 | 0,307 | 0,483 | 0,379 | 0,294 |
| 100 | 0,490 | 0,538 | 0,539 | 0,848 | 0,702 | 0,532 |
| 204 | 1,000 | 1,000 | 1,001 | 1,559 | 1,356 | 1,006 |
| 401 | 1,971 | 1,835 | 1,845 | 2,850 | 2,625 | 1,854 |
| 600 | 2,947 | 2,647 | 2,659 | 4,116 | 3,906 | 2,696 |
| 703 | 3,451 | 3,048 | 3,044 | 4,697 | 4,509 | 3,123 |
| 797 | 3,914 | 3,388 | 3,371 | 5,220 | 5,085 | 3,502 |
| 904 | 4,439 | 3,812 | 3,800 | 5,843 | 5,747 | 3,904 |
| 1004 | 4,930 | 4,142 | 4,144 | satura | satura | 4,308 |
| 1103 | 5,417 | 4,210 | 4,220 | satura | satura | 4,693 |
| 1200 | 5,890 | 4,214 | 4,216 | satura | satura | 5,036 |
| 1346 | 6,608 | 4,221 | 4,208 | satura | satura | 5,610 |
| 1495 | 7,337 | 4,220 | 4,205 | satura | satura | 6,142 |
| 2004 | 9,836 | 4,212 | 4,211 | satura | satura | satura |

| Nits | Basso | Basso 800 | Alto ST 0 | Alto ST −2 | ST−2, Contrasto 43 |
| --- | --- | --- | --- | --- | --- |
| 10 | +57,3 | +57,8 | +60,0 | +24,5 | +41,6 |
| 20 | +44,1 | +44,3 | +46,4 | +18,1 | +32,7 |
| 50 | +28,7 | +29,0 | +30,7 | +13,3 | +22,7 |
| 100 | +13,7 | +13,8 | +15,4 | +5,4 | +11,6 |
| 204 | +3,7 | +3,7 | +4,0 | −0,2 | +3,5 |
| 401 | −3,4 | −3,0 | −3,5 | −2,0 | −3,2 |
| 600 | −6,8 | −6,5 | −6,8 | −2,4 | −5,9 |
| 703 | −8,4 | −8,6 | −9,2 | −3,8 | −6,9 |
| 797 | −10,3 | −10,8 | −11,0 | −4,4 | −8,0 |
| 904 | −10,9 | −11,3 | −12,2 | −4,7 | −9,5 |
| 1004 | −12,9 | −12,9 | satura | satura | −10,1 |
| 1103 | −19,4 | −19,3 | satura | satura | −10,9 |
| 1200 | −25,8 | −25,8 | satura | satura | −12,0 |
| 1346 | −33,8 | −34,0 | satura | satura | −12,7 |
| 1495 | −40,3 | −40,6 | satura | satura | −13,9 |
| 2004 | −55,6 | −55,6 | satura | satura | satura |

**2000 su nero,** INFO:

| Cattura | Errore | Luce max | Si ferma a | Distinti >1000 |
| --- | --- | --- | --- | --- |
| Basso | 11,19% | 1,00 | 1495 | 4 su 5 |
| Alto ST 0 | 19,41% | 1,50 | sale fino a 2004 | 5 su 5 |

| Nits | PQ | Basso | Alto ST 0 |
| --- | --- | --- | --- |
| 10 | 0,049 | 0,046 | 0,089 |
| 20 | 0,099 | 0,092 | 0,173 |
| 50 | 0,246 | 0,235 | 0,437 |
| 100 | 0,490 | 0,473 | 0,833 |
| 204 | 1,000 | 1,000 | 1,600 |
| 401 | 1,971 | 1,962 | 2,866 |
| 600 | 2,947 | 2,654 | 3,852 |
| 703 | 3,451 | 2,858 | 4,112 |
| 797 | 3,914 | 3,075 | 4,352 |
| 904 | 4,439 | 3,389 | 4,721 |
| 1004 | 4,930 | 3,656 | 5,127 |
| 1103 | 5,417 | 3,944 | 5,619 |
| 1200 | 5,890 | 4,202 | 6,061 |
| 1346 | 6,608 | 4,569 | 6,721 |
| 1495 | 7,337 | 4,770 | 7,043 |
| 2004 | 9,836 | 4,837 | 7,232 |

| Nits | Basso | Alto ST 0 |
| --- | --- | --- |
| 10 | +7,0 | +35,3 |
| 20 | +6,1 | +31,5 |
| 50 | +8,8 | +32,8 |
| 100 | +10,1 | +27,3 |
| 204 | +14,2 | +19,9 |
| 401 | +13,7 | +9,0 |
| 600 | +2,8 | −2,0 |
| 703 | −5,5 | −10,7 |
| 797 | −10,3 | −16,7 |
| 904 | −12,9 | −20,3 |
| 1004 | −15,3 | −22,1 |
| 1103 | −16,9 | −22,3 |
| 1200 | −18,6 | −22,9 |
| 1346 | −21,1 | −23,8 |
| 1495 | −25,8 | −28,1 |
| 2004 | −43,9 | −44,9 |

**Toni scuri e medi,** luce assoluta contro Basso, in ordine nero 1000, grigio 1000, nero 2000:

| Cattura | 10 | 20 | 50 | 100 | 203 |
| --- | --- | --- | --- | --- | --- |
| Ritorno | +0,7% | +0,9% | +0,5% | +0,3% | +0,2% |
| Alto ST 0 | +93,2% | +90,0% | +86,9% | +77,5% | +62,2% |
| Alto ST −2 | +33,4% | +30,1% | +39,1% | +42,3% | +38,9% |

| Cattura | 10 | 20 | 50 | 100 | 203 |
| --- | --- | --- | --- | --- | --- |
| Basso 800 | +0,4% | +0,2% | +0,3% | +0,2% | +0,1% |
| Alto ST 0 | +58,1% | +57,9% | +57,8% | +57,7% | +55,9% |
| Alto ST −2 | +11,5% | +15,4% | +24,0% | +30,6% | +35,6% |
| ST−2, Contrasto 43 | −9,3% | −7,2% | −3,9% | −1,1% | +0,6% |

| Cattura | 10 | 20 | 50 | 100 | 203 |
| --- | --- | --- | --- | --- | --- |
| Alto ST 0 | +92,5% | +88,8% | +86,0% | +76,0% | +60,0% |

**Limiti**

*   Le regole per il grigio a ST −2, per il "candidato" e per il Contrasto 43 sono state scritte **dopo** aver visto ST −2 su nero: è INFO, non una conferma indipendente.
*   **Aloni e dettagli piccoli nelle ombre non si misurano** con una finestra al 10%. Su nero, con ST −2, i gradini a 10 e 20 nits sono sotto la PQ dell'8% e del 12%.
*   Una cattura per caso in Alto; il ritorno controlla solo il nero. ST diverso da 0 in Basso non è stato provato.
*   Kodi non è un gioco. Colore coerente con il bianco della TV, non giusto in assoluto. Impostazioni e nome dei video li dice l'autore.
*   **Nessun valore di riferimento cambia:** Gioco HDR resta in Basso con ST 0 finché l'autore non decide.

### Film HDR dalla USB: Alto e ST.2084, HDR10 e HDR10+ (2026-12-27) — Alto con ST 0 "candidato" per tutti e due

Regole nell'ADR 0051, sezione 6. Contrasto 50, Luminosità 50, Colore 25, telefono mai toccato (autore). "Basso" è local dimming Basso a ST.2084 0; per l'HDR10+ su nero è la cattura `b` della stessa sera. Script `film_hdr.py`. Rapporti MISURATI, nits nominali. Errore di forma da 50 a 1000 nits; tutti i gradini si leggono.

| Prova | Risultato | Esito |
|---|---|---|
| Ritorno a Basso, `B-hdr10plus` | al massimo −0,8% (limite 2%) | **PASS** |
| **HDR10**, Alto ST 0 contro Basso | nero 1,36% contro 4,84%; grigio 7,00% contro 8,06% | **candidato**, decide l'autore |
| **HDR10+**, Alto ST 0 contro Basso | nero 1,27% contro 4,31%; grigio 6,32% contro 8,16% | **candidato**, decide l'autore |
| HDR10, Alto ST −2 contro Basso | grigio 6,13% contro 8,06% (1,9 punti, serve oltre 2); nero **non misurato validamente**, 8,9% solo indicativo | non dimostrato migliore |
| HDR10+, Alto ST −2, su nero | 8,88% contro 4,31% | chiuso |
| Film contro Gioco, stessa impostazione | forma diversa fino a +37,9%, errore fino a 8,7 punti | INFO, **mai simili** |

**HDR10 su nero (usb-nero-1000)**

| Cattura | Errore | Luce max | Si ferma a | Distinti >1000 |
| --- | --- | --- | --- | --- |
| Basso | 4,84% | 1,00 | 1004 | 0 su 5 |
| Alto ST 0 | 1,36% | 1,49 | 1004 | 0 su 5 |

Luce, con il gradino a 203 di Basso = 1:

| Nits | PQ | Basso | Alto ST 0 |
| --- | --- | --- | --- |
| 10 | 0,049 | 0,058 | 0,071 |
| 20 | 0,099 | 0,109 | 0,133 |
| 50 | 0,246 | 0,258 | 0,345 |
| 100 | 0,490 | 0,496 | 0,679 |
| 204 | 1,000 | 1,000 | 1,391 |
| 401 | 1,971 | 1,910 | 2,716 |
| 600 | 2,947 | 2,795 | 4,058 |
| 703 | 3,451 | 3,220 | 4,725 |
| 797 | 3,914 | 3,635 | 5,349 |
| 904 | 4,439 | 4,072 | 5,999 |
| 1004 | 4,930 | 4,422 | 6,584 |
| 1103 | 5,417 | 4,422 | 6,587 |
| 1200 | 5,890 | 4,422 | 6,574 |
| 1346 | 6,608 | 4,418 | 6,576 |
| 1495 | 7,337 | 4,417 | 6,561 |
| 2004 | 9,836 | 4,418 | 6,558 |

Scarto dalla PQ in %, con la scala migliore da 50 a 1000 nits:

| Nits | Basso | Alto ST 0 |
| --- | --- | --- |
| 10 | +22,4 | +4,2 |
| 20 | +15,2 | −1,5 |
| 50 | +9,2 | +1,9 |
| 100 | +5,3 | +0,9 |
| 204 | +4,1 | +1,3 |
| 401 | +0,9 | +0,4 |
| 600 | −1,3 | +0,3 |
| 703 | −2,8 | −0,2 |
| 797 | −3,3 | −0,4 |
| 904 | −4,5 | −1,5 |
| 1004 | −6,6 | −2,7 |
| 1103 | −15,0 | −11,4 |
| 1200 | −21,8 | −18,7 |
| 1346 | −30,4 | −27,5 |
| 1495 | −37,3 | −34,8 |
| 2004 | −53,2 | −51,4 |

Luce assoluta contro Basso:

| Cattura | 10 | 20 | 50 | 100 | 203 |
| --- | --- | --- | --- | --- | --- |
| Alto ST 0 | +21,6% | +22,1% | +33,4% | +36,9% | +39,1% |

**HDR10 su grigio (usb-grigio-1000)**

| Cattura | Errore | Luce max | Si ferma a | Distinti >1000 |
| --- | --- | --- | --- | --- |
| Basso | 8,06% | 1,00 | 1004 | 0 su 5 |
| Alto ST 0 | 7,00% | 1,55 | 1004 | 0 su 5 |
| Alto ST −2 | 6,13% | 1,55 | 1004 | 0 su 5 |

Luce, con il gradino a 203 di Basso = 1:

| Nits | PQ | Basso | Alto ST 0 | Alto ST −2 |
| --- | --- | --- | --- | --- |
| 10 | 0,049 | 0,050 | 0,109 | 0,076 |
| 20 | 0,099 | 0,097 | 0,227 | 0,163 |
| 50 | 0,246 | 0,252 | 0,547 | 0,422 |
| 100 | 0,490 | 0,496 | 1,002 | 0,813 |
| 204 | 1,000 | 1,000 | 1,741 | 1,481 |
| 401 | 1,971 | 2,440 | 3,791 | 3,481 |
| 600 | 2,947 | 3,559 | 5,545 | 5,257 |
| 703 | 3,451 | 4,135 | 6,448 | 6,221 |
| 797 | 3,914 | 4,669 | 7,200 | 7,066 |
| 904 | 4,439 | 5,213 | 8,053 | 7,969 |
| 1004 | 4,930 | 5,709 | 8,836 | 8,863 |
| 1103 | 5,417 | 5,710 | 8,838 | 8,864 |
| 1200 | 5,890 | 5,709 | 8,834 | 8,858 |
| 1346 | 6,608 | 5,705 | 8,831 | 8,836 |
| 1495 | 7,337 | 5,699 | 8,830 | 8,837 |
| 2004 | 9,836 | 5,702 | 8,821 | 8,826 |

Scarto dalla PQ in %, con la scala migliore da 50 a 1000 nits:

| Nits | Basso | Alto ST 0 | Alto ST −2 |
| --- | --- | --- | --- |
| 10 | −9,8 | +16,6 | −11,0 |
| 20 | −12,8 | +21,4 | −4,3 |
| 50 | −9,4 | +17,0 | −1,0 |
| 100 | −10,6 | +7,6 | −4,2 |
| 204 | −11,5 | −8,3 | −14,4 |
| 401 | +9,6 | +1,4 | +2,1 |
| 600 | +6,9 | −0,8 | +3,1 |
| 703 | +6,0 | −1,5 | +4,2 |
| 797 | +5,5 | −3,1 | +4,3 |
| 904 | +3,9 | −4,4 | +3,7 |
| 1004 | +2,5 | −5,5 | +3,9 |
| 1103 | −6,7 | −14,0 | −5,4 |
| 1200 | −14,2 | −21,0 | −13,1 |
| 1346 | −23,6 | −29,6 | −22,7 |
| 1495 | −31,3 | −36,6 | −30,4 |
| 2004 | −48,7 | −52,7 | −48,2 |

Luce assoluta contro Basso:

| Cattura | 10 | 20 | 50 | 100 | 203 |
| --- | --- | --- | --- | --- | --- |
| Alto ST 0 | +117,1% | +133,7% | +116,9% | +102,1% | +74,1% |
| Alto ST −2 | +51,0% | +68,0% | +67,4% | +64,1% | +48,1% |

**HDR10+ su nero (B-hdr10plus)**

| Cattura | Errore | Luce max | Si ferma a | Distinti >1000 |
| --- | --- | --- | --- | --- |
| Basso | 4,31% | 1,00 | 1004 | 0 su 5 |
| Ritorno | 4,86% | 0,99 | 1004 | 0 su 5 |
| Alto ST 0 | 1,27% | 1,49 | 1004 | 0 su 5 |
| Alto ST −2 | 8,88% | 1,48 | 1004 | 0 su 5 |

Luce, con il gradino a 203 di Basso = 1:

| Nits | PQ | Basso | Ritorno | Alto ST 0 | Alto ST −2 |
| --- | --- | --- | --- | --- | --- |
| 10 | 0,049 | 0,057 | 0,058 | 0,071 | 0,048 |
| 20 | 0,099 | 0,108 | 0,109 | 0,134 | 0,093 |
| 50 | 0,246 | 0,257 | 0,259 | 0,348 | 0,257 |
| 100 | 0,490 | 0,496 | 0,498 | 0,685 | 0,545 |
| 204 | 1,000 | 1,000 | 1,003 | 1,402 | 1,196 |
| 401 | 1,971 | 1,918 | 1,916 | 2,740 | 2,489 |
| 600 | 2,947 | 2,814 | 2,799 | 4,091 | 3,879 |
| 703 | 3,451 | 3,253 | 3,228 | 4,759 | 4,578 |
| 797 | 3,914 | 3,667 | 3,644 | 5,400 | 5,266 |
| 904 | 4,439 | 4,116 | 4,082 | 6,065 | 5,988 |
| 1004 | 4,930 | 4,473 | 4,435 | 6,651 | 6,628 |
| 1103 | 5,417 | 4,469 | 4,435 | 6,655 | 6,633 |
| 1200 | 5,890 | 4,469 | 4,432 | 6,646 | 6,623 |
| 1346 | 6,608 | 4,465 | 4,430 | 6,645 | 6,617 |
| 1495 | 7,337 | 4,462 | 4,430 | 6,639 | 6,607 |
| 2004 | 9,836 | 4,462 | 4,427 | 6,634 | 6,610 |

Scarto dalla PQ in %, con la scala migliore da 50 a 1000 nits:

| Nits | Basso | Ritorno | Alto ST 0 | Alto ST −2 |
| --- | --- | --- | --- | --- |
| 10 | +19,5 | +22,4 | +3,8 | −22,6 |
| 20 | +13,7 | +15,3 | −1,4 | −24,6 |
| 50 | +8,2 | +9,3 | +1,9 | −16,5 |
| 100 | +4,6 | +5,4 | +0,8 | −11,1 |
| 204 | +3,6 | +4,1 | +1,3 | −4,4 |
| 401 | +0,8 | +0,9 | +0,4 | +1,0 |
| 600 | −1,1 | −1,4 | +0,3 | +5,3 |
| 703 | −2,4 | −2,9 | −0,4 | +6,1 |
| 797 | −3,0 | −3,3 | −0,4 | +7,6 |
| 904 | −4,0 | −4,5 | −1,3 | +7,9 |
| 1004 | −6,0 | −6,6 | −2,5 | +7,5 |
| 1103 | −14,5 | −15,0 | −11,3 | −2,1 |
| 1200 | −21,4 | −21,9 | −18,5 | −10,1 |
| 1346 | −30,0 | −30,4 | −27,4 | −19,9 |
| 1495 | −37,0 | −37,3 | −34,6 | −28,0 |
| 2004 | −53,0 | −53,3 | −51,3 | −46,3 |

Luce assoluta contro Basso:

| Cattura | 10 | 20 | 50 | 100 | 203 |
| --- | --- | --- | --- | --- | --- |
| Ritorno | +2,2% | +1,2% | +0,7% | +0,4% | +0,3% |
| Alto ST 0 | +24,6% | +24,4% | +35,0% | +38,2% | +40,2% |
| Alto ST −2 | −16,1% | −14,1% | −0,1% | +10,0% | +19,6% |

**HDR10+ su grigio (usb-grigio-hdr10plus)**

| Cattura | Errore | Luce max | Si ferma a | Distinti >1000 |
| --- | --- | --- | --- | --- |
| Basso | 8,16% | 1,00 | 1004 | 0 su 5 |
| Alto ST 0 | 6,32% | 1,55 | 1004 | 0 su 5 |

Luce, con il gradino a 203 di Basso = 1:

| Nits | PQ | Basso | Alto ST 0 |
| --- | --- | --- | --- |
| 10 | 0,049 | 0,050 | 0,087 |
| 20 | 0,099 | 0,097 | 0,165 |
| 50 | 0,246 | 0,252 | 0,415 |
| 100 | 0,490 | 0,495 | 0,802 |
| 204 | 1,000 | 1,000 | 1,591 |
| 401 | 1,971 | 2,442 | 3,771 |
| 600 | 2,947 | 3,566 | 5,545 |
| 703 | 3,451 | 4,141 | 6,482 |
| 797 | 3,914 | 4,679 | 7,224 |
| 904 | 4,439 | 5,225 | 8,081 |
| 1004 | 4,930 | 5,721 | 8,875 |
| 1103 | 5,417 | 5,725 | 8,870 |
| 1200 | 5,890 | 5,720 | 8,866 |
| 1346 | 6,608 | 5,716 | 8,867 |
| 1495 | 7,337 | 5,711 | 8,858 |
| 2004 | 9,836 | 5,711 | 8,855 |

Scarto dalla PQ in %, con la scala migliore da 50 a 1000 nits:

| Nits | Basso | Alto ST 0 |
| --- | --- | --- |
| 10 | −10,3 | −0,6 |
| 20 | −13,1 | −6,0 |
| 50 | −9,6 | −5,3 |
| 100 | −10,7 | −8,2 |
| 204 | −11,6 | −10,6 |
| 401 | +9,5 | +7,5 |
| 600 | +7,0 | +5,7 |
| 703 | +6,1 | +5,5 |
| 797 | +5,7 | +3,7 |
| 904 | +4,1 | +2,3 |
| 1004 | +2,6 | +1,1 |
| 1103 | −6,6 | −8,0 |
| 1200 | −14,1 | −15,4 |
| 1346 | −23,5 | −24,6 |
| 1495 | −31,2 | −32,2 |
| 2004 | −48,7 | −49,4 |

Luce assoluta contro Basso:

| Cattura | 10 | 20 | 50 | 100 | 203 |
| --- | --- | --- | --- | --- | --- |
| Alto ST 0 | +74,3% | +70,1% | +64,9% | +61,9% | +59,1% |

**Film accanto a Gioco,** HDR10 con picco 1000 (Gioco da Kodi, Film dalla USB). "Forma" è il gradino diviso per il 203; 50, 203 e 1000 sono la luce assoluta di Film contro Gioco. Su grigio in Alto, in Gioco il gradino a 1004 nits è saturo: confronto da 50 a 904.

| Caso | Film | Gioco | Forma, scarto max | 50 | 203 | 1000 | Simile |
| --- | --- | --- | --- | --- | --- | --- | --- |
| nero, Basso | 4,84% | 4,16% | +10,5% a 50 | +15% | +4% | −3% | no |
| nero, Alto ST 0 | 1,36% | 10,01% | +20,0% a 797 | −18% | −11% | −3% | no |
| grigio, Basso | 8,06% | 12,36% | +37,9% a 1004 | −43% | −31% | −5% | no |
| grigio, Alto ST 0 | 7,11% | 13,22% | +23,5% a 797 | −22% | −23% | satura | no |
| grigio, Alto ST −2 | 6,34% | 5,61% | +27,2% a 797 | −23% | −24% | satura | no |

**Il gradino a 203 su grigio.** In Film esce sotto la PQ dell'8–14%. In Basso non è solo il 203: da 10 a 203 nits la luce su grigio è del 22–32% più bassa che su nero, da 401 in su è uguale. In Gioco, su grigio, i toni scuri salgono. In Film HDR10 in Alto il 203 si assesta in circa 3 secondi (3–4% dopo un gradino scuro), ma con HDR10+ e in Basso non si muove e il calo c'è lo stesso: **l'adattamento nel tempo non lo spiega. Causa NON VERIFICATA.** Ipotesi dell'autore, NON VERIFICATE: Film usa un'elaborazione diversa da Gioco; il suo local dimming è più lento.

**Limiti**

*   Metadati nostri, non di un film. **Aloni e dettagli piccoli nelle ombre non misurati.**
*   Le regole sono cambiate durante la sera, dopo aver visto parte dei dati (ADR 0051, sezione 6): sono state scritte prima delle catture successive, ma non sono previsioni.
*   HDR10 dichiara 1000 nits e HDR10+ 4000: la differenza non è solo l'HDR10+. Con mastering 4000 e solo HDR10 l'errore in Basso era 20,9%, con mastering 1000 è 4,84%.
*   Una cattura per caso. Il ritorno controlla solo l'HDR10+ su nero in Basso; lì la scritta HDR10+ sulla TV non è stata riferita.
*   **Nessun valore di riferimento cambia:** Film HDR resta in Basso con ST 0 finché l'autore non decide.

### Film HDR da Kodi, Alto con ST 0 (2026-12-27) — INFO, diverso da Gioco anche con lo stesso ingresso

Regola nell'ADR 0051, sezione 7, scritta prima. Una cattura, `f2-nero-1000-nits.mp4`, Kodi su Xbox. Ogni gradino è diviso per il 203; rapporti MISURATI, nits nominali.

| Alto, ST 0, 1000 su nero | Film, Kodi | Film, USB | Gioco, Kodi |
| --- | --- | --- | --- |
| Errore da 50 a 1000 nits | 4,27% | 1,36% | 10,01% |
| Scarto massimo di Film da Kodi | — | −7,6% a 797 | +10,9% a 797 |

Luce assoluta di Film da Kodi:

| Contro | 50 | 100 | 203 | 401 | 600 | 703 | 797 | 904 | 1004 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Film, USB | +0,3% | −0,6% | −1,6% | −0,6% | −4,1% | −8,5% | −9,0% | −6,3% | −2,2% |
| Gioco, Kodi | −17,8% | −15,9% | −12,4% | −8,9% | −3,9% | −3,7% | −2,8% | −3,9% | −5,1% |

*   **Film resta diverso da Gioco** con lo stesso file e lo stesso ingresso.
*   **Il calo tra 600 e 900 nits rispetto alla USB ha causa NON VERIFICATA:** ingresso, lettore e metadati cambiano insieme.
*   **ST.2084, STIMATO:** circa 2,7% a ST −1 e 6,8% a ST −2, applicando l'effetto di ST −2 misurato in Film. ST −2 non conviene nemmeno da Kodi.
*   **Limite:** da Kodi il Basso non è misurato. Film in Alto con ST 0 resta "candidato" dalla USB; sull'Xbox non si sa se è meglio di Basso.

### Colore 21 a Luminosità 30 in Gioco SDR (2026-12-27) — vale anche a 30, con scostamento dalla regola

Regola ed esito nell'ADR 0049. `0-saturazione-sdr.mp4`, Xbox con VLC. Una cattura a Luminosità 30 contro `gioco-21` del 2026-12-23, a 25. MISURATO.

| | Valore | Limite |
| --- | --- | --- |
| E sui dodici colori | 0,0061 | 0,010 |
| Patch peggiore (INFO) | giallo 50%, 0,0093 | — |
| Bianco R/G, B/G | −0,13%, +0,38% | 1% |
| Somma dei primari / bianco, R / G / B (INFO) | 1,024 / 1,016 / 1,074 (a 25: 1,017 / 1,010 / 1,069) | — |

**Scostamento, scelta dell'autore:** una cattura invece di tre, confronto con un'altra sera (telefono rimontato), ripetibilità di questa sera non misurata. Dice "uguale a 25 entro il limite", quindi "vicino a Film"; non "colore giusto".

### Gioco HDR in Basso: ST.2084 a 0 o a −1? (2026-12-28) — il verdetto è −1

**L'autore usa −2,** scostamento deciso dopo aver visto questi dati e definitivo solo dopo la prova a occhio (ADR 0053, sezione 7). Qui sotto c'è il verdetto delle regole.

Regole, previsioni e modifiche della sera nell'ADR 0053. **TV accesa da almeno 5 ore, dichiarato dall'autore.** Firmware 2310 e Kodi a 60 Hz con 24 Hz disattivati, confermati dall'autore. Telefono fermo dall'inclinazione alla fine: **0,019** al quarto tentativo (limite 0,04), dopo 0,050, 0,070 e 0,087. Catture in circa due ore. Rapporti MISURATI, nits nominali.

Scarto dalla PQ in %, con la scala migliore da 50 a 1000 nits:

| | nero, 0 | nero, −1 | grigio, 0 | grigio, −1 | **5 nits, 0** | **5 nits, −1** | 5 nits, 0, ritorno |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | −5,3 | −18,1 | +45,3 | +25,2 | +42,7 | +24,0 | +43,1 |
| 20 | −6,1 | −16,6 | +35,6 | +21,0 | +32,9 | +19,9 | +33,3 |
| 50 | −3,3 | −12,7 | +23,4 | +12,9 | +23,0 | +12,7 | +23,4 |
| 100 | −2,4 | −8,9 | +14,0 | +8,0 | +14,2 | +7,7 | +14,3 |
| 204 | +1,5 | −1,7 | +5,7 | +2,8 | +5,8 | +2,6 | +5,9 |
| 401 | +10,6 | +10,7 | −0,6 | +0,2 | +0,1 | +0,4 | +0,4 |
| 600 | +3,1 | +5,8 | −3,8 | −2,1 | −4,0 | −1,4 | −3,9 |
| 703 | −0,7 | +2,9 | −6,0 | −2,9 | −5,7 | −2,8 | −5,9 |
| 797 | −2,7 | +0,8 | −7,5 | −4,7 | −7,5 | −4,8 | −7,9 |
| 904 | −3,1 | +1,7 | −9,2 | −5,7 | −9,9 | −6,0 | −10,1 |
| 1004 | −2,2 | +3,4 | −11,0 | −6,9 | −11,0 | −7,0 | −10,9 |
| 1103 (INFO) | −9,5 | −4,4 | −17,7 | −14,1 | −17,9 | −13,9 | −17,8 |
| 1200 (INFO) | −16,6 | −12,2 | −24,2 | −20,9 | −24,5 | −20,7 | −24,5 |
| 1346 (INFO) | −25,6 | −21,7 | −32,5 | −29,4 | −32,6 | −29,4 | −32,8 |
| 1495 (INFO) | −33,1 | −29,4 | −39,3 | −36,4 | −39,2 | −36,6 | −39,4 |
| 2004 (INFO) | −50,2 | −47,3 | −54,8 | −52,7 | −54,7 | −52,8 | −54,8 |
| **Errore da 50 a 1000** | **4,13%** | **6,92%** | **10,47%** | **6,11%** | **10,51%** | **6,05%** | **10,65%** |
| Ombre, media a 10, 20 e 50 | −4,9% | −15,8% | +34,8% | +19,7% | +32,9% | +18,9% | +33,3% |
| Luce a 203 nits, DN/s | 10605 | 9719 | 12374 | 11440 | 12288 | 11369 | 12284 |
| — contro ST 0 | — | −8,4% | — | −7,6% | — | −7,5% | −0,0% |
| Luce massima, DN/s | 51369 | 51215 | 52275 | 51945 | 51774 | 51722 | 51661 |
| — contro ST 0 | — | −0,3% | — | −0,6% | — | −0,1% | −0,2% |
| Gradini distinti oltre 1000 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |

| Regola | Valore | Esito |
| --- | --- | --- |
| Ritorno a ST 0 entro il 2% su tutti i gradini | al massimo 0,5%, a 797 nits | **PASS**, la serata vale |
| a) su 5 nits ombre a ST 0 oltre +15% | +32,9%, lontano dalla fascia "al limite" | sì |
| b) su 5 nits errore a −1 più basso di almeno 2 punti | 4,5 punti | sì |
| Su nero a −1, 10 e 20 nits non oltre il 20% sotto la PQ | −18,1% e −16,6% | sì, **per 1,9 punti** |
| −2 batte −1 su 5 nits di almeno 2 punti | 4,0 punti | sì |
| Su nero a −2 non oltre il 20% sotto la PQ | −28,7% e −26,6% | **no** |
| Con ombre +1, su nero a −2, entro il −20% | −20,0% e −21,3% | **no**, scartato |
| **ST.2084** | | **−1** |

Le altre catture:

| | nero, −2 | grigio, −2 | 5 nits, −2 | nero, −2, ombre +1 | nero, −2, Contrasto 43 | **Alto**, nero, −2, Contrasto 43 |
| --- | --- | --- | --- | --- | --- | --- |
| 10 | −28,7 | +9,5 | +9,1 | −20,0 | −20,6 | +3,3 |
| 20 | −26,6 | +7,0 | +6,9 | −21,3 | −18,7 | +0,3 |
| 50 | −20,2 | +3,9 | +3,9 | −18,2 | −15,7 | +3,2 |
| 100 | −14,3 | +2,5 | +2,5 | −12,6 | −14,0 | +3,1 |
| 204 | −4,3 | +0,6 | +0,7 | −4,5 | −4,7 | +3,4 |
| 401 | +8,9 | +0,1 | +0,2 | +8,3 | +2,2 | +1,9 |
| 600 | +9,7 | +0,5 | +0,4 | +8,8 | +10,0 | +2,1 |
| 703 | +6,1 | −0,6 | −0,9 | +5,0 | +10,1 | +0,7 |
| 797 | +5,5 | −1,7 | −1,6 | +4,5 | +8,8 | +0,2 |
| 904 | +5,8 | −2,1 | −2,2 | +5,2 | +5,0 | −4,9 |
| 1004 | +8,1 | −3,1 | −2,8 | +7,6 | +2,3 | −8,9 |
| 1103 (INFO) | +0,4 | −10,1 | −10,3 | −0,7 | +1,0 | −11,4 |
| 1200 (INFO) | −7,6 | −17,3 | −17,6 | −8,9 | −0,2 | −11,5 |
| 1346 (INFO) | −17,7 | −26,4 | −26,6 | −18,8 | +0,2 | −8,9 |
| 1495 (INFO) | −26,1 | −33,9 | −33,8 | −26,8 | +1,4 | −6,4 |
| 2004 (INFO) | −45,0 | −50,7 | −50,5 | −45,3 | −20,4 | −25,0 |
| **Errore da 50 a 1000** | **10,96%** | **2,06%** | **2,03%** | **9,79%** | **9,59%** | **4,08%** |
| Ombre, media a 10, 20 e 50 | −25,2% | +6,8% | +6,6% | −19,8% | −18,3% | +2,3% |
| Luce a 203 nits, DN/s | 8999 | 10700 | 10666 | 9051 | 6232 | 10673 |
| — contro ST 0 | −15,1% | −13,5% | −13,2% | −14,7% | −41,2% | — |
| Luce massima, DN/s | 51170 | 51824 | 51499 | 50983 | 51210 | 76124 |
| — contro ST 0 | −0,4% | −0,9% | −0,5% | −0,8% | −0,3% | — |
| Gradini distinti oltre 1000 | 1 | 0 | 0 | 0 | 5 | 5 |

*   **−1 non è meglio ovunque.** Su 5 nits e su grigio la curva è più vicina alla PQ; su nero è più lontana (6,92% contro 4,13%) e le ombre sono più scure.
*   **Contrasto 43 in Basso su nero (INFO):** a 10 e 20 nits come previsto (forma di ST −1, entro 2,5 punti); tra 100 e 800 nits no. Contro ST −2 a Contrasto 50: luce a 203 nits −30,7% (prevista −25%), massima uguale. Distingue tutti e 5 i gradini sopra i 1000 nits, contro 0 di ST −1.
*   **Contrasto 43 in Alto su nero (INFO):** alla domanda "i gradini sopra i 1000 nits restano distinti anche su nero?" la risposta è **sì, 5 su 5, nessuno saturo**, e la luce sale fino all'ultimo gradino. A Contrasto 50, il 27 dicembre, 1 su 5 e si fermava a 1103. Errore 4,08% contro 3,22% (previsto circa 6%). Contro quella sera, solo come indicazione: luce a 203 nits −29,3%, massima −2,4%.

**Previsioni del consigliere, a confronto**

| | Previsto (STIMATO) | MISURATO |
| --- | --- | --- |
| ST −1, errore su nero / grigio | 6% / 8,5% | 6,9% / 6,1% |
| ST −1, 10 nits su nero / grigio | −17% / +40% | −18,1% / +25,2% |
| ST −1, luce a 203 nits | −6% | da −7,5% a −8,4% |
| ST 0 su 5 nits, errore (fiducia bassa) | 5–8% | **10,5%** |
| ST 0 su 5 nits, 10 nits (fiducia bassa) | da 0 a +20% | **+42,7%** |

**Limiti**

*   Una cattura per caso. Il ritorno controlla solo 5 nits a ST 0; il margine di 1,9 punti su nero a −1 è piccolo.
*   5 nits e grigio danno quasi la stessa curva: non sono due conferme indipendenti.
*   A ST 0 su grigio l'errore è 10,5%, il 27 dicembre era 12,4% (10 nits +45% invece di circa +60%); su nero le due sere coincidono. Causa NON VERIFICATA.
*   Le regole su ombre +1 e Contrasto 43 sono arrivate durante la sera, ognuna prima della sua cattura (ADR 0053, sezioni 3d–3g).
*   L'attesa di 2 minuti dopo i cambi di local dimming è affidata all'autore, non misurata.
*   Aloni e dettagli piccoli nelle ombre non misurati. Kodi non è un gioco.
*   Scartate, in `out/st-basso-scartate`: tre inclinazioni, una mira sul nero, una cattura su grigio con il video mai partito, una a −1 con il video su nero al posto di quello a 5 nits (numeri non guardati).

### Gioco SDR: Dettaglio ombre −1 contro 0 (2026-12-28) — nessun verdetto

Regole e previsioni nell'ADR 0054, scritte prima. Video 12, Xbox con VLC, 40 / 30 / Colore 21, BT.1886 −1, guadagno R−1 V−1 B0, Basso; valori letti dal menu dall'autore. Stessa sera della prova qui sopra. Gamma MISURATA:

| | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% | Massimo − minimo, 20–80% | Bianco, DN/s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ombre 0, min 0 (`inclinazione`) | 2,154 | 2,173 | 2,186 | 2,211 | 2,223 | 2,181 | 2,153 | 2,144 | 0,079 | 24196 |
| ombre −1, min 115 | 2,194 | 2,224 | 2,241 | 2,253 | 2,255 | 2,219 | 2,192 | 2,196 | 0,063 | 24225 |
| ombre 0, min 120 | 2,200 | 2,221 | 2,222 | 2,232 | 2,237 | 2,196 | 2,166 | 2,154 | 0,083 | 24221 |

*   **Ritorno FAIL:** +0,048 all'80%, +0,036 al 70%, +0,021 al 60% (limite 0,02). **Nessun verdetto: Dettaglio ombre resta 0.**
*   **Che cosa è cambiato in due ore: NON VERIFICATO.** Il bianco è uguale entro lo 0,1%; la forma dei quadranti sul bianco si è spostata al massimo dello 0,2%. Può essere la TV o un piccolo spostamento del telefono.
*   **INFO, guardato dopo, non è un verdetto:** le due catture vicine, a 5 minuti, danno 0,020 di miglioramento, dentro la fascia "al limite", e un effetto di +0,042 al 20%, circa +0,02 dal 30 al 70%, quasi zero all'80%.
*   Barra 17 di Black Clipping ancora visibile a ombre −1: a occhio, dichiarato dall'autore.
*   Non tocca il verdetto su ST.2084: quello si confronta con un suo ritorno, PASS allo 0,5%.
*   **Contrasto 43 in Film HDR10+ non eseguito,** per scelta dell'autore (ADR 0051, sezione 8).

### Gioco SDR: Contrasto 45 e 50, Luminosità 35 (2026-12-28) — solo INFO

Regole e previsioni nell'ADR 0055 e in fondo all'ADR 0049, scritte prima. Video 12, Xbox con VLC, Colore 21, ombre 0, BT.1886 −1, guadagno R−1 V−1 B0, Basso, Caldo2 (dichiarati dall'autore). Telefono fermo. Tutto MISURATO; R/G e B/G alla stessa posa.

Gamma:

| Contrasto / Luminosità | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 40 / 30, prima (`ombre0`) | 2,200 | 2,221 | 2,222 | 2,232 | 2,237 | 2,196 | 2,166 | 2,154 |
| 45 / 30 | 2,138 | 2,222 | 2,200 | 2,233 | 2,225 | 2,192 | 2,162 | 2,147 |
| 50 / 30 | 2,257 | 2,200 | 2,212 | 2,222 | 2,224 | 2,192 | 2,166 | 2,139 |
| 40 / 30, ritorno (`contrasto-40`) | 2,181 | 2,211 | 2,221 | 2,232 | 2,235 | 2,192 | 2,162 | 2,152 |
| 40 / **35** | 2,164 | 2,223 | 2,222 | 2,231 | 2,235 | 2,195 | 2,164 | 2,149 |

Bianco, luce e colore. Contrasto contro `ombre0`, Luminosità 35 contro `contrasto-40`:

| Contrasto / Luminosità | Bianco, DN/s | Luce | 100% R/G | 100% B/G | 90% R/G | 90% B/G | 90% / 100% |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 40 / 30, prima | 24221 | — | — | — | — | — | 0,792 |
| 45 / 30 | 26693 | +10,2% | **−2,23%** | +0,03% | −0,10% | +0,17% | 0,797 |
| 50 / 30 | 29398 | +21,4% | **−7,18%** | +0,37% | +0,10% | +0,47% | 0,787 |
| 40 / 30, ritorno | 24211 | −0,04% | −0,13% | +0,13% | −0,13% | +0,12% | 0,794 |
| 40 / **35** | 28590 | **+18,1%** | −0,14% | −0,06% | −0,26% | −0,23% | 0,795 |

R/G / B/G degli altri grigi, in %:

| Contrasto / Luminosità | 80% | 70% | 60% | 50% | 40% | 30% | 20% |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 45 / 30 | 0,00 / −0,31 | +0,08 / −0,24 | −0,05 / +0,33 | +0,24 / −0,20 | +0,79 / −0,32 | −0,48 / +0,43 | −0,24 / +0,10 |
| 50 / 30 | +0,38 / +0,09 | +0,29 / −0,30 | −0,05 / +0,44 | +0,27 / −0,19 | +0,73 / −0,35 | −0,45 / +0,43 | −1,25 / +1,67 |
| 40 / 30, ritorno | −0,13 / +0,11 | −0,12 / +0,09 | −0,13 / +0,07 | −0,12 / +0,07 | −0,10 / +0,04 | −0,08 / +0,03 | −0,12 / +0,12 |
| 40 / **35** | +0,30 / +0,25 | +0,10 / +0,11 | −0,07 / −0,02 | −0,22 / −0,12 | +0,21 / +0,20 | −0,22 / +0,13 | −0,20 / −0,11 |

*   **Ritorno a 40 PASS:** colore entro 0,13% (limite 0,5%), luce −0,04% (limite 2%).
*   **Contrasto 45 e 50: dominante blu-verde** (limite 1%), solo sul bianco pieno. Bianco non schiacciato (limite 2 punti). **Resta 40.**
*   **Luminosità 35 va bene secondo la regola:** media della gamma da 2,173 a 2,172 (limite 0,02), bianco entro 0,14% (limite 1%), nessun saturo. Nero / bianco 0,022% in tutte e due. **Scelta dell'autore (2026-12-28): il riferimento resta 30;** 35 è un valore per il giorno.
*   **Local dimming:** resta Basso in Gioco HDR e in Film HDR. L'autore ha guardato Alto a occhio: perde dettaglio nelle piccole luci (dichiarato, non misurato). I "candidato" del 2026-12-27 sono chiusi.
*   Nessun livello saturo in nessuna cattura (al massimo 0,26 del fondo scala alla posa più breve).
*   **Limiti:** una cattura per valore; nessun ritorno a Luminosità 30 dopo la 35; Colore 21 a 35 NON VERIFICATO.

### Film SDR: Contrasto 40 e 49, e 40 con Luminosità 30 (2026-12-29) — solo INFO

Regole e previsioni nell'ADR 0056, scritte prima; la cattura a Luminosità 30 è stata chiesta dall'autore dopo aver visto le prime tre. Video 12 HEVC, Xbox con VLC, Colore 25, ombre 0, BT.1886 0, guadagno e offset 0, Basso, Caldo2; TV accesa da 5 ore (tutto dichiarato dall'autore). Telefono fermo. Tutto MISURATO; R/G e B/G alla stessa posa. Righe: Contrasto / Luminosità, nell'ordine delle catture.

| Gamma | Media | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 45 / 25 | 2,362 | 2,292 | 2,342 | 2,349 | 2,364 | 2,375 | 2,375 | 2,379 | 2,347 |
| 40 / 25 | 2,366 | 2,302 | 2,334 | 2,368 | 2,371 | 2,384 | 2,373 | 2,384 | 2,350 |
| 49 / 25 | 2,363 | 2,356 | 2,354 | 2,350 | 2,368 | 2,380 | 2,376 | 2,376 | 2,347 |
| 40 / **30** | 2,369 | 2,330 | 2,349 | 2,379 | 2,379 | 2,393 | 2,379 | 2,386 | 2,351 |
| 45 / 25, ritorno | 2,359 | 2,291 | 2,338 | 2,347 | 2,361 | 2,372 | 2,373 | 2,376 | 2,343 |

| Bianco | DN/s | Luce | 100% R/G | 100% B/G | 90% R/G | 90% B/G | Bianco contro il 90% nella cattura, R/G / B/G | 90% / 100% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 45 / 25 | 21913 | — | — | — | — | — | −0,14% / +0,01% | 0,785 |
| 40 / 25 | 19721 | −10,0% | +0,08% | −0,15% | −0,99% | −0,04% | +0,54% / −0,37% | 0,784 |
| 49 / 25 | 23750 | +8,4% | −3,78% | +0,58% | +0,21% | +0,26% | −3,84% / +0,53% | 0,779 |
| 40 / **30** | 23837 | +8,8% | −0,09% | −0,22% | −0,54% | +0,33% | +0,60% / −0,36% | 0,781 |
| 45 / 25, ritorno | 21892 | −0,1% | −0,05% | +0,12% | −0,07% | +0,12% | −0,13% / −0,00% | 0,785 |

R/G / B/G degli altri grigi contro 45 / 25, in %:

| | 80% | 70% | 60% | 50% | 40% | 30% | 20% |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 40 / 25 | −0,17 / −0,05 | +0,18 / −0,23 | −0,26 / +0,40 | −0,09 / −0,37 | +0,30 / −0,01 | +0,43 / −0,09 | −0,19 / −0,20 |
| 49 / 25 | +0,29 / +0,43 | −0,07 / +0,34 | −0,33 / +0,14 | +0,10 / +0,31 | +0,01 / +0,10 | +0,83 / −0,01 | −0,37 / +0,30 |
| 40 / **30** | +0,10 / +0,22 | +0,23 / −0,15 | −0,33 / +0,40 | +0,34 / +0,07 | +0,31 / +0,26 | +0,09 / −0,04 | −0,22 / −0,06 |
| 45 / 25, ritorno | −0,06 / +0,12 | −0,05 / +0,11 | −0,06 / +0,11 | −0,05 / +0,10 | −0,05 / +0,09 | −0,04 / +0,11 | −0,10 / +0,12 |

*   **Ritorno PASS:** colore entro 0,12% (limite 0,5%), luce −0,1% (limite 2%).
*   **49: dominante blu-verde** sul bianco pieno (limite 1%), luce +8,4%.
*   **40: nessuna dominante,** luce −10,0%. Il 90% è a −0,99% in R/G, a un soffio dal limite.
*   **40 con Luminosità 30: nessuna dominante,** luce +8,8% su 45 / 25 e +20,9% su 40 / 25: come Contrasto 49, col bianco pulito.
*   **A 45 il bianco è pulito:** contro il 90% R/G −0,14%. Il 23 e il 27 dicembre era −0,54% e −0,59% (`calibrazione-sdr/gamma-film`, `hdr10plus-film/inclinazione`): tra giorni si sposta di circa mezzo punto.
*   **La gamma media non cambia:** al massimo 0,007. Bianco mai schiacciato (limite 2 punti), nessun saturo, nero / bianco 0,017% in tutte e cinque.
*   **Limiti:** una cattura per valore; Colore 25 a Luminosità 30 in Film NON VERIFICATO.
*   **Scelta dell'autore (2026-12-29): Film SDR a 40 / 30 / Colore 25,** il resto invariato (ADR 0056). A questi valori la somma dei colori e i dodici colori sono NON VERIFICATI: sono misurati a 45 / 25.
*   Scartata, in `out/film-sdr-contrasto-scartate`: una `film-40` con il video partito prima della cattura (preambolo non letto).

### Gioco HDR in Alto: ST.2084 −3 contro −2, e −3 con Contrasto 43 (2026-12-30) — nessun verdetto

Regole e previsioni nell'ADR 0061, scritte prima. Catture in circa 50 minuti, tutte buone alla prima. TV accesa da più di 30 minuti (autore), menu riletto da lui prima di ogni cattura, telefono fermo dall'inclinazione: **0,032** (limite 0,04). Rapporti MISURATI, nits nominali. "C" è il Contrasto.

**Ritorno FAIL: +2,4% a 10 nits,** limite 2%. Gli altri nove gradini leggibili stanno entro l'1,4%. **Quindi nessun verdetto:** i numeri qui sotto sono solo INFO.

Scarto dalla PQ in %, **5 nits,** scala migliore sui gradini leggibili in tutte e quattro, da 50 a 904 nits:

| Gradino | −2, C 50 | −3, C 50 | −3, C 43 | −2, C 50, ritorno |
|---|---|---|---|---|
| 10 (INFO) | +22,1 | +9,7 | +22,9 | +25,5 |
| 20 (INFO) | +16,8 | +6,9 | +19,6 | +18,9 |
| 50 | +13,1 | +6,5 | +15,2 | +14,1 |
| 100 | +5,5 | +1,0 | +8,1 | +6,1 |
| 204 | −0,1 | −2,0 | +2,1 | +0,3 |
| 401 | −2,4 | −2,3 | −1,5 | −2,7 |
| 600 | −2,7 | −1,3 | −3,5 | −3,5 |
| 703 | −3,4 | −0,9 | −5,4 | −4,2 |
| 797 | −4,0 | −0,3 | −6,1 | −4,1 |
| 904 | −4,7 | −0,3 | −6,7 | −4,4 |
| 1004 (INFO) | satura | satura | −6,9 | satura |
| 1103 (INFO) | satura | satura | −7,1 | satura |
| 1200 (INFO) | satura | satura | −6,7 | satura |
| 1346 (INFO) | satura | satura | −6,4 | satura |
| 1495 (INFO) | satura | satura | −8,4 | satura |
| 2004 (INFO) | satura | satura | satura | satura |

Scarto dalla PQ in %, **nero,** scala migliore da 50 a 1004 nits:

| Gradino | −2, C 50 | −3, C 50 | −3, C 43 |
|---|---|---|---|
| 10 (INFO) | −8,6 | −20,2 | −11,0 |
| 20 (INFO) | −11,7 | −20,5 | −11,3 |
| 50 | −2,9 | −10,3 | −7,5 |
| 100 | +0,3 | −5,7 | −2,5 |
| 204 | +2,1 | −1,2 | +1,1 |
| 401 | +4,5 | +4,5 | +2,0 |
| 600 | +2,7 | +5,2 | +4,6 |
| 703 | −3,3 | −0,4 | +3,2 |
| 797 | −4,8 | −1,6 | +2,9 |
| 904 | −1,8 | +2,6 | +0,6 |
| 1004 | +3,7 | +8,3 | −3,8 |
| 1103 (INFO) | −1,9 | +1,9 | −6,3 |
| 1200 (INFO) | −9,9 | −6,3 | −7,3 |
| 1346 (INFO) | −19,9 | −16,2 | −4,1 |
| 1495 (INFO) | −28,1 | −24,6 | −1,2 |
| 2004 (INFO) | −46,4 | −44,0 | −20,1 |

| | 5 nits: −2 | −3 | −3, C 43 | −2, ritorno | nero: −2 | −3 | −3, C 43 |
|---|---|---|---|---|---|---|---|
| Errore | 5,53% | 2,57% | 7,06% | 5,96% | 3,19% | 5,51% | 3,77% |
| Luce a 203 nits (DN/s) | 16933 | 15813 | 11543 | 16928 | 14794 | 13654 | 9707 |
| contro −2, C 50 | — | −6,6% | −31,8% | 0,0% | — | −7,7% | −34,4% |
| Luce massima (DN/s) | almeno 71687 | almeno 71479 | almeno 75994 | almeno 71657 | 76932 | 76537 | 75506 |
| contro −2, C 50 | — | non si sa | non si sa | non si sa | — | −0,5% | −1,9% |
| Distinti oltre 1000 nits | non si sa | non si sa | 4 su 5 | non si sa | 1 su 5 | 1 su 5 | 5 su 5 |
| Saturi oltre 1000 nits | 5 su 5 | 5 su 5 | 1 su 5 | 5 su 5 | 0 | 0 | 0 |

*   **Che cosa è cambiato nel ritorno:** nei gradini scuri c'è una luce in più quasi costante, circa 25 DN/s, che pesa a 10 nits e sparisce in alto. Non è la stanza: il nero iniziale è uguale in tutte le catture (entro 0,2 DN/s). Dentro il gradino la luce è ferma e i quattro quadranti salgono insieme. L'ipotesi è la retroilluminazione in Alto, NON VERIFICATA. Nessun gesto da correggere, quindi non si rifà.
*   **Come sarebbero uscite le altre regole, INFO, non è un verdetto:** "−3 migliore di −2" NO, perché su nero 10 e 20 nits sono a −20,2% e −20,5%, appena oltre il limite; "−3 con Contrasto 43 interessante" SÌ (5 nits +1,53 punti, nero −11,0% e −11,3%, 5 gradini su 5). Usando il ritorno al posto della prima cattura le risposte sono le stesse.
*   **Contro il 27 dicembre, INFO, telefono in un'altra posizione:** nero a −2 ha la stessa forma, entro 0,5 punti su ogni gradino (errore 3,19% e 3,22%); la luce è più bassa dell'1,4–2,4%.
*   **5 nits e grigio in Alto a −2 si somigliano** (il grigio è del 27 dicembre): errore 5,53% e 5,61%, entro 0,5 punti da 50 nits in su, fino a 2,4 punti a 10 nits.
*   Dati in `out/alto-st-3`, mira in `out/alto-st-3-mira`, tabella dello script in `out/alto-st-3-esito.txt`. Conti: `tools/v0/alto_st3.py`.

### Gioco HDR: sfondo da nero a 5 nits (2026-12-30) — "cresce con lo sfondo" in tutte e quattro, solo INFO

Regole e previsioni nell'ADR 0062. Video `f3-sfondi-1000-nits.mp4` da Kodi, in circa 40 minuti. TV sempre accesa e menu riletto (autore). Mira 0,005 (limite d'aiuto 0,01), telefono fermo. Luce MISURATA in DN/s, nits nominali. **Una cattura rifatta:** la prima versione della quarta era a Contrasto 50 invece che 43. L'ha mostrato la luce, uguale alla terza; l'autore l'ha confermato. È tra le scartate.

| | Nero alla fine / all'inizio, 10 / 50 / 203 nits | Effetto a 10 nits | Quota a 0,01 | 0,1 | 0,5 | 2 nits | Verdetto |
|---|---|---|---|---|---|---|---|
| Basso, −2, Contrasto 50 | +0,4% / +0,3% / +0,3% | **+96,4%** | 4% | 14% | 25% | 53% | CRESCE CON LO SFONDO |
| Alto, −2, Contrasto 50 | +0,0% / +0,1% / +1,3% | **+60,5%** | −23% | 5% | 9% | 9% | CRESCE CON LO SFONDO |
| Alto, −3, Contrasto 50 | −0,1% / +0,1% / +1,5% | **+62,0%** | −22% | 3% | 10% | 9% | CRESCE CON LO SFONDO |
| Alto, −3, Contrasto 43 | −0,1% / +0,1% / +2,4% | **+64,1%** | −18% | 2% | 10% | 10% | CRESCE CON LO SFONDO |

*   **In Basso la luce sale piano piano** con lo sfondo: a 10 nits +4% a 0,01 nits, +14% a 0,1, +24% a 0,5, +51% a 2, +96% a 5.
*   **In Alto il nome della regola descrive male la curva.** Da 0,1 a 2 nits non cambia quasi niente (da +1% a +6%), poi c'è **un salto tra 2 e 5 nits** (circa +60%). A 0,01 nits la luce è addirittura **più bassa** che su nero, dell'11–14%. Il verdetto è "cresce" perché la quota a 0,5 nits è sotto il 50%.
*   **Confronto in Alto, INFO:** ST.2084 e Contrasto **non cambiano l'effetto dello sfondo**: +60,5%, +62,0% e +64,1%, entro 10 punti.
*   **Non è solo luce aggiunta dallo sfondo:** a 5 nits l'aumento in Basso è +326 DN/s a 10 nits, +1174 a 50 e +1842 a 203. Sarebbe uguale nei tre.
*   **Salita contro discesa:** entro lo 0,4% in Basso, entro il 2,4% in Alto.
*   **La TV si adatta piano solo in Alto:** a 10 nits la seconda metà del tratto è più scura della prima dello 0,5–1,7%, tranne che a 5 nits; a 203 nits, subito dopo il blocco a 5, del 2,6–4,2%. In Basso entro lo 0,2%.
*   **Più alto di quanto misurato il 28 dicembre in Basso:** a 5 nits +96% contro +72% a 10 nits, con la stessa luce su nero (338 e 331 DN/s). Causa NON VERIFICATA: il video, il giorno e la posizione del telefono sono diversi.
*   **È un indizio, non una prova della causa,** e non dice quale impostazione segue meglio la PQ. Nessun valore cambia.

Blocco per blocco; tre numeri separati da "/" sono 10, 50 e 203 nits di segnale:

**Basso, −2, Contrasto 50**

| Blocco | Sfondo, nits | Luce, DN/s | R − 1, % | In più, DN/s | Quota | Seconda metà / prima, % |
|---|---|---|---|---|---|---|
| 1 | 0,00 | 337 / 1876 / 9149 | −0,2 / −0,2 / −0,2 | −1 / −3 / −15 | −0% | −0,2 / +0,0 / +0,0 |
| 2 | 0,01 | 351 / 1944 / 9425 | +3,9 / +3,5 / +2,9 | +13 / +65 / +261 | 4% | −0,2 / +0,0 / +0,1 |
| 3 | 0,10 | 383 / 2091 / 10027 | +13,4 / +11,3 / +9,4 | +45 / +212 / +863 | 14% | −0,1 / +0,0 / +0,1 |
| 4 | 0,50 | 420 / 2264 / 10738 | +24,3 / +20,5 / +17,2 | +82 / +384 / +1575 | 25% | −0,1 / +0,0 / +0,1 |
| 5 | 2,00 | 511 / 2691 / 10910 | +51,1 / +43,2 / +19,1 | +173 / +811 / +1747 | 53% | −0,1 / +0,0 / +0,1 |
| 6 | 4,99 | 664 / 3053 / 11005 | +96,4 / +62,4 / +20,1 | +326 / +1174 / +1842 | 100% | −0,1 / −0,0 / +0,1 |
| 7 | 2,00 | 511 / 2693 / 10925 | +51,3 / +43,3 / +19,2 | +173 / +814 / +1762 | 53% | −0,2 / +0,0 / +0,0 |
| 8 | 0,50 | 421 / 2268 / 10743 | +24,6 / +20,7 / +17,2 | +83 / +389 / +1579 | 26% | −0,1 / +0,0 / +0,2 |
| 9 | 0,10 | 385 / 2096 / 10041 | +13,8 / +11,5 / +9,6 | +47 / +217 / +878 | 14% | −0,2 / −0,0 / +0,1 |
| 10 | 0,01 | 353 / 1949 / 9456 | +4,3 / +3,7 / +3,2 | +14 / +70 / +292 | 4% | −0,2 / +0,0 / +0,1 |
| 11 | 0,00 | 339 / 1882 / 9178 | +0,2 / +0,2 / +0,2 | +1 / +3 / +15 | 0% | −0,2 / −0,0 / +0,0 |

**Alto, −2, Contrasto 50**

| Blocco | Sfondo, nits | Luce, DN/s | R − 1, % | In più, DN/s | Quota | Seconda metà / prima, % |
|---|---|---|---|---|---|---|
| 1 | 0,00 | 661 / 3569 / 15251 | −0,0 / −0,0 / −0,6 | −0 / −1 / −96 | −0% | −1,1 / +0,3 / +0,2 |
| 2 | 0,01 | 568 / 3235 / 13701 | −14,1 / −9,4 / −10,7 | −93 / −335 / −1646 | −23% | −1,7 / +0,2 / +0,1 |
| 3 | 0,10 | 680 / 3892 / 16106 | +2,8 / +9,0 / +4,9 | +19 / +322 / +759 | 5% | −1,2 / +0,1 / +0,1 |
| 4 | 0,50 | 698 / 3878 / 16113 | +5,6 / +8,6 / +5,0 | +37 / +308 / +765 | 9% | −1,4 / +0,1 / +0,1 |
| 5 | 2,00 | 697 / 3908 / 16111 | +5,5 / +9,5 / +5,0 | +36 / +338 / +763 | 9% | −1,2 / +0,1 / +0,1 |
| 6 | 4,99 | 1061 / 4816 / 17324 | +60,5 / +34,9 / +12,9 | +400 / +1246 / +1977 | 100% | −0,1 / −0,0 / +0,1 |
| 7 | 2,00 | 699 / 3911 / 16348 | +5,8 / +9,6 / +6,5 | +38 / +341 / +1001 | 10% | −1,5 / +0,1 / −2,6 |
| 8 | 0,50 | 698 / 3878 / 16106 | +5,6 / +8,6 / +4,9 | +37 / +308 / +758 | 9% | −1,3 / +0,1 / +0,1 |
| 9 | 0,10 | 682 / 3891 / 16076 | +3,1 / +9,0 / +4,7 | +21 / +321 / +728 | 5% | −1,6 / +0,1 / +0,1 |
| 10 | 0,01 | 568 / 3235 / 13718 | −14,1 / −9,4 / −10,6 | −93 / −334 / −1629 | −23% | −1,7 / +0,2 / +0,1 |
| 11 | 0,00 | 661 / 3571 / 15443 | +0,0 / +0,0 / +0,6 | +0 / +1 / +96 | 0% | −1,1 / +0,2 / −1,7 |

**Alto, −3, Contrasto 50**

| Blocco | Sfondo, nits | Luce, DN/s | R − 1, % | In più, DN/s | Quota | Seconda metà / prima, % |
|---|---|---|---|---|---|---|
| 1 | 0,00 | 551 / 3160 / 14124 | +0,0 / −0,0 / −0,8 | +0 / −1 / −109 | 0% | −1,3 / +0,2 / +0,3 |
| 2 | 0,01 | 475 / 2820 / 12765 | −13,7 / −10,8 / −10,3 | −75 / −341 / −1468 | −22% | −1,6 / +0,3 / +0,2 |
| 3 | 0,10 | 560 / 3412 / 14889 | +1,6 / +7,9 / +4,6 | +9 / +250 / +655 | 3% | −1,3 / +0,1 / −0,0 |
| 4 | 0,50 | 584 / 3371 / 14916 | +6,1 / +6,6 / +4,8 | +33 / +209 / +682 | 10% | −1,5 / +0,0 / +0,1 |
| 5 | 2,00 | 583 / 3398 / 14965 | +5,8 / +7,5 / +5,1 | +32 / +237 / +731 | 9% | −1,1 / +0,0 / −0,1 |
| 6 | 4,99 | 892 / 4308 / 16124 | +62,0 / +36,3 / +13,3 | +341 / +1146 / +1891 | 100% | −0,1 / −0,0 / +0,1 |
| 7 | 2,00 | 583 / 3399 / 15155 | +5,9 / +7,5 / +6,5 | +32 / +237 / +921 | 9% | −1,1 / +0,1 / −2,8 |
| 8 | 0,50 | 584 / 3371 / 14921 | +6,0 / +6,6 / +4,8 | +33 / +210 / +687 | 10% | −1,4 / +0,1 / +0,1 |
| 9 | 0,10 | 561 / 3413 / 14868 | +1,9 / +8,0 / +4,5 | +10 / +252 / +634 | 3% | −1,7 / +0,1 / +0,0 |
| 10 | 0,01 | 475 / 2821 / 12766 | −13,8 / −10,8 / −10,3 | −76 / −340 / −1468 | −22% | −1,5 / +0,3 / +0,2 |
| 11 | 0,00 | 551 / 3162 / 14343 | −0,0 / +0,0 / +0,8 | −0 / +1 / +109 | −0% | −1,2 / +0,3 / −1,9 |

**Alto, −3, Contrasto 43**

| Blocco | Sfondo, nits | Luce, DN/s | R − 1, % | In più, DN/s | Quota | Seconda metà / prima, % |
|---|---|---|---|---|---|---|
| 1 | 0,00 | 426 / 2273 / 10056 | +0,1 / −0,1 / −1,2 | +0 / −1 / −119 | 0% | −1,1 / +0,1 / +0,3 |
| 2 | 0,01 | 377 / 1971 / 8900 | −11,3 / −13,3 / −12,5 | −48 / −303 / −1275 | −18% | −0,7 / −0,3 / −0,6 |
| 3 | 0,10 | 430 / 2497 / 10673 | +1,2 / +9,8 / +4,9 | +5 / +223 / +498 | 2% | −1,3 / +0,2 / +0,1 |
| 4 | 0,50 | 451 / 2468 / 10634 | +6,1 / +8,5 / +4,5 | +26 / +194 / +459 | 10% | −1,1 / +0,2 / +0,1 |
| 5 | 2,00 | 451 / 2504 / 10654 | +6,1 / +10,1 / +4,7 | +26 / +230 / +479 | 10% | −1,2 / +0,1 / +0,1 |
| 6 | 4,99 | 698 / 3264 / 11748 | +64,1 / +43,5 / +15,5 | +273 / +990 / +1573 | 100% | −0,1 / +0,0 / +0,2 |
| 7 | 2,00 | 452 / 2504 / 10874 | +6,2 / +10,1 / +6,9 | +26 / +230 / +699 | 10% | −1,2 / +0,1 / −4,2 |
| 8 | 0,50 | 451 / 2469 / 10651 | +6,1 / +8,6 / +4,7 | +26 / +195 / +476 | 10% | −1,2 / +0,0 / +0,1 |
| 9 | 0,10 | 430 / 2498 / 10673 | +1,1 / +9,9 / +4,9 | +5 / +224 / +497 | 2% | −1,2 / +0,2 / +0,1 |
| 10 | 0,01 | 377 / 1971 / 8848 | −11,4 / −13,3 / −13,0 | −49 / −302 / −1327 | −18% | −0,5 / −0,2 / +0,1 |
| 11 | 0,00 | 425 / 2275 / 10294 | −0,1 / +0,1 / +1,2 | −0 / +1 / +119 | −0% | −1,0 / +0,1 / −2,4 |

*   Dati in `out/sfondi`, mira in `out/sfondi-mira`, scartata in `out/sfondi-scartate`, tabella dello script in `out/sfondi-esito.txt`. Conti: `tools/v0/sfondi.py`.

## LG 42LA620S-ZA, video 12 in H.264 dalla USB (2026-12-29)

ADR 0032 (T0–T6) e 0057. TV accesa da almeno 40 minuti (autore), telefono fermo, catture in circa 25 minuti. **Menu scritti dall'autore:** Retroilluminazione 80, Contrasto 80, Luminosità 50, Nitidezza 10, Colore 50, Tinta 0, Caldo 2, **Gamma 2.4**, BT.709, il resto spento. Tutto MISURATO.

| Cattura | Media | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% | Luce del bianco (DN/s) | 90% / bianco | Nero / bianco | Sfarfallio (CV) | Linearità |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `oggi-1` | 2,418 | 2,257 | 2,335 | 2,351 | 2,375 | 2,391 | 2,410 | 2,436 | 2,426 | 13173 | 78,7% | 0,146% | 5,59% | 1,19% |
| `tempi-100` | 2,421 | 2,269 | 2,341 | 2,357 | 2,373 | 2,389 | 2,413 | 2,440 | 2,428 | 13045 | 78,6% | 0,146% | 1,74% | 0,74% |
| `oggi-2` | 2,424 | 2,250 | 2,349 | 2,364 | 2,377 | 2,393 | 2,414 | 2,444 | 2,433 | 12931 | 78,8% | 0,147% | 5,70% | 1,21% |
| `tempi-100-bis` | 2,424 | 2,283 | 2,347 | 2,363 | 2,379 | 2,394 | 2,416 | 2,443 | 2,431 | 12898 | 78,5% | 0,147% | 1,84% | 0,76% |

`arbitro` (letto solo a 50 e 100 ms) non ha il bianco: a 50 ms la media è al 67% del fondo scala, ma troppi pixel superano l'80% e la regola li scarta. Si confronta rispetto al grigio al 90%, come previsto dall'ADR 0032.

| Prova | Esito | Dato |
|---|---|---|
| T0 | **PASS** | tutte le patch riconosciute, in ogni cattura |
| T1 | **PASS** | gamma media 0,006 (limite 0,02), grigio peggiore 1,08% (limite 2%) |
| T2 | **FAIL**, `oggi-1` e `oggi-2` | sfarfallio 5,59% e 5,70% (limite 3%), sempre a 8,33 ms; linearità 1,19% e 1,21%; 8 grigi su 8 |
| T3 | **PASS** | Gamma da 2.4 a 2.2: il grigio che cambia di più si sposta del 26,94% (serve oltre il 2,17%) |
| T4 | **PASS** | rispetto al 90%, 6 grigi: oggi 2,439, 10/40/120 2,439, arbitro 2,438: i tempi non contano |
| T5 | **PASS** | riempimento peggiore 1,17% (limite 3%) |
| T6 | **PASS** | `storta`: riempimento dei bianchi dal 60,5% al 61,3% (serve oltre il 3%) |
| `tempi-100-bis`, INFO | **ripetibile** | contro `tempi-100`: gamma media 0,004 (limite 0,02), grigio peggiore 0,47% (limite 2%) |

*   **Lo sfarfallio non sposta la gamma,** ma fa fallire il controllo. Con 10/40/120 ms resta entro l'1,84%, sotto il limite. Che la retroilluminazione pulsi a 100 Hz è un'ipotesi, NON VERIFICATA.
*   **L'app, com'è oggi, su questa TV non darebbe la gamma.** `core` ha rifatto i conti sulle catture (`gradlew :core:realCaptures`): `oggi-1` e `oggi-2` escono "Sfarfallio troppo forte" (BANDING), perché scarta ogni patch oltre il 3%. Con `tempi-100` e `tempi-100-bis` esce OK, con gli stessi numeri dello script. È una prova sul PC, non sul telefono. Le differenze sono solo numeri che `core` non dà e lo script sì, nelle tre catture che hanno 8,33 ms (la terza è `arbitro`, i cui tempi l'app non usa).
*   La luce del bianco scende di circa l'1–2% tra la prima e le ultime catture. I rapporti non ne risentono: ogni grigio si divide per i bianchi vicini.
*   **Limiti:** una sera, un montaggio, una modalità, solo H.264 da USB.

### Gamma da 2.4 a 2.2, e il prima / dopo del codice dell'app

| Cattura | Media | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% |
|---|---|---|---|---|---|---|---|---|---|
| `oggi-2`, Gamma 2.4 | 2,424 | 2,250 | 2,349 | 2,364 | 2,377 | 2,393 | 2,414 | 2,444 | 2,433 |
| `comando`, Gamma 2.2 | 2,269 | 2,123 | 2,191 | 2,199 | 2,227 | 2,236 | 2,252 | 2,282 | 2,284 |
| `tempi-100-bis`, Gamma 2.4 | 2,424 | 2,283 | 2,347 | 2,363 | 2,379 | 2,394 | 2,416 | 2,443 | 2,431 |
| `comando-100`, Gamma 2.2 | 2,268 | 2,105 | 2,185 | 2,203 | 2,225 | 2,233 | 2,250 | 2,281 | 2,283 |

*   Previsione del consigliere (tra 2,15 e 2,30): giusta.
*   Con `comando` la luce del bianco sale del 2,8%, il 90% va dal 78,8% al 79,9% del bianco.
*   **Codice dell'app sul PC (INFO):** `tempi-100-bis` contro `comando-100` dà un confronto, con gli stessi numeri dello script sugli 8 grigi. La luce del 20% sale del 26,8%, quella del 90% dell'1,9%. Con l'app vera sul telefono: fatto il 2026-12-30, qui sotto.

### App vera sul telefono (2026-12-30) — PASS, cinque punti su cinque

Regole nell'ADR 0057, scritte prima. App 0.9.0-beta sul Find X9, `12-gamma-sdr-h264.mp4` da chiavetta, modalità Cinema (utente), Retroilluminazione 80, Contrasto 80. TV accesa da oltre 2 ore (autore). Menu riletti all'inizio e alla fine dall'autore.

| Punto | Esito | Dato |
|---|---|---|
| 1. Tempi | **PASS** | la prova breve misura il 4,2% di sfarfallio e sceglie 10/40/120, al primo colpo |
| 2. Letture | **PASS** | `prima` e `dopo` accettate, 8 grigi su 8 |
| 3. Numeri | **PASS** | app e script uguali: 25 numeri su 25 in tutte e due |
| 4. Prima / dopo | **PASS** | il confronto compare: da 2,435 a 2,281, scende di **0,154** (tra 0,10 e 0,20) |
| 5. Telefono sul bordo | **PASS** | bordo a metà della zona gialla: "zona non riempita", nessuna gamma. Senza il controllo la media sarebbe 1,184 |

| Misura | Media | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% | Nero / bianco |
|---|---|---|---|---|---|---|---|---|---|---|
| `prima`, Gamma 2.4 | **2,435** | 2,275 | 2,365 | 2,376 | 2,389 | 2,408 | 2,430 | 2,455 | 2,440 | 0,146% |
| `dopo`, Gamma 2.2 | **2,281** | 2,120 | 2,203 | 2,220 | 2,241 | 2,249 | 2,265 | 2,294 | 2,293 | 0,142% |
| `fuori`, Gamma 2.4 | **2,440** | 2,287 | 2,360 | 2,381 | 2,401 | 2,417 | 2,439 | 2,461 | 2,443 | 0,167% |
| `centro-2`, Gamma 2.4 | **2,452** | 2,316 | 2,400 | 2,410 | 2,417 | 2,433 | 2,452 | 2,472 | 2,451 | 0,158% |
| `retro-100`, Gamma 2.4 | **2,459** | 2,354 | 2,418 | 2,409 | 2,428 | 2,444 | 2,460 | 2,478 | 2,457 | 0,159% |

*   App e script sono uguali anche in `fuori`, `centro-2` e `retro-100`: 25 numeri su 25.
*   Previsioni 2,42 e 2,27 ± 0,05: dentro. Il 29 dicembre lo script dava 2,421 e 2,268.
*   CSV esportato dall'app identico a quello interno.

**Prova 2, telefono poco fuori posto: PASS, solo informazione.**

| Misura | Bordo del rettangolo | App | Media contro `prima` | Riempimento peggiore |
|---|---|---|---|---|
| `fuori` | circa 1 mm fuori dalla zona gialla (STIMATO) | accettata | +0,005 (limite 0,03) | 0,97% |
| `dentro` | una striscia sottile dentro la zona | **rifiutata**, "zona non riempita" | — | 8,2% (limite 3%) |

*   Se `dentro` fosse stata accettata, la media sarebbe stata 2,294: 0,141 in meno, con nero / bianco a 1,05%. La previsione "FAIL possibile" non si è avverata.
*   **Limite:** nessuna misura è caduta tra l'1% e il 3% di riempimento, dove la simulazione prevede fino a circa 0,08 di errore accettato (`limiti-del-metodo.md`, punto 3). Quella parte resta NON VERIFICATA.

**Extra, solo INFO.**

*   **Rimettere il telefono al centro** sposta la media di +0,017 (`centro-2` contro `prima`), più al 90% (+0,041) che al 20% (+0,011).
*   **Sfarfallio e Retroilluminazione,** con la prova breve:

| Retroilluminazione | Sfarfallio con i tempi di partenza | Tempi scelti |
|---|---|---|
| 100 | 1,5% | 8,33 / 33,3 / 133 |
| 80, a inizio serata | 4,2% | 10 / 40 / 120 |
| 80, alla fine | 4,0% | 10 / 40 / 120 |
| 60 | 6,0% | 10 / 40 / 120 |

*   **A 100 l'app usa l'altra scala e la gamma è quasi la stessa:** 2,459 contro 2,452 di `centro-2`, telefono nello stesso punto. Il bianco è più luminoso del 21%.
*   Lo sfarfallio è quello che resta nelle foto con i tempi di partenza, non quello che vede l'occhio.
*   Una prova dei tempi a 100 fermata prima di partire: davanti al telefono c'era un menu, non il bianco.
*   Dati in `out/app-lg`, con le foto dello schermo in `out/app-lg/schermate`; copia intera del telefono in `out/telefono-2026-12-31-dopo-lg` (59 file, sha256 uguali). La prova breve non salva un CSV: i suoi numeri sono solo nelle foto.
*   **Limiti:** una sera, una modalità, solo H.264 da USB.

### Colore, solo INFO

Regole nell'ADR 0057. Video `0-saturazione-sdr-h264.mp4`, Gamma 2.4, scala di Colore 0–100 (letta dall'autore). Luce di rosso + verde + blu pieni divisa per il bianco, MISURATA. **Ritorno valido:** −0,003 (limite 0,010).

| Cattura | R | G | B | Media | Bianco R/G | Bianco B/G |
|---|---|---|---|---|---|---|
| `colore-a`, Colore 50 | 0,938 | 1,275 | 1,041 | 1,085 | 0,415 | 0,564 |
| `colore-b`, Colore 45 | 0,805 | 1,134 | 0,873 | 0,937 | 0,415 | 0,565 |
| **`colore-c`, Colore 47** | 0,861 | 1,194 | 0,942 | **0,999** | 0,414 | 0,565 |
| `colore-a2`, Colore 50 | 0,937 | 1,274 | 1,035 | 1,082 | 0,414 | 0,564 |
| QN90A, `film-1` (HEVC, indicativo) | 0,988 | 0,985 | 1,064 | 1,012 | 0,416 | 0,646 |

Patch al 50%, R / G / B rispetto al bianco: dipendono anche dalla gamma, non decidono.

| Cattura | Rosso | Verde | Blu | Ciano | Magenta | Giallo |
|---|---|---|---|---|---|---|
| `colore-a` | 0,655 / 0,214 / 0,191 | 0,460 / 0,954 / 0,549 | 0,207 / 0,262 / 0,613 | 0,491 / 1,018 / 0,994 | 0,691 / 0,302 / 0,636 | 0,966 / 0,941 / 0,541 |
| `colore-b` | 0,599 / 0,217 / 0,197 | 0,470 / 0,911 / 0,546 | 0,207 / 0,250 / 0,544 | 0,508 / 0,981 / 0,960 | 0,642 / 0,297 / 0,592 | 0,954 / 0,932 / 0,563 |
| `colore-c` | 0,621 / 0,215 / 0,193 | 0,464 / 0,928 / 0,546 | 0,209 / 0,254 / 0,576 | 0,500 / 0,992 / 0,969 | 0,661 / 0,298 / 0,610 | 0,958 / 0,936 / 0,553 |
| `colore-a2` | 0,653 / 0,213 / 0,191 | 0,460 / 0,949 / 0,549 | 0,207 / 0,260 / 0,613 | 0,490 / 1,011 / 0,990 | 0,690 / 0,301 / 0,635 | 0,965 / 0,937 / 0,538 |

*   **Candidato, INFO: Colore 47.** L'autore lascia **50**, come tutti i valori di partenza (2026-12-29). Uno scatto vale circa 0,03 nella media.
*   **La media nasconde uno squilibrio:** a 47 il canale verde è a +19% e il rosso a −14%. A Colore 50 il verde pieno da solo fa 1,08 nel canale verde, più del bianco. Colore muove tutti i canali insieme e non lo corregge; causa NON VERIFICATA. Un'app che mostrasse solo la media direbbe "in equilibrio".
*   Da zero a due bianchi per cattura scartati per la linearità (da 2,43% a 2,66%, limite 2%), probabilmente per lo sfarfallio a 8,33 ms (ipotesi). Patch colorate tutte buone.

### Telefono storto

| Cattura | Media | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% | Bianco (DN/s) | Nero / bianco | Riempimento peggiore |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `inclinata`, risultata dritta | 2,426 | 2,287 | 2,351 | 2,356 | 2,375 | 2,397 | 2,416 | 2,446 | 2,433 | 12857 | 0,148% | 1,00% |
| `inclinata-2` | 2,414 | 2,295 | 2,352 | 2,350 | 2,366 | 2,386 | 2,410 | 2,435 | 2,418 | 12465 | 0,171% | 1,44% |
| `storta` | 1,600 | 2,033 | 2,082 | 2,054 | 2,007 | 1,934 | 1,819 | 1,646 | 1,366 | 8553 | 9,563% | 61,3% |

*   **`inclinata`:** sullo schermo uniforme la luce tra i bordi è come con il telefono dritto (differenze entro l'1,4%): non dice niente sull'inclinazione. Quanto fosse inclinato il telefono non è stato misurato.
*   **`inclinata-2`, solo INFO:** inclinato lungo il lato **corto**, non quello lungo come nel piano; 6,7% di luce tra i due bordi, millimetri non misurati. La media cambia di 0,010 rispetto a `oggi-2`; tra i quadranti la gamma cambia di 0,039 (0,014 con il telefono dritto). Il controllo del riempimento **non se ne accorge**, ma l'errore qui è piccolo. Una cattura sola.
*   **`storta`:** il bordo del rettangolo bianco passa dentro la zona di misura (visto nell'anteprima dell'app). Senza il controllo uscirebbe una gamma falsa, 1,600.
*   **Codice dell'app sul PC:** per `storta` risponde **"zona non riempita"** (NON_RIEMPITA) e non dà la gamma. Per le due `inclinata` risponde "sfarfallio" (BANDING), come per ogni cattura con i tempi di oggi su questa TV.
*   **`core` contro script, tutte le catture (81, 8283 numeri): 704 diversi.** 702 sono numeri che `core` toglie, come previsto: sfarfallio in `oggi-1`, `oggi-2`, `comando` e nelle due `inclinata`, zona non riempita in `storta`, bianco mancante in `arbitro`. **Due sono diversi davvero, oltre la tolleranza di 0,2 punti:** il riempimento di `inclinata` (core 1,27%, script 1,00%) e di `inclinata-2` (1,19% contro 1,44%). `core` fa la mediana dei frame, lo script la media: con lo sfarfallio a 8,33 ms si separano. Tutti e due restano sotto il 3%, quindi l'esito non cambia. Niente corretto, tolleranza non allargata: decide l'autore.
*   **Dopo la decisione dell'autore (2026-12-29): lo script fa la mediana.** Rifatte tutte le catture vere: **nessun verdetto cambia.** 81 catture, 8283 numeri: i 702 diversi sono solo quelli che `core` toglie, le due differenze vere sono sparite. Negli attesi cambia soltanto il riempimento. Su 819 bianchi il valore si sposta al massimo di 0,81 punti e nessuno attraversa il 3%. Sulla LG, T5 passa da 1,17% a 1,35% e T6 resta 60,5–61,3%: tutti e due PASS. `mira.py` resta con la media, perché la sua forma di riferimento è stata scritta così.
