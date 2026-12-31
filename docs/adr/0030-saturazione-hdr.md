# ADR 0030 — Saturazione HDR: Gioco confrontato con Film, fuori dall'app

*   **Stato:** accettato (autore, 2026-12-19): i cinque punti della bozza più cinque aggiunte, scritte qui prima dello script e prima di ogni cattura HDR
*   **Data:** 2026-12-19
*   **Richiesta dell'autore:** stessa prova dell'ADR 0029 in HDR10, dall'Xbox con Kodi. Prima si regolano Colore e Tinta in Film HDR con le barre lampeggianti, poi si avvicina Gioco HDR a Film HDR.
*   **Fonte:** ADR 0029; `docs/design-m5b.md`, sezione 8; esiti SDR in `docs/validation/m5b.md`

## Contesto

In SDR il metodo ha funzionato: Film si è ripetuto con E 0,0014 (S2) e Colore 23 e 25 erano distanti 0,056 (S3). Il risultato però è stato "il più vicino, ma non uguale a Film" (S5 FAIL, E 0,0511), perché le patch al 50% sono rimaste a circa 0,06 con ogni Colore tra 20 e 23.

Kodi sull'Xbox apre i video in Gioco e resta in HDR (dichiarazione dell'autore). In una prova precedente l'HDR si era spento dopo poco, quindi si ricontrolla a ogni cattura. Che Kodi non cambi livelli e colori è NON VERIFICATO.

**Barre già guardate dall'autore alla TV, a occhio (2026-12-19).** In Film HDR la modalità solo blu funziona e il Colore giusto è 25. In Gioco HDR la modalità solo blu non c'è: lì Colore si sceglie solo con le catture.

## Decisione

### 1. I video (dati approvati)

Solo laboratorio, non pubblicati. Manifest a parte in `tools/v0`; `patterns/manifest.json` non cambia. HDR10, BT.2020 PQ, 3840x2160, 24 fps, senza perdita, mastering 1000 nits.

| File | Manifest | A cosa serve | MaxCLL / MaxFALL |
|---|---|---|---|
| `barre-hdr-100.mp4` | `barre-hdr.json` | Colore e Tinta in Film HDR, a 100 nits | 102 / 72 |
| `barre-hdr-203.mp4` | `barre-hdr.json` | lo stesso, a 203 nits | 205 / 145 |
| `0-saturazione-hdr.mp4` | `saturazione-hdr.json` | Gioco contro Film | 206 / 60 |

*   **Barre.** Geometria e tempi misurati sul file SDR di AVS Forum e ridisegnati con `gen.py`: 7 barre, riquadri che cambiano ogni 6 fotogrammi, striscia fissa sotto con i colori scambiati. Non ci sono le scritte e le due barre vicine al nero, che non servono per Colore e Tinta.
*   **Barre, canali bassi al 30% della luce del canale acceso** (autore): circa 61 nits nel file a 203 e 30 in quello a 100, nelle componenti BT.2020. Per l'autore la TV gestisce male i colori BT.2020 puri. Tutte e 7 le barre stanno dentro P3-D65: la componente P3 più bassa è il rosso del ciano, +0,06. La percentuale minima sarebbe 25,6%.
*   **Come si distingue dal video SDR: stesso ID 0, versione 2** (l'SDR è la 1). Lo script confronta già ID e versione letti nel preambolo e si ferma se non sono i suoi. È il modo più semplice: nessun ID nuovo e nessuna modifica al preambolo. L'ADR 0029 aveva respinto i bit della versione per creare ID **dell'app**; qui l'ID resta quello del laboratorio, e l'app rifiuta lo 0 con qualunque versione.
*   **Il rosso P3 sta appena fuori da BT.2020.** Servirebbero −0,25 nits di blu, che diventano 0. Riguarda solo il rosso al 100%, ed è uguale in Film e in Gioco.
*   **41 nits è la media in luminanza, MaxFALL è 60.** MaxFALL conta il canale più alto di ogni pixel: con la patch blu sono 59,7 nits. Non è una contraddizione. MaxCLL e MaxFALL sono calcolati dai codici arrotondati, cioè da quello che c'è davvero nel file: per questo MaxCLL è 206 e non 204.
*   **RAW.** Nelle due catture HDR del video 1 fatte in Film e Filmmaker il bianco a 203 nits è al 9,4% del fondo scala a 8,33 ms (pixel più alto 12,5%) e al 38% a 33 ms; a 133 ms è saturo (MISURATO). Per saturare a 8,33 ms dovrebbe essere oltre 8 volte più luminoso.

### 2. Grandezze

Le stesse dell'ADR 0029, con il bianco a 203 nits al posto del bianco al 75%: x = S della patch / S del bianco, canale per canale; E di una patch, E di una cattura. Con q = x del grigio a 44 nits, la correzione delle patch al 50% resta x_Film(50%) + (q_Gioco − q_Film) · (1 − x_Film(100%)).

**Qui la correzione è meno esatta che in SDR.** I primari P3 hanno luce in tutti e tre i canali BT.2020, e la curva della TV agisce su quelli. Il report scrive anche E **senza** correzione (INFO). In più rispetto all'SDR scrive sempre **E100** ed **E50**, cioè E sulle sole patch al 100% e al 50%.

### 3. Ordine alla TV

TV accesa da 30 minuti, telefono mai toccato, stessi tempi (8,333, 33,333, 133,333 ms). **24 Hz disattivati sull'Xbox** per tutte le catture, altrimenti la TV passa da Gioco a Film.

**HDR e modalità si controllano all'inizio e alla fine di ogni cattura:** nel menu della TV deve esserci la voce ST.2084, non BT.1886, e la modalità deve essere quella giusta. Se alla fine non lo è, la cattura si rifà. Quando il video finisce Kodi può uscire dall'HDR da solo: per questo il controllo finale si fa con il video **in pausa nei 5 secondi neri** dopo l'ultima patch, prima che finisca. Scritte e menu aperti lì non disturbano, perché lo script ignora quello che viene dopo l'ultima patch.

**Spazio colore Auto** in Film HDR e in Gioco HDR per tutta la serata; la voce DCI-P3 è in grigio (autore, dai menu). Che Auto usi davvero P3 è probabile ma **NON VERIFICATO**.

**Local dimming Basso** in Film HDR e in Gioco HDR per tutta la serata, dal video 1 (USB e Kodi compresi) fino a `film-2`, perché in Gioco l'autore usa Basso (aggiunta dell'autore, 2026-12-19, prima della prima cattura alla TV). Si controlla nel menu di Film da USB, di Film da Kodi e di Gioco prima della prima cattura di ognuno. Una cattura fatta con un altro valore si rifà.

**Gioco SDR è chiuso e non si cambia:** Contrasto 13, Luminosità 38, Dettaglio ombre −1, BT.1886 0, Colore 21, guadagno R0 V−11 B−13. Foto di questi valori prima di iniziare. Si ricontrollano in SDR **dopo la prima modifica a Gioco HDR** e di nuovo **a fine serata**. La prima modifica comprende il guadagno **e Colore 23** (precisazione dell'autore, 2026-12-19, prima della serata), così il controllo vale per tutti e due; se il bianco è già entro l'1% il guadagno non si tocca, ma Colore 23 si mette lo stesso e il controllo si fa. Se sono cambiati si rimettono e ci si ferma: vorrebbe dire che SDR e HDR non hanno valori separati (NON VERIFICATO). **Aggiornamento 2026-12-20:** valori sostituiti dall'ADR 0033; questi valgono solo per la serata del 2026-12-19. **Aggiornamento 2026-12-22:** l'ADR 0034 li rimette come riferimento.

Foto anche dei menu HDR di Film e di Gioco: possono avere valori diversi da quelli SDR, che **non** si copiano.

1.  **Kodi è neutro?** Video 1 in Film dalla USB della TV, poi dall'Xbox con Kodi. Regola già scritta (H0). Se non passa ci si ferma.
2.  **Ricontrollo veloce delle barre in Film HDR,** da Kodi e sullo stesso ingresso HDMI delle catture, in solo blu. Si parte da Colore 25 e si cerca lo scatto con il lampeggio minore. Vale `barre-hdr-203.mp4`, perché la saturazione si misura a 203 nits; `barre-hdr-100.mp4` è un controllo. Se due scatti sembrano uguali vale il più vicino a 25. Tinta si cambia solo se il miglioramento è evidente. Da qui Film non si tocca più.
3.  **`film-1`**: saturazione HDR in Film.
4.  **Curva di Gioco prima del bianco** (`curva-1`): video 5 in Gioco.
5.  **Bianco a 203 nits in Gioco**, 2 punti, solo guadagno, al massimo 6 tentativi. Si scrive la luce prima e dopo. Si cattura **l'inizio del video** (circa 60 secondi) e non la pausa: in pausa non c'è il preambolo, quindi lo script non potrebbe accorgersi del video sbagliato.
6.  **Colore in Gioco: prima 23 e 25** (S3), poi 21. Se S3 non passa ci si ferma. Poi valgono le regole della scelta (sezione 4).
7.  **`curva-2`**: video 5 in Gioco con il valore scelto.
8.  **`film-2`**, alla fine.

Le catture vanno in `out\m5b-saturazione-hdr\`, mai insieme a quelle SDR. Circa 11–18 catture, tra un'ora e un'ora e mezza (STIMATO dal ritmo della serata SDR).

**Differenza dall'SDR: tre valori di Colore obbligatori invece di cinque.** Con i dati SDR la parabola su 21, 23 e 25 dà 21,3 e quella su tutti e cinque i valori misurati dà 20,9: la scelta è 21 in tutti e due i casi. Un solo caso, non una garanzia. Con la regola della scelta qui sotto, quei tre valori avrebbero comunque chiesto anche il 19.

### 3b. H0 FAIL e prova con un video per Kodi (autore, 2026-12-19)

Scritta dopo le catture qui sotto e **prima** di creare il video per Kodi. Le soglie di H0 non cambiano.

**Cosa è stato misurato** (MISURATO, Film, local dimming Basso, verde; ST.2084, Film e Basso ricontrollati a fine cattura, salvo la prima con Kodi, dove l'autore ha scritto "credo"):

| Confronto | 100 nits | 203 nits | 400 nits | H0 |
|---|---|---|---|---|
| Video 1, Kodi contro USB, prima cattura | −2,5% | −8,6% | −17,3% | FAIL |
| ... senza "Usa bilanciamento della luminosità HDR/SDR del sistema" | −2,7% | −8,7% | −17,5% | FAIL |
| ... con metodo di rendering Pixel shader (prima Automatico) | −3,8% | −9,9% | −17,9% | FAIL |
| ... e in più Kodi a 60 Hz (prima 120) e scaler HQ 0% | −4,2% | −10,5% | −18,3% | FAIL |
| USB: video 9 (dichiara 10000 nits) contro video 1 (1000) | −2,6% | −8,7% | −17,4% | INFO |
| Kodi: video 9 contro video 1 | +0,15% | +0,14% | +0,08% | INFO |

*   Il colore del bianco a 203 nits è uguale in tutte (R/G e B/G entro 0,4%). Cambia la curva.
*   **Da Kodi la TV non distingue 1000 da 10000 nits dichiarati,** e si comporta come con 10000. Dalla USB li distingue.
*   **Causa probabile, NON VERIFICATA:** Kodi 21.2 passa il massimo del mastering in unità di 0,0001 nits (10000000 per 1000 nits), mentre la documentazione Microsoft di `DXGI_HDR_METADATA_HDR10` chiede nits interi. Può anche essere l'Xbox o l'ingresso HDMI a usare un valore fisso.
*   La luce a 203 da Kodi è scesa di circa il 2% tra la prima e l'ultima cattura, causa NON VERIFICATA.

**La prova.** `1k-calibrazione-kodi.mp4`: le stesse immagini del video 1, fotogramma per fotogramma, con il massimo del mastering scritto 10000 volte più piccolo (`L(1000,50)`). Se la causa è Kodi, alla TV arriva 1000. Le versioni nuove di ffmpeg scartano un massimo sotto i 5 nits; Kodi 21.2 usa la 6.0.1, che nel codice lo accetta. Che sull'Xbox sia proprio quella è NON VERIFICATO: se lo scartasse, la prova darebbe FAIL anche con la causa giusta. Il file dichiara un valore sbagliato apposta: si usa **solo con Kodi**, mai dalla USB, e non si pubblica. Ha lo stesso preambolo del video 1, quindi lo script non li distingue: il nome si controlla a mano.

**Ordine:** video 1 dalla USB rifatto, per la discesa del 2%; poi il video per Kodi, con Kodi come nell'ultima cattura (60 Hz, Pixel shader, scaler HQ 0%). Le catture vecchie si spostano tra le scartate. H0 si calcola tra queste due.

*   **PASS:** ci si ferma per il controllo dell'autore. Solo dopo si preparano allo stesso modo il video 5, la saturazione e le barre, e Kodi resta con queste impostazioni per tutta la serata.
*   **FAIL:** ci si ferma. Decide l'autore.

**Esito (2026-12-19, MISURATO): H0 PASS** con il video per Kodi contro il video 1 dalla USB rifatto.

| Controllo | Differenza | Limite |
|---|---|---|
| 203/100 | −1,57% | 2% |
| 400/203 | +1,09% | 2% |
| R/G a 203 | −0,08% | 1% |
| B/G a 203 | +0,17% | 1% |
| Luce a 203 | −2,00% | 3% |

*   Luce rispetto alla USB: −0,4% a 100 nits, −2,0% a 203, −0,9% a 400. Rispetto al video 1 normale da Kodi, con le stesse impostazioni: +3,2%, +8,8%, +20,6%.
*   La USB rifatta è entro lo 0,7% dalla prima. Tra le due il cavo del telefono si è staccato ed è stato ricollegato.
*   Il valore dichiarato nel file arriva quindi alla TV e la causa è la scala del numero, non un valore fisso dell'Xbox o dell'HDMI. Il segnale HDMI non è stato letto: che alla TV arrivi proprio 1000 è NON VERIFICATO.
*   Una cattura sola: la ripetibilità di questo PASS è NON VERIFICATA, e 203/100 è vicino al limite.

**La serata riparte con i video per Kodi (autore, 2026-12-19).** Scritto prima di crearli. Curva (5), saturazione (0) e le due barre hanno una copia per Kodi con le stesse immagini e lo stesso `L(1000,50)`: `tools/v0/video-kodi.json`. Da qui in poi **tutto quello che parte da Kodi usa queste copie**, in Film e in Gioco. Kodi resta a 60 Hz, Pixel shader, scaler HQ 0%, "Regola modalità HDR dello schermo" accesa. Il telefono è stato staccato e va rimontato: H0 confronta solo `usb` e `kodi`, le prove da S1 a S6 solo catture fatte dopo il rimontaggio.

### 3c. Film schiarisce grigi e colori su sfondo grigio: scelta del Colore sospesa (2026-12-19)

Barre per Kodi in Film: Colore 25 confermato dall'autore a occhio. Poi `film-1` e due prove INFO con lo stesso video `0k`, fuori dalla cartella della serata (`out\m5b-saturazione-hdr-prove\`). Colore 25 in tutte, Gioco con guadagno 0, 0, 0 e "Gioco HDR" acceso, local dimming Basso, nessuna funzione automatica attiva (autore, dai menu). MISURATO, sul verde, ogni valore diviso per il bianco della stessa cattura:

| | Atteso | Film (`film-1`) | Filmmaker | Gioco |
|---|---|---|---|---|
| Grigio a 44 nits | 0,218 | 0,367 | 0,367 | 0,274 |
| Rosso + verde + blu pieni | circa 1 | 1,55 | 1,55 | 1,04 |

*   Filmmaker contro Film: E 0,009. Gioco contro Film: E 0,57, circa dieci volte il limite di S5. Colore non può correggere una differenza di luce così grande: la scelta **non si fa** finché non è capita.
*   Su sfondo nero la patch a 100 nits del preambolo è giusta (0,49 del bianco in 7 impulsi su 9). L'effetto compare con lo sfondo grigio. Causa NON VERIFICATA: un'elaborazione della TV che guarda tutta la scena, Kodi, o i video per Kodi. **H0 non la vede,** perché confronta solo patch su nero.

**Prossima prova, INFO, regola scritta prima di misurare:** `0-saturazione-hdr.mp4`, l'originale, in Film dalla USB della TV (`usb-0`). Si guarda il grigio diviso per il bianco.

*   Da 0,33 in su: lo fa la TV da sola. Kodi e i video per Kodi sono esclusi.
*   Fino a 0,27: lo causano Kodi o i video per Kodi.
*   Nel mezzo: non basta per decidere.

In tutti i casi poi ci si ferma e decide l'autore.

**Esito (2026-12-19, MISURATO): lo fa la TV da sola.** `usb-0`: grigio a 0,357 del bianco, rosso + verde + blu pieni a 1,53. Kodi e i video per Kodi sono esclusi come causa. Quale funzione della TV sia è NON VERIFICATO (ipotesi dell'autore: un tone mapping dinamico).

*   Film dalla USB contro Film da Kodi: E 0,037, più del limite di S2 (0,010) e vicino a quello di S5 (0,05). H0 è PASS sui grigi su nero, ma sui colori le due sorgenti non sono uguali: Film e Gioco si confrontano solo dalla stessa sorgente. In `usb-0` i bianchi variano dell'1,3%, contro lo 0,3% da Kodi.
*   **La serata è ferma, decide l'autore.** Con questo video Gioco e Film trattano la luce in modo troppo diverso (E 0,57) perché Colore si possa scegliere con le regole della sezione 4.

### 3d. Colore in Gioco HDR senza Film HDR (autore, 2026-12-20)

Scritta **prima** delle catture a 23, 27 e 25 ripetuta, ma **dopo** aver visto `gioco-0k` a 25. Sostituisce la scelta contro Film solo in HDR. Script: `tools/v0/m5b_somma_hdr.py`.

**Criterio.** Rosso, verde e blu pieni messi insieme devono fare la luce del bianco. La **somma** è la media sui tre canali RAW di x(rosso) + x(verde) + x(blu) al 100%, con x = patch / bianco della stessa cattura. In più si guarda la luce di ogni primario rispetto a quella attesa, con il telefono tarato sui primari di Film SDR.

| | Somma (MISURATO) |
|---|---|
| SDR: Film; Gioco a 20, 21, 22, 23, 25 | 1,01; 1,02, 1,05, 1,07, 1,11, 1,20 |
| HDR: Gioco a 25 (`gioco-0k`); Film a 25 | 1,00; 1,61 |

Luce / attesa in `gioco-0k` (STIMATA): rosso 0,99, verde 1,04, blu 1,05, ciano 1,01, magenta 1,05, giallo 0,96.

**Catture,** in `out\m5b-saturazione-hdr-gioco\`: Gioco HDR da Kodi, video `0k`, stesse impostazioni di `gioco-0k` (guadagno 0/0/0, "Gioco HDR" acceso, local dimming Basso, Spazio colore Auto). Colore **23**, poi controllo che Gioco SDR sia ancora a Colore 21 e guadagno R0 V−11 B−13 (se è cambiato si rimette e ci si ferma), poi **27**, poi **25 ripetuto**.

**Previsione:** somma a 23 sotto quella a 25, a 27 sopra; circa +0,07 e +0,10 (STIMATO con un modello).

**Regola.**

*   **Prova valida** se la somma sale di almeno 0,04 sia da 23 a 25 sia da 25 a 27, e le due catture a 25 differiscono al massimo di 0,02.
*   **25 è coerente** se tra i tre è il più vicino a 1, è entro 0,03, e rosso, verde e blu sono ciascuno entro 0,08 dalla luce attesa. Per 25 vale la cattura ripetuta.
*   **Altrimenti nessuna scelta:** decide l'autore con i numeri.
*   **Si giudicano S1 e S3.** S3 chiede almeno 3 volte S2, che qui non si giudica: al suo posto vale la distanza E tra le due catture a 25. S2, S4, S5 e S6 non si giudicano; con guadagno 0/0/0 il bianco è fuori dall'1% di S4 (R/G −1,95%, B/G −1,22%).
*   INFO: il valore di Colore a cui la somma farebbe 1, in linea retta tra i valori misurati, e le patch al 50%. Non cambiano la scelta.

**Limiti.**

*   Il criterio e il limite di 0,08 sono scelti dopo aver visto Gioco HDR a 25.
*   Le tre catture **non sono una prova indipendente di 25**: controllano che Colore agisca in HDR come previsto e che la misura si ripeta.
*   È necessario, non sufficiente: due errori opposti possono compensarsi. Il controllo sui singoli primari lo riduce, ma si fida di Film SDR, dove il blu esce a 0,91.
*   La somma misura la luce dei colori pieni, non la loro purezza: in SDR da 20 a 25 la purezza non cambia.
*   Lo 0,005 tra Film e Gioco, tolta la luce, non dice niente sul Colore: in SDR la stessa misura dà 0,010 a 21 e 0,011 a 25.
*   **Margine: almeno uno scatto, forse due per la curva.** Il grigio a 44 nits è 0,274 invece di 0,218. Se la TV applicasse quella curva ai canali BT.2020 la somma farebbe 1 circa due scatti più in basso, se alla luminosità totale circa sei (STIMATO); il caso che riproduce meglio le 12 patch, la curva sui canali P3, non la sposta. La curva è un problema separato.
*   **Colore 25 è misurato con un solo picco dichiarato, 1000 nits** (autore, 2026-12-26). La TV guarda quel valore (ADR 0048): con un altro picco Colore 25 è NON VERIFICATO.
*   **Game HDR era acceso** nelle catture di Gioco del 19 e 20 dicembre: è la voce "Gioco HDR" delle sezioni 3c e 3d (dichiarato dall'autore dai menu; che sia la stessa voce, confermato il 2026-12-26). Non ci sono foto.
*   In SDR la somma avrebbe preferito 20, il confronto con Film ha scelto 21. Gioco SDR resta a 21.
*   Vale solo per questo video, 203 nits, Kodi e local dimming Basso, e non giudica la Tinta. Si scrive "coerente con il proprio bianco", mai "colore giusto".

**Esito (2026-12-20): 25 coerente con il proprio bianco, con un margine di almeno uno scatto, forse due per la curva.** Gioco HDR resta a Colore 25.

| Gioco HDR (MISURATO; luce / attesa STIMATA) | 23 | 25 (prima) | 25 ripetuto | 27 |
|---|---|---|---|---|
| Somma al 100% | 0,945 | 1,000 | 1,001 | 1,057 |
| Somma al 50% (fedele: 1,435) | 1,472 | 1,492 | 1,492 | 1,512 |
| Rosso / verde / blu pieni, luce / attesa | 0,93 / 1,01 / 0,95 | 0,99 / 1,04 / 1,05 | 1,00 / 1,04 / 1,05 | 1,09 / 1,05 / 1,16 |
| Grigio a 44 nits / bianco (fedele: 0,218) | 0,274 | 0,274 | 0,275 | 0,274 |

*   S1 PASS. S3 PASS: E tra 23 e 25 0,0388 (minimo 0,030), le due a 25 distano 0,0007. Prova valida: la somma sale di 0,056 e 0,056, le due a 25 differiscono di 0,001.
*   INFO: la somma fa 1 a Colore 25,0.
*   Al 50% il blu resta troppo luminoso (1,23 a 25) e il grigio anche: è la curva, da vedere a parte.
*   Controlli dell'autore nel menu all'inizio e alla fine di ogni cattura. Dopo la cattura a 23, Gioco SDR era ancora a Colore 21 e guadagno R0 V−11 B−13: SDR e HDR hanno valori separati.
*   Un primo tentativo a 25 ripetuto è stato interrotto dall'autore e non è stato analizzato.

### 3e. Film HDR con Contrasto 38 invece di 50 (autore, 2026-12-20): solo INFO

Scritta **prima** della cattura. Idea dell'autore: lo schiarimento di Film su sfondo grigio è il tone mapping dinamico, e abbassare il Contrasto lo riduce. Viene da altri utenti con il colorimetro e con il local dimming **Alto**: NON VERIFICATO qui.

Una cattura, `out\m5b-saturazione-hdr-prove\film-contrasto-38`, dopo quelle della sezione 3d: Film HDR da Kodi, video `0k`, tutto come `film-1` (Colore 25, local dimming Basso), cambia **solo** il Contrasto. Si guardano grigio / bianco e la somma dei primari pieni:

| | `film-1`, Contrasto 50 (MISURATO) | TV fedele |
|---|---|---|
| Grigio / bianco | 0,367 | 0,218 |
| Somma | 1,61 | 1 |

*   Se tutti e due si avvicinano alla TV fedele, il Contrasto riduce lo schiarimento. Se restano uguali, abbassa solo tutta l'immagine. Si guarda anche di quanto scende il bianco.
*   Non prova da solo che sia il tone mapping dinamico, e vale solo con local dimming Basso.
*   Non cambia la scelta della sezione 3d e nessuna soglia. Alla fine il Contrasto di Film torna a 50.
*   "ST.2084 a −3", altro consiglio degli stessi utenti, è una prova a parte: una cosa alla volta.

**Esito (2026-12-20): il Contrasto 38 riduce lo schiarimento di Film solo in parte.** Film HDR non torna utile come riferimento per la luce.

| Film HDR (MISURATO) | Contrasto 50 | Contrasto 38 | TV fedele |
|---|---|---|---|
| Grigio / bianco | 0,367 | 0,317 | 0,218 |
| Somma al 100% | 1,607 | 1,507 | 1 |
| Somma al 50% | 2,250 | 2,135 | 1,435 |
| Luce del bianco a 203 nits | 1 | 0,84 | |

*   Il grigio si avvicina di circa un terzo, la somma di circa un sesto. Il bianco scende del 16%.
*   Film a 38 resta lontano da Gioco a 25: E 0,48 (a 50 era 0,58).
*   Una cattura sola: ripetibilità NON VERIFICATA. Se lo schiarimento sia il tone mapping dinamico resta NON VERIFICATO.
*   Il primo tentativo era per errore in **Gioco HDR** (segnalato dall'autore): è in `m5b-saturazione-hdr-scartate\gioco-contrasto-38`. Solo INFO, fuori programma: in Gioco, rispetto a 50, il bianco scende del 39%, il grigio sale da 0,275 a 0,303 e la somma fa 0,983. Poi l'autore ha riportato Gioco a Contrasto 50.

### 4. Soglie, scritte prima della misura

| ID | Prova | Soglia | Se non passa |
|---|---|---|---|
| H0 | Video 1 in Film, USB contro Xbox con Kodi | 203/100 e 400/203 entro il 2%; R/G e B/G a 203 entro l'1%; luce a 203 entro il 3% | ci si ferma finché non si capisce perché |
| S1 | Linearità di R, G e B tra tempi vicini, canali sopra il 3% del fondo scala | entro il 2%; al massimo 2 patch scartate su 12 | la cattura si rifà |
| S2 | Film due volte | E ≤ 0,010, nessuna patch oltre 0,020 | si rifà Film una volta, poi la serata non vale |
| S3 | Colore 23 contro 25 in Gioco | E ≥ 0,030 e almeno 3 volte S2; rosso, verde e blu al 100% più luminosi con 25 | **il metodo non vale, nessun valore scelto** |
| S4 | Bianco a 203 di Gioco contro Film | R/G e B/G entro l'1% | si tiene lo scatto più vicino e lo si scrive |
| S5 | Gioco col valore scelto contro Film | E ≤ il maggiore tra uno scatto e 0,05 | "il più vicino, ma non uguale a Film" |
| S6 | Curva PQ di Gioco, `curva-2` contro `curva-1` | ogni patch, divisa per quella a 203 della stessa cattura, entro il 3% (STIMATO) | si rivede il guadagno, decide l'autore |

*   S1–S5 sono quelle dell'ADR 0029, **non allargate** dopo il FAIL di S5 in SDR.
*   **Uno scatto** = E(23, 25) / 2, perché 24 non è obbligatorio.
*   **Scelta:** minimo della parabola di E² su tutti i valori misurati, con l'arrotondamento della sezione 8.5 del design.
    *   Se il minimo cade su un estremo o fuori dai valori misurati, si continua a misurare di 2 in 2 (27, 29… oppure 19, 17…) finché sta **tra** due valori misurati. Sostituisce la regola dell'SDR, che provava un valore in più: in HDR il valore giusto potrebbe essere anche 27 o 28. Conta il minimo **arrotondato allo scatto**: 21,2 cade su 21, quindi si misura anche 19.
    *   Se la parabola non ha un minimo e la E più bassa è a un estremo, si continua da quella parte.
    *   Il valore scelto, se non è già stato misurato, si misura.
*   S6 confronta Gioco con sé stesso: dice che il guadagno non ha rovinato la curva, non che la curva è giusta. Si giudica sul verde, come tutte le curve misurate finora; rosso e blu sono INFO.

### 5. Se le patch al 50% restano lontane anche in HDR

**Cosa è successo in SDR** (MISURATO):

| Colore in Gioco | 20 | 21 | 22 | 23 | 25 |
|---|---|---|---|---|---|
| E100 | 0,037 | 0,036 | 0,049 | 0,072 | 0,139 |
| E50 | 0,063 | 0,063 | 0,063 | 0,066 | 0,088 |

**Regola di lettura, decisa adesso.** Il caso si ripete se E50 resta sopra 0,05 e, tra i due valori di Colore con E più bassa, cambia meno di 0,010.

1.  **La scelta del Colore resta valida.** In SDR il minimo con tutte le patch (20,9) e quello con le sole patch al 100% (20,9) coincidono. In generale però un errore che Colore non muove può spostare il minimo: su catture finte con E50 a 0,07 lo sposta di circa mezzo scatto. Per questo lo script scrive sempre i due minimi separati; la scelta resta quella su tutte le patch.
2.  **S5 sarà quasi certamente FAIL, e resta FAIL.** Con E50 a 0,063, E sta sotto 0,05 solo se E100 è al massimo 0,032; in SDR il migliore è stato 0,036. La soglia non si cambia e le patch al 50% non si tolgono dal conto. Si scrive: "colori pieni vicini a Film, colori poco saturi no".
3.  **Non si compensa con Colore o Tinta.** Si scrive quali colori restano lontani, in quale canale e con che segno, accanto agli stessi numeri SDR.
4.  **Confronto con l'SDR:**
    *   **stessi colori e stesso segno:** è un indizio di una causa comune a Gioco nei due formati, per esempio un trattamento dei colori poco saturi. Non una prova: può venire anche dal metodo, che è lo stesso;
    *   **solo in HDR, o con segno diverso:** i sospetti sono la curva PQ e la conversione da BT.2020. Se E50 scende sotto 0,05 cambiando solo la correzione con q, il risultato dipende dalla correzione e non si attribuisce ai colori;
    *   **in SDR sì e in HDR no:** la causa SDR non è generale. Candidata la gamma diversa (2,2 contro 2,4), che in HDR non c'è.
5.  Se invece E50 cambia con Colore ma il suo minimo dista più di 2 scatti da quello di E100, Colore scelto è un compromesso: si scrivono tutti e due i minimi.

Ogni causa resta NON VERIFICATA finché una prova a parte non cambia solo quella.

## Conseguenze

*   Lo script non può sapere se la TV era in HDR: lo dice solo il controllo dell'autore.
*   Il risultato dice "vicino a Film HDR", mai "colore giusto". Film HDR dipende dalla regolazione a occhio del punto 2, che con le barre al 30% può sbagliare di circa uno scatto (STIMATO).
*   **Vale solo con local dimming Basso.** Le misure HDR vecchie in Film non si confrontano con queste se il local dimming era diverso o non è annotato: nella M5 (`docs/validation/m5.md`) era Alto.
*   Vale per questa TV, a 203 nits e con Kodi. Per i giochi HDR è solo probabile: hanno altri metadati e altri livelli.
*   **Le barre al 30% sono meno sensibili.** In solo blu, un errore di Colore del 4% (circa uno scatto, ipotesi) cambia il blu rispetto al bianco del 4,5% in luce; con i canali a zero sarebbe il 23%. Per 2 gradi di Tinta la differenza tra magenta e ciano è il 7,6% invece del 42% (calcolato a 203 nits).
*   **Le barre non si annullano mai del tutto.** I codici a 10 bit lasciano tra bianco, blu, ciano e magenta differenze di luce fino allo 0,7% nel file a 203 e al 2,2% in quello a 100. Se la TV mostra il blu dopo la conversione in P3 si aggiunge fino a circa l'1,6% (calcolato; come lo fa la TV è NON VERIFICATO). Si cerca quindi lo scatto con il lampeggio **minore**, non la sua scomparsa: è un motivo in più per preferire il file a 203.
*   I codici a 10 bit spostano la luce di un canale acceso fino a circa l'1,2% (calcolato). Film e Gioco vedono gli stessi codici, quindi nel confronto si annulla.
*   `gen.py` e `verify.py` imparano i disegni a rettangoli. I video 0–12 restano identici byte per byte.

## Alternative

*   **Convertire il file di AVS Forum:** respinta dall'autore. È SDR e di altri.
*   **Barre con i canali spenti a zero:** respinta dall'autore, perché sono colori BT.2020 puri. Sarebbero circa 5 volte più sensibili.
*   **Un ID nuovo (15):** respinta. Toglierebbe all'app l'ultimo ID libero.
*   **Distinguere i video dal nome della cartella:** respinta. Un errore dell'autore passerebbe senza avviso.
*   **Alzare S5 o togliere le patch al 50%:** respinta, sarebbe una soglia scelta dopo aver visto i dati (ADR 0015).

## Punti approvati dall'autore (2026-12-19)

1.  Tre valori di Colore obbligatori (21, 23, 25) invece di cinque, più quelli chiesti dalla regola della scelta.
2.  Bianco catturato dall'inizio del video invece che in pausa.
3.  Vale il Colore di Film trovato a 203 nits, se a 100 è diverso.
4.  S6 sulla curva PQ con il limite del 3%.
5.  La regola di lettura della sezione 5.
