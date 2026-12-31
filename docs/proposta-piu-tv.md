# Proposta: dal QN90A a più TV possibili

*   **Stato:** **approvata dall'autore il 2026-12-20, con modifiche.** Le decisioni sono nell'ADR 0032, i valori SDR nuovi del QN90A nell'ADR 0033. La sezione 6 è aggiornata; dove il resto dice altro valgono gli ADR. **Dal 2026-12-22 vale l'ADR 0034:** niente nits nella prima release, LG più avanti, ADR 0033 superato
*   **Data:** 2026-12-20
*   **Richiesta dell'autore:** un metodo che funzioni su più TV possibili, con il minimo indispensabile prima della release. La serata di Gioco HDR (ADR 0031) resta pronta ed è l'ultima regolazione specifica del QN90A.
*   **Base:** codice di `core` e dell'app, ADR 0001–0031, `docs/validation/`. I conti nuovi sono fatti al PC su catture già esistenti; nessuna cattura nuova.

## In breve

1.  **La parte universale c'è già: la gamma SDR.** È un rapporto dentro la stessa cattura, quindi può fare a meno della calibrazione HDR. Proposta: è il cuore della prima release.
2.  **La parte HDR (nits) non è ancora universale.** Si pubblica con scritto "provata solo sul QN90A in Film".
3.  **Tutti i dati vengono da una TV e da un telefono.** Senza una seconda TV, "funziona su più TV" resta NON VERIFICATO. La prova della sezione 6 viene prima di scrivere altro codice.
4.  **Il primo ostacolo può essere il file video,** non la misura: molti lettori potrebbero rifiutarlo.

| Prima della release (minimo) | Dopo |
|---|---|
| Prova su una seconda TV (sezione 6), a partire dal file video | Regolazione guidata con il giudizio "migliorato" (sezione 5) |
| Gamma SDR senza calibrazione (sezione 2) | Scala lenta anche per la calibrazione HDR; seconda scala per 100 Hz (sezione 3) |
| Testi: niente QN90A nelle istruzioni, motivi giusti per lo sfarfallio, "vale per questa scena" | Spia della scena con una soglia (sezione 4) |
| README: cosa è provato, su quale TV, cosa no | Altri telefoni, picchi HDR sugli OLED, video 203, saturazione |

## 1. Cosa è universale e cosa no

### Già universale

*   **Il principio:** rapporti tra due luci sulla stessa TV, con lo stesso telefono fermo. Le formule della curva PQ e della gamma sono standard.
*   **Il video 12:** grigi alternati al bianco, così la deriva si annulla, e livello medio della scena fermo.
*   **Le difese:** preambolo con ID, durate, linearità, saturazione, "nessun numero se c'è un dubbio".
*   **Le etichette:** MISURATO e STIMATO.

Universale qui vuol dire "non contiene niente del QN90A". Che funzioni su un'altra TV è NON VERIFICATO.

### Dipende dalla TV, dal telefono o dal lettore

| Da cosa | Dove | Cosa succede altrove |
|---|---|---|
| **QN90A** | Film come riferimento; lista di controllo Samsung, che nomina "HDR Tone Mapping" (sul QN90A non c'è) e il QN90A stesso; esempio "TV QN90A"; "Cosa fare" che nomina Filmmaker | Istruzioni sbagliate o confuse |
| **QN90A** | Calibrazione HDR fino a 400 nits | Una TV che non ci arriva non si calibra (limite già scritto nell'ADR 0001) |
| **QN90A** | Video senza perdita, 4K, 10 bit, livello HEVC dichiarato 8.5 | [Sony](https://helpguide.sony.net/tv/nusltn2/v1/en-003/contents/TP1002006338.html) per i file MP4 elenca Main10 fino al livello 5.1. Sull'Xbox alcuni lettori li hanno già rifiutati. Se li leggono le altre TV: NON VERIFICATO |
| **Find X9** | Fattore 11,4 per scegliere i tempi; 15 RAW al secondo; limite basso del 3%; tempi da 8 a 133 ms | L'app rifiuta la scala della gamma se il telefono non arriva a quei tempi. Il resto è NON VERIFICATO |
| **Kodi** | Solo laboratorio: i video "per Kodi", i passi in `tools/v0` | Niente: né `core` né l'app dipendono da Kodi |
| **Xbox + VLC** | Tutte le gamme misurate finora passano da lì | La gamma è sempre quella di lettore + TV, e va detto |

### Le soglie, una per una

"1 + 1" vuol dire: dati presi solo sul QN90A con il Find X9.

| Soglia | Valore | Su cosa si basa | Altre TV e telefoni |
|---|---|---|---|
| Zona valida | 3%–80% | 1 + 1, 10 catture della v0 (ADR 0011) | Dipende dal telefono: da ricontrollare sui sensori più rumorosi |
| Pixel saturi | 0,1% | Scelta del progetto, provata nella v0 | Probabilmente va bene |
| Linearità | 2% | 1 + 1, 39 patch, massimo 1,20% (ADR 0012) | Vede anche parte dello sfarfallio (sezione 3) |
| Sfarfallio tra frame (CV) | 3% | 1 + 1, massimo 1,18% nella v0 e circa 2,0% in Film nella M5 | **Da solo non basta** (sezione 3) |
| Profilo per righe | 8 righe, grado 4 | 1 + 1; solo mostrato, non scarta | Dipende dal telefono |
| Riempimento | 3% | 1 + 1, un solo caso fuori centro (ADR 0013). Provvisoria | Debole: servono catture storte |
| Gradino pieno | 90% | 1 + 1 (ADR 0012) | Probabilmente va bene |
| Assestamento | 1 s | 1 + 1, lampo di accensione fino al +46% | **Dipende dalla TV:** in Gioco HDR dopo un secondo la luce sale ancora |
| Scala veloce | 4 tempi ×4, 2 validi | Calcolo più v0 | Tempi non adatti a 100 e 120 Hz |
| Sfalsamento dei frame | +3% | Idea; il Find X9 la ignora (MISURATO) | NON VERIFICATO |
| Centratura | 20%, K 12,5, fattore 11,4 | Norma ISO più 1 + 1: 11,2–11,6 fermo, 8,1 con un altro montaggio | **Dipende dal telefono.** Non entra mai nei nits |
| Copertura della misura | 150 nits al 50% | Scelta sul picco del QN90A, circa 36–3840 nits (STIMATO) | Le TV più luminose danno SATURO |
| Acceso | 10 nits | 1 + 1, 10 catture | Probabilmente va bene |
| Durate | 10% | 1 + 1. Provvisoria; nel video 12 arrivate al 7,4% | Dipende anche dal lettore: margine non largo |
| Rapporti PQ | 5% | 1 + 1, da −2,7% a +0,4% | Dice se la TV segue la curva: va bene così |
| Picco e sustained | 3 frame; 10 in 3 s; ultimi 5 s | Definizioni; minimo 22 frame nella v0 | Dipende dal ritmo del telefono |
| c cambiato, spettro diverso | 5% | Scelte, provvisorie. Solo avvisi | NON VERIFICATO |
| Ripetizioni | 3 | Definizione | Va bene |
| Tempi della gamma | 8,33 / 33,3 / 133,3 ms | Calcolo a 120 Hz più 1 + 1, CV massimo 0,35% al passo 2b | **Non adatti a 100 Hz** |
| Gamma: gradini e frame | 1 gradino, 10 frame | 1 + 1 (ADR 0024, 0027) | Dipende dal ritmo del telefono |
| Fronti | 10%, 0,2% del fondo scala, 3 frame, 0,2 s | 1 + 1, 16 catture al passo 2b (ADR 0026) | Una TV che cambia piano può perdere la sincronia: nessun numero, non uno sbagliato |

I limiti usati solo nelle serate del QN90A (saturazione, ADR 0029 e 0030; curva, ADR 0031) restano in `tools/v0` e non entrano nell'app.

## 2. Gamma SDR senza calibrazione HDR

**Sì, si può dare.** Gamma, rapporti col bianco e scarto dall'obiettivo non usano mai k. Lo dimostra già il passo 3: `core` e lo script danno le stesse gamme su 16 catture che non avevano una calibrazione della loro sessione. Oggi è `core` a rifiutarsi (`CALIBRAZIONE_ASSENTE`), e il pulsante Misura resta spento.

Vantaggi: un video solo invece di due, niente HDR, e funziona anche sulle TV che non arrivano a 400 nits.

| Cosa dipende oggi dalla calibrazione | Come sostituirlo | Si indebolisce? |
|---|---|---|
| **Riempimento** dei bianchi contro la patch a 203 | Contro gli 8 secondi di **schermo uniforme** all'inizio del video 12, stesso limite del 3%. In più i bianchi tra loro, per vedere se il telefono si muove | Al PC, 20 catture con il telefono centrato: da 0,9% a **2,6%** contro lo schermo uniforme; bianchi tra loro al massimo 0,31% (MISURATO). Passa, ma il margine è stretto. **Che veda un telefono storto è NON VERIFICATO:** serve una cattura storta apposta (sezione 6) |
| **Parametri della camera** uguali alla calibrazione | Uguali al primo frame della stessa cattura: `core` sa già farlo | No |
| **Soglia "acceso"** con k | Stima nominale, già usata per la calibrazione | No sul Find X9. Altri telefoni: NON VERIFICATO |
| **Copertura** mostrata prima del Play | Non si può sapere prima. Resta il motivo dopo: SATURO, SEGNALE_BASSO o SINCRONIA_PERSA | Si perde comodità, non sicurezza |
| **Nits del bianco**, bianco obiettivo, avviso sullo spettro | **Si tolgono.** Senza calibrazione niente nits, nemmeno STIMATI | No. Chi li vuole calibra, come oggi |
| **Linearità del telefono** | Già controllata dentro il video 12, su ogni coppia di tempi | No |

Il limite del 3% cambia riferimento: serve un ADR, dopo la prova della sezione 6 e prima del codice.

**Resta un limite:** la gamma è misurata solo sul verde. Se una TV colora i grigi scuri, verde e luce totale non coincidono. I rapporti rosso/verde e blu/verde di ogni grigio sono già nei risultati: si mostrano come INFO.

## 3. Sfarfallio a 100 Hz, a 120 Hz e sugli OLED

**Cosa si sa.**

*   Gli OLED non hanno PWM, ma secondo [RTINGS](https://www.rtings.com/tv/tests/motion/image-flicker) hanno un piccolo calo di luce a ogni aggiornamento dello schermo. Sugli LCD la frequenza cambia da TV a TV, e può cambiare con la luminosità.
*   In Filmmaker, sul QN90A, a 2,2 ms il CV era del 35%. Con i tempi multipli di 8,33 ms è sceso allo 0,33% (MISURATO).

**Un problema trovato adesso.** Nella misura delle finestre il Find X9 ripete i quattro tempi ogni 266,65 ms, cioè **31,998 periodi di 120 Hz** (MISURATO sui file della M5). Ogni tempo cade quindi sempre nello stesso punto dello sfarfallio. Il CV resta basso e il numero può essere sbagliato lo stesso. Il controllo di linearità ne vede una parte, perché tempi diversi darebbero luci diverse. Con tempi che coprono periodi interi il problema non c'è.

Quanto può oscillare la luce letta da un frame al variare della fase (STIMATO, simulazione senza la media del rolling shutter, quindi caso peggiore):

| Tempo | OLED a 120 Hz (calo ipotetico del 20%) | OLED a 100 Hz | LCD, PWM pieno a 120 Hz | LCD, PWM pieno a 100 Hz |
|---|---|---|---|---|
| 2,24 ms (calibrazione di oggi) | 11,5% | 13,8% | 200% | 200% |
| 8,33 ms | 0 | 3,7% | 0 | 40% |
| 10 ms | 2,6% | 0 | 33% | 0 |
| 50 ms | 0 | 0 | 0 | 0 |

**Nessun tempo sotto 50 ms va bene sia a 100 sia a 120 Hz.** Servono due scale, non una di compromesso.

**Proposta.**

1.  **Gamma:** resta la scala di oggi, giusta a 120, 240, 480 e 960 Hz. Per 100 Hz una seconda scala, **10 / 40 / 120 ms**. Non si chiede all'utente la frequenza: se esce BANDING, l'app propone di riprovare con l'altra. Si scrive prima della release solo se la seconda TV ne ha bisogno.
2.  **Calibrazione HDR:** passare alla scala lenta, con la regola del gradino singolo già usata nella gamma. Chiuderebbe il punto 4 dell'ADR 0023 e aprirebbe a Filmmaker e agli OLED. **Dopo la release:** tocca la parte più delicata e va rivalidata anche sul QN90A.
3.  **Finestre HDR oltre circa 1170 nits** (STIMATO, dipende dalla sessione): 8,33 ms satura e servono tempi brevi. Sugli OLED resta un problema aperto, NON VERIFICATO.
4.  **Prima della release, solo testi.** NON_LINEARE oggi dice "non dipende da te, è il telefono": con una TV che sfarfalla può essere falso. SATURO e BANDING devono nominare lo sfarfallio senza parlare del QN90A. README e app dicono che il punto 4 dell'ADR 0023 resta aperto, come l'ADR permette.

144 Hz e il 24p mostrato a 48 o 96 Hz sono fuori da entrambe le scale: lì decide il CV.

## 4. TV che cambiano luce con la scena

Il video 12 tiene ferma la scena apposta, quindi **non può accorgersi** se la TV cambia con la scena. Però il suo preambolo, un grigio su nero, può fare da spia. Si confronta con lo stesso grigio letto sulla curva, senza video nuovi.

Provato al PC su 20 catture del video 12 (MISURATO, ultimi 0,4 s dell'impulso da un secondo):

| Modalità | Grigio su nero rispetto alla curva |
|---|---|
| Film (1 cattura) | −2,6% |
| Gioco, local dimming Basso (18 catture) | da −19% a −35% |
| Gioco, local dimming Alto (1 cattura) | −22% |

La spia distingue bene le due modalità. Non dice il perché: può essere la scena oppure una TV lenta ad accendersi, perché l'impulso dura solo un secondo.

**Cosa dire all'utente:**

*   **Prima della release,** sempre: "Questa gamma vale per una scena di luminosità media. Con scene molto scure o molto chiare la TV può comportarsi in modo diverso."
*   **Dopo,** con una soglia decisa su almeno due TV: "Su sfondo nero questa TV mostra lo stesso grigio il 25% più scuro: cambia luce con la scena. La regolazione vale soprattutto per scene medie." È un avviso: non toglie il numero.
*   **Mai** dire quale funzione della TV lo causa.

Altri segnali già disponibili: bianchi che si spostano lungo il video (al massimo 0,45% finora) e prima metà della patch contro la seconda. Per l'HDR serve il video 203 (passo 4c del todo), dopo la release.

## 5. Regolazione guidata senza valori di marca

L'idea: l'utente cambia **un comando**, rimisura, e l'app dice "più vicino", "più lontano" o "non si distingue".

| Pro | Contro |
|---|---|
| Vale per ogni marca: nessun valore copiato dai forum | I comandi si influenzano: un passo alla volta può fermarsi su un risultato mediocre |
| È quello che abbiamo fatto a mano sul QN90A, e ha funzionato | Circa 4 minuti a giro: dieci prove sono 40 minuti |
| "Non si distingue" evita di inseguire differenze finte | Serve un limite di ripetibilità, che su altre TV non conosciamo |
| Nessun nit necessario | Un numero solo può migliorare mentre un grigio peggiora |

**Come la farei:**

*   Le prime due misure si fanno **senza toccare niente**: la loro differenza è il limite di quella TV, quella sera. Sul QN90A era 0,002 sulla gamma media.
*   Si confronta lo scarto medio dei grigi dall'obiettivo. "Migliorato" solo se il guadagno supera il limite e nessun grigio peggiora oltre il limite. Altrimenti si mostra quale peggiora.
*   L'app **non dice quale comando girare**. Lo stesso nome fa cose diverse da una marca all'altra.

**Quando: dopo la release.** Il giudizio è una regola nuova, con soglie da provare su almeno due TV. Prima basta quello che è già nel passo 4: Rimisura, con lo scarto di ogni grigio dall'obiettivo.

Oggi i consigli automatici sono un non-obiettivo (`design-m5b.md`). Propongo di tenerlo così: "è migliorato" è una misura, "gira questa manopola" è un consiglio. Solo il primo può entrare.

## 6. Prova minima su una seconda TV

**La TV è una vecchia LG solo SDR,** con la stessa Xbox e VLC via HDMI. Criteri, regola di T4 e lettura dei risultati sono nell'ADR 0032, sezione 3; i passi in `tools/v0/README.md`, sezione 9. Cosa è cambiato rispetto alla prima versione:

| ID | Prima | Adesso |
|---|---|---|
| T0 | video dalla chiavetta, copia HEVC 5.1 | Xbox con VLC; la copia 5.1 non serve |
| T4 | se le scale sono diverse entra la seconda | decide una cattura a 50 e 100 ms |
| T7 | video 1 in HDR | **non si fa**, la LG non ha l'HDR |
| T1, T2, T3, T5, T6, T8 | | invariati |

**La LG non è un OLED.** Anche se passa tutto, gli OLED restano NON VERIFICATI.

**Durata (STIMATO):** 6 catture, circa 30 minuti, più 30 di riscaldamento, in cui si monta anche il telefono.

### Video SDR per la release: H.264, 1080p, 8 bit (solo proposta)

Il video 12 è HEVC 4K a 10 bit senza perdita: il formato che più facilmente una TV rifiuta. H.264 High, livello 4.0, 8 bit è molto più comune. Che le TV lo aprano dalla chiavetta è comunque NON VERIFICATO.

**È un video nuovo, non una copia.** Molti codici del 12 non sono multipli di 4: arrotondarli tenendo i valori vecchi sbaglierebbe la gamma di un grigio fino a 0,016. Con codici propri scritti nel manifest l'errore non c'è, perché la gamma si calcola sul codice vero.

| Livello | Codice a 10 bit | Codice a 8 bit | Sfondo a 8 bit | Segnale vero a 8 bit |
|---|---|---|---|---|
| bianco | 940 | 235 | 89 | 100% |
| 90% | 852 | 213 | 97 | 89,95% |
| 80% | 765 | 191 | 103 | 79,91% |
| 70% | 677 | 169 | 108 | 69,86% |
| 60% | 590 | 148 | 112 | 60,27% |
| 50% | 502 | 126 | 116 | 50,23% |
| 40% | 414 | 104 | 118 | 40,18% |
| 30% | 327 | 82 | 120 | 30,14% |
| 20% | 239 | 60 | 120 | 20,09% |
| nero | 64 | 16 | 122 | 0% |

Schermo uniforme iniziale: 116 invece di 466.

*   **Luminosità media della scena:** tra 17,8% e 18,2%, contro circa il 18,0% del video 12 (calcolo con gamma 2,2). Basta? Da provare.
*   **Provato sul PC** (un secondo per segmento, 480 fotogrammi, `crf 12`): tutte le patch e gli sfondi escono **esatti**, anche con la compressione normale. Serve il filtro `setparams`: senza, ffmpeg converte i colori e 216 fotogrammi escono sbagliati di un codice (stessa trappola dell'ADR 0029).
*   **ID:** resta libero solo il 15 (13 e 14 sono prenotati). Usarlo qui chiude la lista. In alternativa, dopo la release si libera un numero dei video 5–11.
*   **Prima di pubblicarlo:** video 12 e video nuovo uno dopo l'altro, sulla LG o sul QN90A. Va bene se la gamma media è entro 0,02 (C1) e ogni grigio entro 0,05 (lo scarto dovuto ai codici diversi è già nel calcolo). Il limite per grigio è una proposta, da approvare.
*   **Se approvato prima della LG** si prova nella stessa serata con una cattura in più, circa 4 minuti.

## Dove non sono d'accordo

1.  **"Più TV possibili" non basta: conta anche il telefono.** Abbiamo un solo telefono e alcune soglie dipendono più da lui che dalla TV. Prima della release non lo risolviamo, ma va scritto nel README.
2.  **La serata di Gioco HDR non deve venire prima.** Migliora la tua TV, ma non sposta la release. Se c'è una sera sola, la userei per la seconda TV.
3.  **Le prove R1–R8 della M5b sono quasi tutte sul QN90A e sull'Xbox.** Le sposterei dopo la release. Prima terrei solo i criteri B che servono alla gamma (B1, B2 e la parte del video 12 in B5). Se la Curva PQ esce nella prima release, servono anche B4 e il resto di B5.
4.  **Non mostrerei mai nits STIMATI senza calibrazione,** nemmeno con un avviso. È l'errore del prototipo.

## Cosa NON è verificato

*   Tutto ciò che riguarda una TV diversa dal QN90A e un telefono diverso dal Find X9.
*   Che il riempimento contro lo schermo uniforme veda un telefono storto.
*   Che le altre TV aprano i video senza perdita, o la copia con il livello 5.1.
*   Le percentuali di sfarfallio: sono una simulazione con un calo ipotetico. La frequenza vera del QN90A non è misurata in hertz.
*   Che il limitatore di luminosità degli OLED resti fermo con la scena al 18%.

## Decisioni dell'autore (2026-12-20)

1.  Prima release sulla gamma SDR senza calibrazione: **sì**. I nits solo come "sperimentale, provato solo sul QN90A in Film" accanto a ogni numero, nell'app e nel CSV; se non è chiaro, fuori.
2.  Regolazione guidata dopo la release, con "migliorato / peggiorato / non si distingue": **sì**.
3.  Prove R1–R8 dopo la release: **sì, e anche la Curva PQ**.
4.  Seconda TV: **vecchia LG solo SDR**, con la stessa Xbox e VLC.

**Ancora da decidere:** se fare il video H.264 a 8 bit, e se prima della LG.
