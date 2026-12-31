# ADR 0031 — Gioco HDR: prima la curva, poi il bianco, poi il Colore

*   **Stato:** accettato (autore, 2026-12-20): i cinque punti della bozza più tre aggiunte (luce parassita, assestamento, riferimento del bianco), scritte qui prima dello script e di ogni cattura
*   **Data:** 2026-12-20
*   **Richiesta dell'autore:** sistemare i grigi di Gioco HDR con la voce ST.2084 della TV, poi il bianco con il solo guadagno, poi ricontrollare Colore.
*   **Fonte:** ADR 0030, sezioni 3c, 3d e 3e; ADR 0026 (scala SDR a luminosità media costante); ADR 0011 (zona valida dal 3%)

## Contesto

In Gioco HDR il grigio a 44 nits esce a 0,274 del bianco invece di 0,218: +26% (MISURATO). È l'unico grigio misurato finora su sfondo grigio. ST.2084 in Gioco HDR adesso è a **0** (letto dall'autore nel menu).

**Anche Gioco cambia con la scena** (MISURATO, trovato preparando questa bozza). Negli impulsi del preambolo, 100 nits su nero, Film sta fermo a 0,49 del bianco, che è il valore giusto. Gioco parte da circa 0,30 e alla fine dell'impulso più lungo, un secondo, è a 0,39 e sta ancora salendo. Dove si fermi non si sa.

**Valori di partenza, quattro profili** (dichiarati dall'autore, 2026-12-20).

> **Aggiornamento, stesso giorno (ADR 0033):** le righe **Gioco SDR** e **Film SDR** qui sotto sono superate. In questa serata i valori SDR da controllare sono quelli nuovi dell'ADR 0033, sezione 1. Le righe HDR e tutte le regole non cambiano.
>
> **Aggiornamento 2026-12-22 (ADR 0034):** l'ADR 0033 è superato, quindi le righe SDR qui sotto **valgono di nuovo**, anche per il controllo dopo `st-1`. La serata si fa dopo la release.


| Profilo | Valori | In questa serata |
|---|---|---|
| Gioco SDR | Contrasto 13, Luminosità 38, Dettaglio ombre −1, BT.1886 0, Colore 21, guadagno R0 V−11 B−13 | chiuso, non si tocca |
| Gioco HDR | Contrasto 50, Colore 25, ST.2084 0, guadagno 0/0/0, local dimming Basso, Spazio colore Auto | cambiano solo ST.2084, guadagno e, se serve, Colore |
| Film SDR | Contrasto 43, Luminosità 20, Dettaglio ombre 0, BT.1886 0, Colore 25 | non si tocca |
| Film HDR | Contrasto 50, Colore 25 | non si tocca |

**Tono colore Caldo2 in tutti e quattro** (letto dall'autore nei menu): resta fermo per tutta la serata.

Che SDR e HDR abbiano valori separati è **controllato nel menu solo per Gioco, e solo per Colore e guadagno**. Per Film lo dichiara l'autore. Che ST.2084 in HDR non sposti BT.1886 in SDR è NON VERIFICATO: si guarda al passo 3.

## Decisione

### 1. Il video

`tools/v0/grigi-hdr.json`, solo laboratorio, non pubblicato, 196 secondi. ID 0 **versione 3**: gli script della saturazione lo rifiutano.

| File | Uso |
|---|---|
| `grigi-hdr.mp4` | originale, mastering 1000 nits |
| `grigi-hdr-kodi.mp4` | stesse immagini, `L(1000,50)`: **solo da Kodi**, mai dalla USB (ADR 0030, 3b) |

*   Controllati sul PC: 4700 fotogrammi identici tra i due file, codici giusti, nel file per Kodi il massimo è 1000. Su quest'ultimo `verify.py` segnala solo i due valori di luminanza, come per gli altri video per Kodi (ADR 0030, 3b). SHA-256: `07cf24c0e3998946fced4e7480b841a37832599d74ec5c1f5f513a70dbd76e12` (originale), `631ae1844bfb118328902488a537250b160dfa297260349576b3be2a7fec08c5` (Kodi).
*   Grigi a **401, 301, 150, 100, 75, 44, 20, 10 e 5 nits**, 8 secondi l'uno, ognuno tra due bianchi a 203 da 5 secondi. Finestra al 10%.
*   Lo sfondo cambia insieme alla patch e la media resta a 41 nits (tra 40,8 e 41,2). Segmenti attaccati: durante la scala la TV non vede mai il nero.
*   Il 44 e il bianco a 203 hanno gli stessi codici e lo stesso sfondo del video `0k`: si confrontano con le catture già fatte.
*   Poi una patch nera con lo stesso sfondo, per la luce parassita, come nel video 12 (INFO, non si sottrae).
*   **In coda, solo INFO:** grigio a 44 e bianco a 203 su sfondo **nero**, 12 secondi l'uno. Dicono se il valore scelto va bene anche in una scena scura.

**Limite nel buio.** Con 8,33, 33,3 e 133,3 ms, e il bianco di Gioco di stasera, il 3% del fondo scala cade qui:

| Canale | Grigio più scuro leggibile, se la TV è fedele |
|---|---|
| Verde | 3,6 nits |
| Blu | 5,5 nits |
| Rosso | 8,5 nits |

*   **La scala si giudica sul verde,** come tutte le curve finora. A 5 nits il verde ha circa il 28% di margine: se il grigio esce più scuro di così non ha un numero, e vale come ombra schiacciata.
*   Il colore dei grigi (rosso e blu) è INFO, dai 10 nits in su.
*   La luce parassita, se è come in SDR (0,023% del bianco, STIMATO), alza i 5 nits di circa l'1%. Qui si misura con la patch nera.
*   Controllato su catture finte, non ancora alla TV: tutti i 24 segmenti si riconoscono, anche con le ombre al 50%.

### 2. Cosa resta fermo

Gioco HDR da Kodi (60 Hz, Pixel shader, scaler HQ 0%, "Regola modalità HDR dello schermo" accesa), "Gioco HDR" acceso, e i valori della tabella qui sopra. TV accesa da 30 minuti, telefono mai toccato. ST.2084, modalità e Basso si controllano all'inizio e alla fine di ogni cattura.

**Local dimming Basso per tutta la serata,** perché è quello che usa l'autore. Alto è una prova a parte, facoltativa, solo se la decide l'autore.

### 3. Ordine, catture e durata

Catture in `out\m5b-curva-gioco\`.

1.  **Bianco di Film**: `bianco-film-sdr` (video `0-saturazione-sdr.mp4`) e `bianco-film-hdr` (video dei grigi). Servono alla sezione 5.
2.  **ST.2084 a 0**: `st-0`.
3.  **ST.2084 a −1**: `st-1`. Subito dopo **controllo di Gioco SDR**, tutti i valori dell'ADR 0033. Se qualcosa è cambiato si rimette e ci si ferma.
4.  **−2 e −3**: `st-2`, `st-3`.
5.  **Guadagno**, solo se il bianco del valore scelto non è già entro l'1%: da `bianco-1` al massimo a `bianco-6`.
6.  **Scala finale** con i valori nuovi: `grigi-finale`. Vale anche come ripetizione del valore scelto.
7.  **Colore 25** con il video `0k`: `colore-25`.
8.  **Controllo finale di Gioco SDR.**

| | Catture | Tempo (STIMATO) |
|---|---|---|
| Intere, 215 secondi (il `0k` 185) | 6: quattro di ST.2084, scala finale, Colore | circa 5 minuti l'una con i controlli |
| Brevi, 60 secondi | da 2 a 8: due di Film, da zero a sei di guadagno | circa 2–3 minuti l'una |
| **Totale** | **da 8 a 14** | **circa 40–55 minuti**, più 30 di TV accesa |

Una in più se serve Colore 23 o 27.

**Come si accorcia senza perdere affidabilità:**

*   **Già tolta una cattura:** la scala finale fa anche da ripetizione. Se torna uguale, dimostra insieme che la misura si ripete e che il guadagno non ha rovinato la curva.
*   **Ci si può fermare prima di −3:** se a −1 o −2 le ombre sono già schiacciate (G2 non passa) e fin lì i grigi da 5 a 20 nits sono scesi a ogni scatto, i valori più bassi non si misurano. Risparmia una o due catture.
*   **Non si tolgono** `st-0`, i due bianchi di Film e la scala finale.

### 4. Scelta di ST.2084, regola scritta prima di misurare

**Scarto** di un grigio = (grigio / bianco misurato) / (nits del grigio / 203,7) − 1, sul verde. Il bianco è quello dei due vicini. **Scarto medio** = media quadratica sui sette grigi da 5 a 150 nits, tutti con lo stesso peso.

**La cattura vale** se tutti i segmenti sono riconosciuti, la linearità è entro il 2% e i bianchi variano al massimo del 2%, e se la luce è ferma (qui sotto). In più, a ST.2084 0 il grigio a 44 deve stare tra **0,264 e 0,284**, come nel video `0k`: se no ci si ferma, perché il video o le impostazioni non sono quelli che crediamo.

**Luce ferma (aggiunta dell'autore).** In ogni grigio e in ogni bianco, sul verde e nella parte usata per la misura, la seconda metà non può essere diversa dalla prima di oltre il **2%**. Se lo è, lo script lo segnala e la cattura non vale per la scelta: si rifà. Se tutte le catture di ST.2084 fatte, almeno due, hanno questo problema ci si ferma: i segmenti sono troppo corti.

*   Non si applica all'assestamento iniziale, alla patch nera (troppo vicina a zero per un confronto in percento) e alla coda su nero, che è INFO e di cui si scrive lo spostamento.
*   Catture già fatte (MISURATO): bianchi e 44 nits di Gioco HDR si spostano al massimo dello 0,1%. In SDR, in Gioco, i grigi scuri fino al 4,0%: 6 catture su 20 avrebbero superato il 2%. Non è rumore, è la TV che dopo il bianco scende piano.
*   **Proposta, da decidere prima di misurare:** 4% solo per 20, 10 e 5 nits, 2% per tutto il resto. Un grigio che si sposta del 4% è letto male di pochi punti, contro i 10 di G2. Finché l'autore non decide vale il 2% per tutti.

**Luce parassita (aggiunta dell'autore).** La patch nera, sul verde e divisa per il bianco, si confronta con la luce attesa dei grigi scuri. Vale la più alta tra le catture di ST.2084. Non si sottrae mai.

*   Oltre il **5%** della luce attesa a 5 nits: il 5 nits non può dimostrare che le ombre sono a posto. Diventa INFO, esce dallo scarto medio di **tutti** i valori e da G3 e G4, e G2 si giudica su 10 e 20.
*   Oltre il 5% anche di quella attesa a 10 nits: ci si ferma.

Un valore **si può scegliere** solo se passa G1, G2 e G3. G4 si guarda alla fine, sulla scala finale:

| | Regola | Perché |
|---|---|---|
| G1 | scarto medio più basso di almeno **3 punti** rispetto a 0 | un miglioramento più piccolo non vale una modifica |
| G2 | a 20, 10 e 5 nits nessun grigio più scuro del giusto di oltre il **10%** | ombre non schiacciate; un grigio illeggibile non passa |
| G3 | nessuno dei nove grigi, 301 e 401 compresi, si allontana dal giusto di oltre **5 punti** in più che a 0 | non si sistema un punto rovinandone un altro |
| G4 | in `grigi-finale` ognuno dei nove grigi torna entro **2 punti** dalla cattura del valore scelto | la misura si ripete e il guadagno non ha toccato la curva |

*   Tra quelli che passano vince lo scarto medio più basso. Se due distano meno di 1 punto, vince il più vicino a 0.
*   **Se nessuno passa si torna a 0** e si continua con il bianco.
*   Se G4 non passa si ripete `grigi-finale` una volta. Se non passa ancora, niente è confermato: decide l'autore.
*   Se a −1 i grigi diventano **più chiari** (in media oltre 1 punto), ci si ferma: il cursore lavora al contrario di come pensiamo.
*   **Si riporta sempre la luce assoluta del bianco** rispetto a `st-0`: i rapporti da soli non direbbero se ST.2084 ha abbassato tutto. Se cambia di oltre il 5%, decide l'autore prima del guadagno.
*   **Scena scura (INFO):** se con il valore scelto il 44 su nero si allontana dal giusto di oltre 5 punti in più che a 0, l'autore lo sa prima di continuare.

Le soglie sono scelte con un solo grigio già visto (44 nits, +26%). Sono STIMATE, non ricavate da una prova.

### 5. Bianco: il riferimento è Film HDR

**Vale il bianco a 203 di Film HDR, dalla stessa sorgente e nella stessa sera** (deciso dall'autore prima di misurare), come quello di Gioco SDR è Film SDR. Film HDR schiarisce i grigi, ma il suo bianco a 203 è stabile (MISURATO sulle catture del 19 e 20 dicembre):

| Film HDR, bianco a 203 | R/G | B/G |
|---|---|---|
| su nero, Kodi | 0,4255 | 0,6504 |
| su nero, USB | 0,4258 | 0,6493 |
| su sfondo grigio, Kodi | 0,4252 | 0,6522 |
| su sfondo grigio, USB | 0,4230 | 0,6555 |

*   Il colore cambia al massimo dell'1% tra nero e grigio e tra Kodi e USB. Da Kodi, che è quello che si usa, dello 0,3%.
*   Anche la luce è giusta: 100 nits su nero fanno 0,489 del bianco a 203 su sfondo grigio, contro 0,490 atteso. Lo schiarimento tocca i grigi e i colori, non il bianco a 203.
*   Il **grigio** a 44 di Film invece devia (R/G +1,2%, B/G −1,6% dal suo bianco): non si usa.
*   Gioco HDR oggi: R/G −2%, B/G −1% rispetto a Film HDR.

**La differenza da Film SDR si scrive, ma non ferma niente** (autore; sostituisce il limite del 2% della bozza). Il bianco di Film SDR lo stesso giorno era diverso: R/G 0,447 contro 0,425 (−5%), B/G 0,629 contro 0,652 (+4%). Il Tono colore è uguale, quindi non la spiega. La causa, la TV o il telefono rimontato, è NON VERIFICATA. I due bianchi di Film si catturano all'inizio, senza toccare niente in mezzo, e la differenza è INFO.

**Regola.** Se il bianco di Gioco HDR con il valore scelto è già entro l'**1%** da Film HDR in R/G e B/G, il guadagno **non si tocca**. Altrimenti solo guadagno, si abbassano verde e blu invece di alzare il rosso. Al massimo 6 tentativi. Va bene entro l'**1%** in R/G e B/G, altrimenti si tiene il più vicino e si scrive. Poi `grigi-finale` controlla la curva (G4).

Si scrive "bianco uguale a Film HDR", non "bianco giusto": che Film sia neutro è NON VERIFICATO.

### 6. Colore, alla fine

Una cattura a 25 con i valori nuovi, video `0k`, criterio della sezione 3d dell'ADR 0030:

*   somma entro 0,03 da 1 **e** rosso, verde e blu ciascuno entro 0,08 dalla luce attesa: resta **25**;
*   somma troppo alta: si misura 23. Troppo bassa: si misura 27. Poi decide l'autore;
*   somma a posto ma un primario oltre 0,08: nessuna scelta, decide l'autore. Colore li muove tutti insieme, quindi non è detto che possa correggerlo.

Restano i limiti della sezione 3d: "coerente con il proprio bianco", mai "colore giusto".

### 7. Script

`tools/v0/m5b_curva_hdr.py`, scritto dopo l'approvazione e prima delle catture, con i test su catture finte. Un valore che sistema i medi e schiaccia le ombre non vince, e nemmeno uno che non si assesta. Riusa la lettura delle patch di `m5b_saturazione.py`.

## Conseguenze

*   **Vale per questa scena:** finestra al 10%, media 41 nits, Kodi, local dimming Basso. Gioco cambia con la scena, quindi in un gioco scuro o molto luminoso la curva può essere diversa. La coda su nero è un solo controllo.
*   Il consiglio "ST.2084 a −3" di altri utenti vale con local dimming Alto: qui −3 è solo l'ultimo valore da provare, non un punto di arrivo.
*   Se ST.2084 o il guadagno cambiano, conviene rifare la calibrazione HDR della console: quella attuale è stata fatta con i valori vecchi.

## Alternative

*   **Partire da −3 e misurare −1 e −2 solo se serve:** respinta. Conta sul fatto che il cursore agisca in modo regolare prima di averlo visto, e tratta −3 come punto di arrivo.
*   **Ripetere subito il valore scelto, prima del guadagno:** tolta. La scala finale dice la stessa cosa e in più controlla il guadagno.
*   **Usare il video `5k`:** non basta, parte da 100 nits e ha lo sfondo nero.
*   **Film HDR come riferimento per i grigi:** esclusa, li schiarisce di più (0,367 a 44 nits). Il riferimento dei grigi è la curva PQ stessa.
*   **Bianco D65 assoluto:** impossibile con il telefono, che non è un colorimetro.

## Punti approvati dall'autore (2026-12-20)

1.  La regola di scelta G1–G4 con le sue soglie.
2.  Film HDR come riferimento del bianco. Con le aggiunte: senza il limite del 2% contro Film SDR, e senza toccare il guadagno se è già entro l'1%.
3.  La scala finale dopo il guadagno.
4.  La regola per fermarsi prima di −3 se le ombre sono già schiacciate.
5.  La coda su sfondo nero nel video, solo INFO.

**Ancora da decidere:** il limite del 4% per la luce ferma nei tre grigi più scuri.
