# Prova senza app (v0)

La v0 risponde con numeri alle domande di G1 (`docs/design.md`) prima di scrivere l'app vera. Una piccola app usa e getta riprende la TV in RAW e scrive un CSV; `analyze_dng.py` legge i CSV e i DNG e dà PASS o FAIL per ogni domanda. Il risultato finale va in `docs/validation/`.

Telefono e TV: Oppo Find X9 (camera 2) e Samsung QE50QN90A. Ogni giorno si fanno **tre catture**, per **tre giorni diversi**.

## 0. Già fatto in M0

La TV entra in HDR10 con i nostri video dalla chiavetta USB: badge HDR visto il 2026-12-08, senza sovrimpressioni sulla patch.

## 1. Impostazioni della TV

Valgono per tutti e due i video della v0 (`1-calibrazione.mp4` e `2-misura-hdr10.mp4`), tutti e tre i giorni. I nomi dei menu possono cambiare con la versione del software della TV.

| Impostazione | Valore |
|---|---|
| Modalità immagine | Film (Movie); scritta Filmmaker fino alla correzione dell'autore del 2026-12-15 |
| HDR Tone Mapping | Statico (oppure Off) |
| Contrast Enhancer | Off |
| ST.2084 | 0 |
| Luminosità | al massimo |
| Risparmio energetico | Off |
| Sensore di luce ambientale | Off |

Ogni giorno:

*   accendi la TV almeno 30 minuti prima della prima cattura, così la luminosità si stabilizza;
*   spegni le luci della stanza e chiudi le tende;
*   non cambiare nessuna impostazione tra un giorno e l'altro. Se la TV si aggiorna da sola, annotalo.

## 2. Il supporto del telefono, con cose di casa

**Obiettivo:** l'obiettivo principale del telefono sta al centro del rettangolo luminoso, parallelo allo schermo, a 1–3 cm da esso (meglio 2 cm), fermo per tutto il video. **Niente tocca lo schermo.**

**Ti serve:**

*   una sedia o uno sgabello e una pila di libri, oppure una scatola robusta, per arrivare all'altezza del centro dello schermo;
*   un libro rigido con la copertina dura, da tenere in piedi;
*   due elastici grandi;
*   un righello;
*   nastro di carta (quello da imbianchino), solo per segnare le posizioni sui mobili, **mai sullo schermo**.

**Trova l'obiettivo principale.** Apri la fotocamera normale del telefono, in modalità foto 1×, e copri gli obiettivi uno alla volta con un dito: quello che fa diventare nera l'immagine è il principale. È quello che usa l'app della v0.

**Montaggio:**

1.  Metti la sedia davanti alla TV e la pila di libri sopra, finché il libro in piedi arriva all'altezza del centro dello schermo.
2.  Metti in piedi il libro rigido sulla pila, con la copertina parallela allo schermo.
3.  Fissa il telefono alla copertina con i due elastici, con il dorso (le fotocamere) verso la TV. Gli elastici non devono passare sopra gli obiettivi.
4.  Collega il cavo USB **prima** di avvicinare il tutto alla TV, e lascialo morbido: non deve tirare il telefono.
5.  Spingi la sedia verso la TV finché tra l'obiettivo e lo schermo restano circa 2 cm. Per misurare, guarda di lato con il righello tenuto in verticale accanto al telefono, senza appoggiarlo allo schermo.
6.  Controlla che sia parallelo: la distanza dallo schermo del bordo sinistro e del bordo destro del libro deve essere uguale.

**Centratura.** Avvia `1-calibrazione.mp4` e mettilo in pausa quando compare il primo rettangolo grigio al centro, dopo circa 25 s. Sposta la sedia (non il telefono) finché l'obiettivo principale sta al centro del rettangolo. Il rettangolo è largo circa 35 cm, quindi basta stare nella sua metà centrale. Poi ferma il video: il lettore lo fa sempre ripartire dall'inizio.

**Per ritrovare la stessa posizione nei giorni dopo:** segna con il nastro di carta gli angoli della sedia sul pavimento e il bordo del libro sulla pila. Usa sempre gli stessi libri. Se la posizione cambia, la stabilità tra i giorni lo mostra.

**Durante il video** non toccare niente e non passare tra la TV e il telefono. Sul telefono, in piccolo, compare "In cattura: N s" con i secondi che mancano; alla fine compare "Finito". Spesso lo schermo non si vede dalla TV: premi Play quando Claude scrive in chat "PLAY ORA", o subito dopo aver lanciato tu il comando.

## 3. Le tre catture di ogni giorno

L'app si avvia dal PC con il cavo USB. I comandi sono per PowerShell, nella cartella del progetto. La prima volta (o dopo un aggiornamento dell'app):

```powershell
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
$adb = "$env:ANDROID_HOME\platform-tools\adb.exe"
.\gradlew -p tools/v0/capture assembleDebug
& $adb install -r -g tools\v0\capture\build\outputs\apk\debug\v0-capture-debug.apk
```

`-g` concede il permesso della fotocamera. Subito dopo un'installazione, il sistema del telefono può chiudere l'app al primo avvio: se compare "chiusa" dopo un secondo, rilancia lo stesso comando. Nei comandi di cattura `-S` chiude l'app prima di riaprirla: senza, una cattura lanciata mentre sul telefono c'è ancora la schermata "Finito" della precedente non parte.

**Il ritmo di ogni cattura:** prepari la TV con il video fermo all'inizio, lanci il comando, e premi Play sulla TV entro circa 15 secondi.

| Cattura | Video | Tempi (ms) | Durata | DNG |
|---|---|---|---|---|
| `calibrazione` | `1-calibrazione.mp4` | 3.4, 6.8, 13.6, 27.2 | 130 s | uno ogni 31 frame |
| `linearita` | `1-calibrazione.mp4` | 6.2, 8.4, 11.3, 15.3, 20.6, 27.9, 37.7, 50.9 | 130 s | nessuno |
| `misura` | `2-misura-hdr10.mp4` | 1.25, 4.4, 15, 50 | 250 s | uno ogni 31 frame |

```powershell
$app = "io.github.sr3diaz.tvnitsmeter.v0capture/.CaptureActivity"
# calibrazione
& $adb shell am start -S -n $app --es times "3.4,6.8,13.6,27.2" --ei seconds 130 --ei dng_every 31
# linearita
& $adb shell am start -S -n $app --es times "6.2,8.4,11.3,15.3,20.6,27.9,37.7,50.9" --ei seconds 130
# misura
& $adb shell am start -S -n $app --es times "1.25,4.4,15,50" --ei seconds 250 --ei dng_every 31
```

I tempi vengono dal giorno 1 (2026-12-09) e servono solo a scegliere le esposizioni, mai a calcolare i nits. Le catture durano più dei video per lasciare tempo di premere Play; quello che la TV mostra dopo il video lo script lo ignora. Tempi fino a 50 ms: il telefono resta a 15 frame al secondo (provato).

*   **calibrazione:** scala ×2; le patch a 100, 203 e 400 nits hanno almeno due gradini pieni ciascuna, lontani dal 3% e dall'80% (ADR 0011);
*   **linearità:** la patch a 203 resta nella zona valida per tutti gli 8 tempi, su 8,2 volte di escursione;
*   **misura:** le finestre (circa 500–1000 nits STIMATI) e la patch di controllo a 203 hanno due gradini pieni ciascuna; il tempo da 1,25 ms dà i DNG per il banding.

Il numero dispari di DNG (31) fa salvare tutti e quattro i tempi della raffica. Se lo script segnala `SEGNALE_BASSO` o `SATURO` sulle patch, i tempi si ricalcolano dopo il giorno 1.

**La prima cattura `misura` è una prova** (fatta il giorno 1: l'app ha retto 250 s, 0 errori). Copiala in `out\v0-prova\<data>\misura` invece che in `out\v0\` e analizzala da sola (`python tools\v0\analyze_dng.py out\v0-prova`). Va bene se lo script esce con 0 o 1, la cattura risulta `OK` (non `SINCRONIA_PERSA`) e in fondo al `frames.csv` ci sono `# failures=0`, `# orphans=0` e `# stop=Finito`: allora spostala in `out\v0\<data>\misura`. Altrimenti non conta come giorno di misura: annota cosa è successo e rifai la cattura.

## 4. Copia sul PC

Dopo **ogni** cattura copia l'ultima cartella del telefono nella cartella del giorno, con il nome della cattura. I dati grezzi stanno in `out\v0\`, che git ignora: circa 4 GB al giorno.

```powershell
$dir = "/storage/emulated/0/Android/data/io.github.sr3diaz.tvnitsmeter.v0capture/files"
$last = (& $adb shell ls $dir | Select-Object -Last 1).Trim()
New-Item -ItemType Directory -Force "out\v0\2026-12-09" | Out-Null
& $adb pull "$dir/$last" "out\v0\2026-12-09\calibrazione"
```

Cambia la data e il nome (`calibrazione`, `linearita`, `misura`). Quando le tre cartelle del giorno sono sul PC, puoi liberare il telefono. Il comando cancella **solo** le catture dell'app della v0:

```powershell
& $adb shell rm -r "$dir/*"
```

## 5. Analisi

```powershell
.venv\Scripts\python tools\v0\analyze_dng.py out\v0 --csv docs\validation\v0-2026-12-11.csv
```

Lo script legge tutte le sessioni in `out\v0\`. Una **sessione** è una cartella `AAAA-MM-GG` o `AAAA-MM-GG-<nome>` (per esempio `2026-12-09-s2`): dentro, il telefono non si tocca mai. Le catture ripetute si chiamano `calibrazione-2`, `calibrazione-3`; dopo un rimontaggio si apre una sessione nuova (ADR 0010: la calibrazione vale solo per la sua sessione). Per ogni patch stampa la durata, lo scarto tra i quadranti, il CV, S e i frame validi nei primi 3 s, poi la tabella delle domande di G1:

| Domanda | PASS se |
|---|---|
| HDR10 dalla chiavetta | badge HDR visto (M0, a mano) |
| Linearità | pendenza log-log tra 0,98 e 1,02 e residui sotto il 2%, su almeno 8 volte di escursione dei tempi |
| Rapporti | 203/100 e 400/203 entro il 5% di 2,039 e 1,971 |
| Banding | sotto il 10% ai tempi da 0,1 a 2 ms, e CV sotto il 3% |
| Sfarfallio agganciato | tempi corti e tempi da 10 ms in su entro il 2% sulla stessa patch |
| Frame rate | almeno 10 frame validi nei primi 3 s di ogni patch |
| Ripetibilità nella sessione | S_203 tra 2–3 calibrazioni di fila, telefono mai toccato: (massimo − minimo) / media sotto il 3% (ADR 0010) |
| Rimontaggio | nessun PASS: riga INFO con lo scarto di S_203 tra una sessione e la successiva, dopo aver tolto e rimesso il telefono |

Uscita: 0 tutto PASS, 1 almeno una domanda FAIL o MANCA, 2 impossibile eseguire. Una domanda è MANCA quando i dati non bastano, per esempio la ripetibilità con una calibrazione sola. Le righe INFO non contano per l'uscita.

**CSV dell'app (da M3).** Lo script legge anche i CSV dell'app vera (`calibrazione-<data>.csv` nella cartella privata). Si scaricano con `adb exec-out run-as io.github.sr3diaz.tvnitsmeter cat files/<nome>.csv > out\m3\<sessione>\calibrazione\frames.csv` e si analizzano come le catture della v0. L'app non scrive DNG, quindi le domande sul banding dei DNG restano MANCA; ISO e apertura li prende dalle colonne.

Sono MISURATI i rapporti, il CV, il banding e la dispersione; lo script non stampa nits. Il CSV di `docs/validation/` riporta anche i nits STIMATI (rapporto × 203,7), con l'ipotesi che la TV mostri 203,7 nits correttamente in Filmmaker.

## 6. Saturazione SDR (M5b, ADR 0029)

Metodo, ordine e soglie: `docs/design-m5b.md`, sezione 8. Il video è `0-saturazione-sdr.mp4`, solo per laboratorio:

```powershell
.venv\Scripts\python patterns\gen.py --manifest tools\v0\saturazione.json --out out\m5b-v0-saturazione
.venv\Scripts\python patterns\verify.py --manifest tools\v0\saturazione.json out\m5b-v0-saturazione
```

Impronta SHA-256 del video verificato il 2026-12-19: `139ddf731505de0aa2da34236c72c994e9722717bf6ee088790351ec20c7a584`.

**Versione H.264 a 8 bit, per la LG** (ID 0 versione 8, ADR 0057): stessi comandi con `tools\v0\saturazione-h264.json`, file `0-saturazione-sdr-h264.mp4`, sha256 `80bc836dcabe4893fb0f78fc8fff51810f39b7146773d5942697910565a8b8a2`. HEVC e H.264 non si mescolano nella stessa cartella: il confronto sul colore è NON VERIFICATO.

Catture, sempre con gli stessi tempi e il video che parte entro 15 secondi:

```powershell
# video intero: saturazione, oppure video 12 per la gamma
& $adb shell am start -S -n $app --es times "8.333,33.333,133.333" --ei seconds 185
# bianco: video in pausa sul primo bianco (10 s); se la pausa lascia scritte, solo l'inizio del video (60 s)
& $adb shell am start -S -n $app --es times "8.333,33.333,133.333" --ei seconds 10
& $adb shell am start -S -n $app --es times "8.333,33.333,133.333" --ei seconds 60
```

Ogni cattura va in `out\m5b-saturazione\<nome>`:

| Nome | Cattura |
|---|---|
| `film-1`, `film-2` | Film con Colore 25, all'inizio e alla fine (`film-3` se si rifà) |
| `bianco-1`, `bianco-2`, … | bianco al 75% in Gioco; la prima **prima** di toccare il guadagno |
| `gioco-23`, `gioco-25`, `gioco-20`, … | Gioco con quel valore di Colore |
| `gamma` | video 12 in Gioco, alla fine |

Una cattura da rifare si sposta in `out\m5b-saturazione-scartate\`. Lo script si può lanciare dopo ogni cattura: dice cosa manca.

```powershell
.venv\Scripts\python tools\v0\m5b_saturazione.py out\m5b-saturazione
```

## 7. Saturazione HDR (M5b, ADR 0030)

### I video

Non pubblicati. `saturazione-hdr.json` ha ID 0 e versione 2: lo script della saturazione SDR, che vuole la versione 1, lo rifiuta.

```powershell
.venv\Scripts\python patterns\gen.py --manifest tools\v0\saturazione-hdr.json --out out\m5b-v0-saturazione-hdr
.venv\Scripts\python patterns\verify.py --manifest tools\v0\saturazione-hdr.json out\m5b-v0-saturazione-hdr
.venv\Scripts\python patterns\gen.py --manifest tools\v0\barre-hdr.json --out out\m5b-v0-saturazione-hdr
.venv\Scripts\python patterns\verify.py --manifest tools\v0\barre-hdr.json out\m5b-v0-saturazione-hdr
```

I video per Kodi (ADR 0030, sezione 3b) hanno le stesse immagini degli originali e un mastering sbagliato apposta: **solo con Kodi, mai dalla USB**.

```powershell
.venv\Scripts\python patterns\gen.py --manifest tools\v0\calibrazione-kodi.json --out out\m5b-v0-kodi
.venv\Scripts\python patterns\verify.py --manifest tools\v0\calibrazione-kodi.json out\m5b-v0-kodi
.venv\Scripts\python patterns\gen.py --manifest tools\v0\video-kodi.json --out out\m5b-v0-kodi
.venv\Scripts\python patterns\verify.py --manifest tools\v0\video-kodi.json out\m5b-v0-kodi
```

Con ffmpeg 9 `verify.py` dà **due errori previsti**, `max_luminance` e `min_luminance` mancanti: quella versione scarta un massimo sotto i 5 nits. Il controllo non si allenta. Il 2026-12-19 si è verificato a parte, per tutti e cinque, che nel file c'è scritto 1000 (filtro `trace_headers`) e che i fotogrammi sono identici a quelli dell'originale (`framemd5`). Impronte SHA-256:

*   `0k-saturazione-hdr-kodi.mp4`: `bd71f66997d2be886855fc935fa920f1029d36b63255a1e4940693e06502bf63`
*   `1k-calibrazione-kodi.mp4`: `d6a7350ac07f214ed81b750d195cad78c0b3d6ca58c295a5b84ceefb3f2aa865`
*   `5k-scala-pq-kodi.mp4`: `86aa880b9adb7ac7c592ca45e4913a97d0e5b2c3631b7e39d3c02009ec04a3a1`
*   `barre-hdr-100-kodi.mp4`: `203699078e51276ec0527fe8fd375d74ed8055f6f905c89e7d4db63f2d4a0b47`
*   `barre-hdr-203-kodi.mp4`: `33982de493fede00f510a81354dd9abab1d5c3b18e9cdd9a92ee36fe65908288`

Impronte SHA-256 dei file verificati il 2026-12-19:

*   `0-saturazione-hdr.mp4`: `1e89b4aeb57425541699905c3bbd2ea5a564ad75a53326ff84447a708fae73fe`
*   `barre-hdr-100.mp4`: `a2fc0655e88a927f52af7297bdbb191230239b9242d8f34e502bab20fec33ddc`
*   `barre-hdr-203.mp4`: `9299c4a2d98c568d1a95a2b15406fb3dafc70014fdffcb2327d337ae25a65170`

### I passi della serata

Metodo, ordine e soglie: ADR 0030. I comandi si incollano in PowerShell, nella cartella del progetto.

**Ogni cattura si fa così:**

1.  Avvia il video da Kodi e mettilo subito **in pausa nel nero iniziale** (dura 10 secondi).
2.  Apri il menu della TV: deve esserci **ST.2084** (non BT.1886) e la modalità giusta. Chiudi il menu.
3.  Lancia il comando. Quando scrive `PLAY ORA` fai ripartire il video entro 15 secondi.
4.  Dopo l'ultima patch lo schermo resta nero per 5 secondi: metti **in pausa lì**, prima che il video finisca. Nelle catture `bianco` da 60 secondi il video va ancora: metti in pausa quando il comando scrive `cattura copiata`.
5.  Aspetta `cattura copiata`, poi riapri il menu: ancora ST.2084 e modalità giusta? Se no, la cattura si rifà.

Se il comando scrive `DA RIFARE`, o se il controllo finale non va, sposta la cartella in `out\m5b-saturazione-hdr-scartate\` e ripeti. Il telefono non si tocca mai.

**I valori SDR scritti in questa sezione (13 / 38 / 21) sono di nuovo quelli di riferimento (ADR 0034).**

**Serata ferma (ADR 0030, sezione 3c): i passi da 10 a 26 non si fanno.** Al loro posto la sezione 3d, in Gioco HDR con `0k-saturazione-hdr-kodi.mp4`: Colore 23, controllo dei valori di Gioco SDR, Colore 27, Colore 25 ripetuto, con `cattura.py out\m5b-saturazione-hdr-gioco\gioco-<Colore> 185`. Analisi: `.venv\Scripts\python tools\v0\m5b_somma_hdr.py out\m5b-saturazione-hdr-gioco --prima out\m5b-saturazione-hdr-prove\gioco-0k`

**Prima di misurare:**

1.  TV accesa da 30 minuti, telefono montato e centrato, cavo collegato. Il telefono deve comparire come `device`: `& "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" devices`
2.  Xbox: 24 Hz **disattivati**. Kodi: 60 Hz, metodo di rendering Pixel shader, scaler HQ 0%, "Regola modalità HDR dello schermo" accesa. Non si cambiano più.
3.  Foto di **Gioco SDR**: Contrasto 13, Luminosità 38, Dettaglio ombre −1, BT.1886 0, Colore 21, guadagno R0 V−11 B−13. Foto anche di Film SDR.
4.  Foto di **Film HDR** e **Gioco HDR**, compresi i 2 punti. Nei due: Spazio colore **Auto**, stesso Tono colore, local dimming **Basso**, funzioni automatiche spente. Local dimming resta Basso fino a `film-2`: il risultato vale solo così, e una cattura con un altro valore si rifà.

**Kodi contro USB:**

5.  Film, local dimming **Basso** controllato nel menu, `1-calibrazione.mp4` dalla **USB della TV**: `.venv\Scripts\python tools\v0\cattura.py out\m5b-saturazione-hdr\usb 100`
6.  Film con le stesse impostazioni, local dimming **Basso** ricontrollato su questo ingresso, `1k-calibrazione-kodi.mp4` dall'**Xbox con Kodi**: `.venv\Scripts\python tools\v0\cattura.py out\m5b-saturazione-hdr\kodi 100`
7.  Analisi, **H0 deve essere PASS**, se no ci si ferma: `.venv\Scripts\python tools\v0\m5b_saturazione_hdr.py out\m5b-saturazione-hdr`

**Film HDR:**

8.  Barre in Film da Kodi, solo blu: `barre-hdr-203-kodi.mp4`, poi `barre-hdr-100-kodi.mp4` come controllo. Si parte da Colore 25 e si cerca il lampeggio minore; se due scatti sembrano uguali vale il più vicino a 25. Tinta solo se il miglioramento è evidente. Poi spegni solo blu e non toccare più Film.
9.  Film, `0k-saturazione-hdr-kodi.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\m5b-saturazione-hdr\film-1 185`

**Gioco HDR, curva e bianco:**

10. Gioco, local dimming **Basso** controllato nel menu, `5k-scala-pq-kodi.mp4`, guadagno non ancora toccato: `.venv\Scripts\python tools\v0\cattura.py out\m5b-saturazione-hdr\curva-1 225`
11. Gioco, `0k-saturazione-hdr-kodi.mp4`, solo l'inizio: `.venv\Scripts\python tools\v0\cattura.py out\m5b-saturazione-hdr\bianco-1 60`
12. Analisi, leggi R/G e B/G di `bianco-1` rispetto a Film: `.venv\Scripts\python tools\v0\m5b_saturazione_hdr.py out\m5b-saturazione-hdr`
13. In Gioco HDR cambia il **guadagno** e metti **Colore 23**. Se `bianco-1` è già entro l'1% il guadagno non si tocca, ma Colore 23 si mette lo stesso.
14. **Controllo SDR, obbligatorio:** apri un video SDR in Gioco e confronta i valori con la foto del passo 3: guadagno ancora R0 V−11 B−13 e Colore ancora **21**. Se sono cambiati, rimettili e **fermati**.
15. Solo se il guadagno è cambiato, di nuovo in HDR, bianco dopo il guadagno: `.venv\Scripts\python tools\v0\cattura.py out\m5b-saturazione-hdr\bianco-2 60`
16. Analisi: `.venv\Scripts\python tools\v0\m5b_saturazione_hdr.py out\m5b-saturazione-hdr` Se R/G e B/G non sono entro l'1%, ritocca il guadagno e ripeti con `bianco-3`, fino a `bianco-6` al massimo. Poi il guadagno non si tocca più.

**Gioco HDR, Colore** (sempre `0k-saturazione-hdr-kodi.mp4`):

17. Colore **23**: `.venv\Scripts\python tools\v0\cattura.py out\m5b-saturazione-hdr\gioco-23 185`
18. Colore **25**: `.venv\Scripts\python tools\v0\cattura.py out\m5b-saturazione-hdr\gioco-25 185`
19. Analisi, **S3 deve essere PASS**, se no ci si ferma: `.venv\Scripts\python tools\v0\m5b_saturazione_hdr.py out\m5b-saturazione-hdr`
20. Colore **21**: `.venv\Scripts\python tools\v0\cattura.py out\m5b-saturazione-hdr\gioco-21 185`
21. Analisi: `.venv\Scripts\python tools\v0\m5b_saturazione_hdr.py out\m5b-saturazione-hdr` Se scrive `prima misurare Colore N`, misura N (cambia il numero nel nome, per esempio `gioco-27`) e ripeti questo passo, finché `SCELTA` dà un valore. Sarà `PROVVISORIA`, perché manca `film-2`.

**Chiusura:**

22. Gioco con il Colore scelto, `5k-scala-pq-kodi.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\m5b-saturazione-hdr\curva-2 225`
23. Film con il Colore del passo 8, `0k-saturazione-hdr-kodi.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\m5b-saturazione-hdr\film-2 185`
24. Analisi finale con il CSV (metti la data del giorno): `.venv\Scripts\python tools\v0\m5b_saturazione_hdr.py out\m5b-saturazione-hdr --csv docs\validation\m5b-AAAA-MM-GG-saturazione-hdr.csv`
25. Se `SCELTA` adesso dà un altro valore, misuralo e ripeti i passi 22 e 24 (sposta la vecchia `curva-2`).
26. **Controllo SDR finale:** Gioco SDR contro la foto del passo 3. Se è cambiato, rimetti i valori e segnalo nel report.

## 8. Curva, bianco e Colore di Gioco HDR (M5b, ADR 0031)

**Questa serata si fa dopo la release (ADR 0034).**

Video: `grigi-hdr-kodi.mp4` (scala di grigi) e `0k-saturazione-hdr-kodi.mp4`, **solo da Kodi**; `0-saturazione-sdr.mp4` per il bianco di Film SDR. I video dei grigi si generano con `patterns\gen.py --manifest tools\v0\grigi-hdr.json --out out\m5b-v0-grigi-hdr`; nel file per Kodi `verify.py` dà i due errori previsti della sezione 7. Le impronte sono nell'ADR.

**Ogni cattura si fa come nella sezione 7:** video in pausa nel nero iniziale, controllo del menu, comando, Play entro 15 secondi da `PLAY ORA`, pausa nel nero finale, di nuovo controllo del menu. In HDR il menu deve dire **ST.2084 con il valore giusto**, la modalità giusta e local dimming **Basso**. Una cattura da rifare si sposta in `out\m5b-curva-gioco-scartate\`, non si cancella. Se anche quella rifatta dà `luce non ferma`, **fermati**: il video ha segmenti troppo corti.

**Non si tocca mai:** Gioco SDR, Film SDR, Film HDR, Tono colore (Caldo2 in tutti e quattro), il telefono.

**Prima di misurare:**

0.  **Controllo della luce, prima dei 30 minuti.** Dopo lo standby questa serie di TV a volte resta con circa metà della luce (un utente di AVS Forum, NON VERIFICATO qui). Xbox e Kodi come al passo 2.
    *   Gioco HDR, `5k-scala-pq-kodi.mp4`, in pausa su una delle **ultime quattro patch** (da 1000 nits in su; con i video dei grigi la differenza può non vedersi, si fermano a 401).
    *   Local dimming da **Basso** ad **Alto**: la luce della patch deve aumentare chiaramente. Se aumenta, il controllo è passato.
    *   Se resta uguale o scende: tieni premuto il tasto di accensione del telecomando per più di 5 secondi, finché compare il logo, e ripeti il controllo. È un riavvio, **non** il ripristino di fabbrica, che cancellerebbe i quattro profili. Se non aumenta nemmeno dopo, **fermati**.
    *   Rimetti **Basso**. Da qui partono i 30 minuti e la TV non va più in standby. Al passo 3 guarda che anche Gioco SDR sia ancora a local dimming Basso.
1.  TV accesa da 30 minuti, contati dalla fine del passo 0, telefono montato e centrato. Deve comparire come `device`: `& "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" devices`
2.  SSD sull'Xbox, 24 Hz disattivati. Kodi: 60 Hz, Pixel shader, scaler HQ 0%, "Regola modalità HDR dello schermo" accesa.
3.  Foto di Gioco SDR e di Film SDR. **Valori di riferimento (ADR 0034, sezione 2).** Gioco SDR: Contrasto **13**, Luminosità **38**, Colore **21**, Dettaglio ombre **−1**, BT.1886 **0**, guadagno **R0 V−11 B−13**. Film SDR: Contrasto **43**, Luminosità **20**, Colore **25**, Dettaglio ombre **0**, BT.1886 **0**. Local dimming **Basso** e **Caldo2** in tutti e due.
4.  Controlla **Gioco HDR**: Contrasto 50, Colore 25, ST.2084 0, guadagno 0/0/0, local dimming Basso, Spazio colore Auto, "Gioco HDR" acceso.

**Bianco di Film:**

5.  Film SDR, `0-saturazione-sdr.mp4` (il menu dice BT.1886): `.venv\Scripts\python tools\v0\cattura.py out\m5b-curva-gioco\bianco-film-sdr 60`
6.  Film HDR, local dimming Basso, `grigi-hdr-kodi.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\m5b-curva-gioco\bianco-film-hdr 60`

**ST.2084** (Gioco HDR, `grigi-hdr-kodi.mp4`, cambia solo ST.2084):

7.  ST.2084 **0**: `.venv\Scripts\python tools\v0\cattura.py out\m5b-curva-gioco\st-0 215`
8.  Analisi; se scrive `FERMA` ci si ferma: `.venv\Scripts\python tools\v0\m5b_curva_hdr.py out\m5b-curva-gioco`
9.  ST.2084 **−1**: `.venv\Scripts\python tools\v0\cattura.py out\m5b-curva-gioco\st-1 215`
10. **Controllo di Gioco SDR, obbligatorio:** tutti i valori della foto del passo 3. Se qualcosa è cambiato, rimettilo e **fermati**.
11. Analisi; se scrive `FERMA`, o se dà già `SCELTA: OK`, −2 e −3 non si misurano: `.venv\Scripts\python tools\v0\m5b_curva_hdr.py out\m5b-curva-gioco`
12. ST.2084 **−2**: `.venv\Scripts\python tools\v0\cattura.py out\m5b-curva-gioco\st-2 215`
13. Analisi, come al passo 11: `.venv\Scripts\python tools\v0\m5b_curva_hdr.py out\m5b-curva-gioco`
14. ST.2084 **−3**: `.venv\Scripts\python tools\v0\cattura.py out\m5b-curva-gioco\st-3 215`
15. Analisi: `.venv\Scripts\python tools\v0\m5b_curva_hdr.py out\m5b-curva-gioco`
16. Metti ST.2084 al valore scritto in `SCELTA`. Se `LUCE` dice `DECIDE L'AUTORE`, **fermati**.

**Bianco** (Gioco HDR, solo se `BIANCO` non è già `PASS`; se lo è, il guadagno non si tocca e si va al passo 20):

17. Cambia solo il guadagno, abbassando verde e blu.
18. `grigi-hdr-kodi.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\m5b-curva-gioco\bianco-1 60`
19. Analisi; finché `BIANCO` è `MANCA` ripeti 17 e 18 con `bianco-2`, fino a `bianco-6`: `.venv\Scripts\python tools\v0\m5b_curva_hdr.py out\m5b-curva-gioco`

**Scala finale:**

20. `grigi-hdr-kodi.mp4` con i valori nuovi: `.venv\Scripts\python tools\v0\cattura.py out\m5b-curva-gioco\grigi-finale 215`
21. Analisi, `G4` deve essere `PASS`; se no ripeti una volta come `grigi-finale-2`, poi decide l'autore: `.venv\Scripts\python tools\v0\m5b_curva_hdr.py out\m5b-curva-gioco`

**Colore:**

22. Colore **25**, `0k-saturazione-hdr-kodi.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\m5b-curva-gioco\colore-25 185`
23. Analisi; se `COLORE` chiede 23 o 27, misuralo come `colore-23` o `colore-27`, poi decide l'autore: `.venv\Scripts\python tools\v0\m5b_curva_hdr.py out\m5b-curva-gioco`

**Chiusura:**

24. **Controllo finale di Gioco SDR** contro la foto del passo 3. Se è cambiato, rimetti i valori **della foto** e segnalo nel report.

## 9. Seconda TV: LG solo SDR (ADR 0032)

**Aggiornato il 2026-12-29 (ADR 0057): niente Xbox, tutto dalla chiavetta USB con `12-gamma-sdr-h264.mp4`.** Nei passi qui sotto, dove c'è scritto Xbox, VLC o `12-gamma-sdr-apl.mp4`, si usa la chiavetta con l'H.264. Prima di spostare il telefono si misura anche il **colore** con `0-saturazione-sdr-h264.mp4`: catture in `out\lg-colore\`, letto con `somma_sdr.py --valori`.

Le catture in più vanno in `out\lg-extra\`, non in `out\lg\`.

Video `12-gamma-sdr-apl.mp4` (impronta verificata il 2026-12-20), Xbox con VLC via HDMI, telefono collegato al portatile. I valori SDR del QN90A non c'entrano: sulla LG non si copiano.

**Ogni cattura:** video in pausa nel nero iniziale, comando, Play entro 15 secondi da `PLAY ORA`, niente luci e niente menu sullo schermo fino a `cattura copiata`. Circa 4 minuti e mezzo l'una. Se scrive `DA RIFARE` si sposta la cartella in `out\lg-scartate\` e si ripete.

**Prima di misurare (circa 40 minuti, quasi tutti di riscaldamento):**

1.  Modello: LG 42LA620S-ZA.
2.  Xbox sulla LG: foto delle impostazioni video attuali, poi 1080p, 8 bit, SDR, 24 Hz disattivati; da lì non si cambiano più e alla fine si rimettono. 6 minuti.
3.  LG: modalità Cinema o Expert; risparmio energetico, sensore di luce, contrasto dinamico e local dimming (se c'è) spenti. Retroilluminazione come la usi di solito, **non si abbassa**. Foto dei menu. 5 minuti.
4.  Riscaldamento: 30 minuti con un video qualsiasi. Intanto monta il telefono (sezione 2), collega il cavo e controlla che compaia come `device`: `& "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" devices`
5.  Centratura: video 12 in pausa sul primo rettangolo bianco, dopo circa 33 secondi. L'obiettivo sta al centro del rettangolo. Poi il telefono non si tocca fino al passo 12.

**Catture (circa 30 minuti):**

6.  `.venv\Scripts\python tools\v0\cattura.py out\lg\oggi-1 185`
7.  Analisi: `.venv\Scripts\python tools\v0\seconda_tv.py out\lg` Se `T0` o `T2` non passano, **fermati**. Dice anche se il bianco satura a 50 ms: si va avanti lo stesso, senza toccare la retroilluminazione.
8.  `.venv\Scripts\python tools\v0\cattura.py out\lg\tempi-100 185 --tempi 10,40,120`
9.  `.venv\Scripts\python tools\v0\cattura.py out\lg\arbitro 185 --tempi 8.333,50,100`
10. `.venv\Scripts\python tools\v0\cattura.py out\lg\oggi-2 185` Poi l'analisi del passo 7: `T1` deve essere `PASS`, se no **fermati**.
11. Cambia **solo Gamma**, di una posizione (se non c'è, chiedi a Claude quale comando usare). Annota prima e dopo: `.venv\Scripts\python tools\v0\cattura.py out\lg\comando 185`
12. Video 12 in pausa sul primo rettangolo bianco. Sposta il telefono di lato finché l'obiettivo sta **sul bordo** del rettangolo. Poi: `.venv\Scripts\python tools\v0\cattura.py out\lg\storta 185`
13. Analisi del passo 7. Rimetti Gamma com'era.

## 10. Ricontrollo SDR del QN90A (ADR 0033)

**Non si fa: l'ADR 0033 è superato dall'ADR 0034.** I passi restano per memoria.

Si parte solo quando la tabella dell'ADR 0033 non ha più "DA CHIEDERE". Xbox con VLC, come nella sezione 6. Ogni cattura come nella sezione 9, e il menu deve dire **BT.1886**, la modalità giusta e local dimming **Basso**. Una cattura da rifare va in `out\m5b-ricontrollo-sdr-scartate\`. Non si ritocca nessun valore durante la serata.

1.  TV accesa da 30 minuti, telefono montato e centrato. Foto dei menu di Gioco SDR e Film SDR, uguali alla tabella dell'ADR.
2.  **Film**, `0-saturazione-sdr.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\m5b-ricontrollo-sdr\film-1 185`
3.  **Film**, `12-gamma-sdr-apl.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\m5b-ricontrollo-sdr\gamma-film 185`
4.  **Gioco**, `0-saturazione-sdr.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\m5b-ricontrollo-sdr\gioco-20 185`
5.  **Gioco**, `12-gamma-sdr-apl.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\m5b-ricontrollo-sdr\gamma-gioco 185`
6.  **Film**, `0-saturazione-sdr.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\m5b-ricontrollo-sdr\film-2 185`
7.  Analisi: `.venv\Scripts\python tools\v0\m5b_ricontrollo_sdr.py out\m5b-ricontrollo-sdr --prima out\m5b-saturazione\film-1` Se `S2` non passa la serata non vale. Se non passa altro, decide l'autore.

## 11. Letture migliori: perché la gamma cambia dentro la zona (ADR 0035)

Qui i comandi delle sei catture del video `12-gamma-sdr-apl.mp4`, Xbox con VLC, **Gioco SDR**. Tra una e l'altra si tocca solo il telefono, mai la TV. Circa un'ora e mezza in tutto, riscaldamento compreso (STIMATO).

**Ogni cattura:** video in pausa nel nero iniziale, comando, Play entro 15 secondi da `PLAY ORA`, niente luci e niente menu sullo schermo fino a `cattura copiata`. Circa 4 minuti e mezzo l'una. Se scrive `DA RIFARE`, sposta la cartella in `out\letture-migliori-scartate\` e ripeti.

**Ogni volta che rimetti il telefono:** video in pausa sul primo rettangolo bianco (circa 33 secondi), obiettivo al centro del rettangolo, sempre nello stesso punto. Poi misura col righello, di lato e senza toccare lo schermo, la distanza dallo schermo dei **due bordi lunghi** del telefono, e scrivila.

**Prima di misurare:**

1.  TV accesa da 30 minuti. Stanza buia, tende chiuse. Telefono collegato: `& "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" devices`
2.  Foto del menu di Gioco SDR, uguale a questi valori: Contrasto **13**, Luminosità **38**, Colore **21**, Dettaglio ombre **−1**, BT.1886 **0**, guadagno **R0 V−11 B−13**, local dimming **Basso**, **Caldo2**. Se qualcosa è diverso, rimettilo prima di partire.
3.  TV, versione del **firmware**: 2310, controllata dall'autore il 2026-12-22. Non si aggiorna durante la serata.
4.  TV, **livello del nero HDMI** sull'ingresso dell'Xbox: **Auto**, e resta così (autore, 2026-12-22). Xbox su livelli TV (limitato).
5.  Xbox, impostazioni video: foto dove si leggono la **profondità di colore** (8 o 10 bit) e lo spazio colore (standard o PC). 24 Hz disattivati.
6.  I punti 3, 4 e 5 si guardano soltanto: **non si cambia niente**, altrimenti le misure vecchie non si confrontano più.

**Catture:**

7.  Telefono come sempre: 2 cm, parallelo (i due bordi alla stessa distanza). `.venv\Scripts\python tools\v0\cattura.py out\letture-migliori\normale-1 185`
8.  Analisi: `.venv\Scripts\python tools\v0\letture_migliori.py out\letture-migliori` Deve scrivere `MISURATA`, se no fermati. Poi si guarda nero / bianco: era 0,025%. Se è molto più alto, fermati.
9.  Togli il telefono dalla pinza e rimettilo uguale: `.venv\Scripts\python tools\v0\cattura.py out\letture-migliori\rimontato 185`
10. Gira il telefono di **180 gradi** (la parte alta in basso) e ricentra l'**obiettivo**, non il telefono: `.venv\Scripts\python tools\v0\cattura.py out\letture-migliori\ruotato 185`
11. Rimetti il telefono dritto. Inclinalo: un **bordo lungo 10 mm più vicino** allo schermo dell'altro, obiettivo ancora a circa 2 cm. Scrivi quale bordo. Niente tocca lo schermo: `.venv\Scripts\python tools\v0\cattura.py out\letture-migliori\inclinato 185`
12. Di nuovo parallelo, ma a **5 cm**: `.venv\Scripts\python tools\v0\cattura.py out\letture-migliori\lontano 185`
13. Di nuovo come al passo 7: `.venv\Scripts\python tools\v0\cattura.py out\letture-migliori\normale-2 185`
14. Analisi del passo 8. La riga `ESITO` dice la causa, o `NON SI CAPISCE`. In tutti i casi la serata finisce qui.
15. Foto del menu di Gioco SDR: ancora uguale al passo 2?

## 12. Picco in Gioco HDR (ADR 0048)

Non è una calibrazione. La fase 1 si fa prima della LG (autore, 2026-12-26). Regole, limiti e fase 2: ADR 0048. Nessuna cattura senza il "via" dell'autore.

### I video

Sei copie di `5k-scala-pq-kodi.mp4`, **solo da Kodi, mai dalla USB**, non pubblicate:

```powershell
.venv\Scripts\python patterns\gen.py --manifest tools\v0\picco-kodi.json --out out\picco-kodi
.venv\Scripts\python patterns\verify.py --manifest tools\v0\picco-kodi.json out\picco-kodi
```

Come nella sezione 7, `verify.py` dà solo i **due errori previsti** (`max_luminance` e `min_luminance`). Verificato a parte il 2026-12-26: ogni file dichiara il picco del suo nome, minimo 50, MaxCLL 402 e MaxFALL 41 (`trace_headers`). Tolti i metadati (SEI), il flusso video è identico byte per byte a quello di `5k-scala-pq-kodi.mp4`, quindi lo sono anche le immagini:

```bash
ffmpeg -v error -i <file> -map 0:v -c copy -bsf:v hevc_mp4toannexb,filter_units=remove_types=39 -f hash -hash sha256 -
```

Sono in `out\picco-kodi`. Impronte SHA-256:

*   `5k-picco-400-nits.mp4`: `d1baae0ca1a62c2499451b1a7384b20eed92287a221a95e73f3e8dccf8cd7395`
*   `5k-picco-600-nits.mp4`: `b208e4684b4ee44dddb8d26ac2712bc005a72a53eea1061612f618080cd54451`
*   `5k-picco-800-nits.mp4`: `aa610b9a5082afa8d26309b5144364ac9db2e65f8d7446b6854d00a37e419037`
*   `5k-picco-1200-nits.mp4`: `f62e71efb9be86cbaa3e4b2421e8c9842fffd08d2a8b24c6921ed42deb5c732d`
*   `5k-picco-2000-nits.mp4`: `79be379cf06640d587502b16ea8a2652f69fe2d2a656fcb75931856d26a52f25`
*   `5k-picco-4000-nits.mp4`: `5e782163ad9410905226d1d48bf2d3951ac4756044d9c4879e22be4e8bfbdf6e`

### I passi della fase 1

**Ogni cattura:** video in pausa nel nero iniziale; menu della TV: Gioco, **ST.2084 0**, local dimming **Basso**, Game HDR come nel passo; chiudi il menu; leggi il **nome del file sullo schermo** e scrivilo con il "via". Play entro 15 secondi da `PLAY ORA`. Pausa nel nero finale, poi ricontrolla menu e nome. Una cattura da rifare si sposta in `out\picco-gioco-hdr-scartate\`.

`<nome letto>` è il nome che si vede sullo schermo, **non** quello scritto qui: `5k` e le sue copie hanno le stesse immagini, e solo quel nome le distingue.

1.  TV accesa da 30 minuti, telefono montato e centrato, visto da `adb devices`. Xbox: 24 Hz disattivati. Kodi: 60 Hz, Pixel shader, scaler HQ 0%, "Regola modalità HDR dello schermo" accesa. Segna la **versione di Kodi**, senza aggiornarlo.
2.  Gioco HDR: local dimming Basso, Contrasto 50, Luminosità 50, ST.2084 0, Dettaglio ombre 0, Colore 25, guadagno 0/0/0, Caldo2, Spazio colore Auto. Foto del menu.
3.  Xbox calibrata a **0 / 1000 / 1000**, poi chiudi e riapri Kodi. **Game HDR acceso.**
4.  a, `5k-scala-pq-kodi.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\picco-gioco-hdr\a 225 --video <nome letto>`
5.  b, di nuovo `5k-scala-pq-kodi.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\picco-gioco-hdr\b 225 --video <nome letto>`
6.  Analisi; `RIPETIBILITÀ` deve essere `PASS`, se no fermati: `.venv\Scripts\python tools\v0\picco_gioco_hdr.py out\picco-gioco-hdr`
7.  c, `6-scala-pq-m10000.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\picco-gioco-hdr\c 225 --video <nome letto>`
    *   Analisi del passo 6, **subito**. Se `a contro c` è `CAMBIA`: g, `9-scala-pq-m10000-cll402.mp4`, `.venv\Scripts\python tools\v0\cattura.py out\picco-gioco-hdr\g 225 --video <nome letto>`
8.  Xbox calibrata a circa **400 / 400** (scrivi i valori ottenuti), chiudi e riapri Kodi.
9.  d, `5k-scala-pq-kodi.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\picco-gioco-hdr\d 225 --video <nome letto>`
10. Rimetti l'Xbox a **0 / 1000 / 1000**, chiudi e riapri Kodi. **Game HDR spento.**
11. e, `5k-scala-pq-kodi.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\picco-gioco-hdr\e 225 --video <nome letto>`
12. f, `6-scala-pq-m10000.mp4`: `.venv\Scripts\python tools\v0\cattura.py out\picco-gioco-hdr\f 225 --video <nome letto>`
    *   Analisi del passo 6, **prima di muovere il telefono**. Se `e contro f` è `CAMBIA`: h, `9-scala-pq-m10000-cll402.mp4`, `.venv\Scripts\python tools\v0\cattura.py out\picco-gioco-hdr\h 225 --video <nome letto>`
13. Rimetti **Game HDR acceso** e controlla che l'Xbox sia a **0 / 1000 / 1000**. Analisi del passo 6. Poi ci si ferma: la fase 2 la decide l'autore.

## 13. Gioco SDR, Luminosità 30 (ADR 0049)

Subito dopo la sezione 12, telefono fermo, Game HDR acceso e Xbox a 0 / 1000 / 1000. VLC, `12-gamma-sdr-apl.mp4`; il menu deve dire **BT.1886**.

1.  Menu di Gioco SDR: Contrasto 40, Luminosità 25, Colore 21, ombre 0, BT.1886 −1, guadagno R−1 V−1 B0, offset 0/0/0, local dimming Basso, Caldo2.
2.  Luminosità **25**: `.venv\Scripts\python tools\v0\cattura.py out\luminosita-30\l25 185 --video <nome letto>`
3.  Analisi; se scrive `FERMARSI` ci si ferma: `.venv\Scripts\python tools\v0\calibrazione_sdr.py luminosita out\luminosita-30\l25`
4.  Luminosità **30**, solo quella: `.venv\Scripts\python tools\v0\cattura.py out\luminosita-30\l30 185 --video <nome letto>`
5.  Analisi: `.venv\Scripts\python tools\v0\calibrazione_sdr.py luminosita out\luminosita-30\l25 out\luminosita-30\l30`
6.  Fatta il 2026-12-26: l'autore ha scelto Luminosità **30**.

## 14. Picco in Gioco HDR, fase 2 (ADR 0050)

Regole e limiti: ADR 0050. Nessuna cattura senza il "via" dell'autore, che dice solo il numero del picco letto sullo schermo ("via 800").

### I video

Dodici più cinque copie di `0k` per il Colore, **solo da Kodi, mai dalla USB**, non pubblicati:

```powershell
.venv\Scripts\python patterns\gen.py --manifest tools\v0\fase2-nero.json --out out\fase2
.venv\Scripts\python patterns\gen.py --manifest tools\v0\fase2-grigio.json --out out\fase2
.venv\Scripts\python patterns\gen.py --manifest tools\v0\colore-picco-kodi.json --out out\fase2
```

Verificato il 2026-12-26, file sul PC in `out\fase2`:

*   ogni file dichiara il picco del suo nome, minimo 50, MaxCLL e MaxFALL del manifest (`trace_headers`);
*   tolti i SEI (comando `ffmpeg` della sezione 12), il flusso è identico nei sei video su nero, nei sei su grigio, e nelle cinque copie e in `0k-saturazione-hdr-kodi.mp4`;
*   ogni fotogramma di un video per gruppo (`f2-nero-1000`, `f2-grigio-1000`, `0k-picco-1200`) è uguale al manifest;
*   `verify.py`, che guarda un fotogramma per tratto, su `f2-nero-1000` e `f2-grigio-1000` dà solo i due errori previsti.

**Già sulla chiavetta** (2026-12-26), impronte verificate dal consigliere dell'autore: non si ricopiano. Impronte SHA-256:

*   `0k-picco-1200-nits.mp4`: `f5aca87ec0aaeb06dd7a2edc3abe01d4c5cd6719e86574af148e5a42eca7207b`
*   `0k-picco-1500-nits.mp4`: `1d4a99df7193f168adf322a0574eb7d7a2d9de7f10dba2e607c6c788372f542d`
*   `0k-picco-2000-nits.mp4`: `7088bd477552c12f8e446757919273462b64424ae130046c91c6ecbf0086e02a`
*   `0k-picco-600-nits.mp4`: `64c1e756932d22e8386bdf993a2f6f98547faf7041127e0d99a8fd18a964954c`
*   `0k-picco-800-nits.mp4`: `eae904aad7a5dcd84b20487e870178bc54b39af530a9fdd4139d9bac0eb79d55`
*   `f2-grigio-1000-nits.mp4`: `0153e74b6ebe85263a528526e6674a6b3b4a9dfd6a8d0c4163f509c1bdd5766e`
*   `f2-grigio-1200-nits.mp4`: `ee43257ec1df059397f88372d38e2e7fa8b530c3c80107eb9203430cad5bdd0d`
*   `f2-grigio-1500-nits.mp4`: `d4f2a6dc26473acaea7fc0054d880fb6855cdbf99ffdf51b9fb7e65068668567`
*   `f2-grigio-2000-nits.mp4`: `b964e059e032c6c03bee16ebd0bc53a4899e2dacd35b929eb3cd8bbc70409da8`
*   `f2-grigio-600-nits.mp4`: `2bc64832ca8e6311d0a7cee2cadac66978ec5fd4109672ef7ced050d9ec08246`
*   `f2-grigio-800-nits.mp4`: `96378da304436123fec7ceed669f644074700b42ee291322826854509b989d5f`
*   `f2-nero-1000-nits.mp4`: `d2ed1b4e757d71fae8094eeec143cfad4e2e0f17a162af61e1daed6c789dda6c`
*   `f2-nero-1200-nits.mp4`: `8c6578cc487464014c9740b19e34355845b0d0610593377bb495629467783cfd`
*   `f2-nero-1500-nits.mp4`: `620eb6e53b3600a6e76509971dda8de7904bf14dc3856721f3d228a836aca769`
*   `f2-nero-2000-nits.mp4`: `b9c3ba57bd60b2fac2f02b28e89df53ded6579028eee3d69746750f2e6ed735d`
*   `f2-nero-600-nits.mp4`: `9f172f5c30eaf227ee5737370d0357748374f64c3e8a495749f661599257db22`
*   `f2-nero-800-nits.mp4`: `26e81a94ccbac4dd5c4d6e1426989496072d36a10f790095cb5106195f72f452`

### I passi

**Ogni cattura HDR:** come nella sezione 12. Una da rifare si sposta in `out\picco-fase2-scartate\`.

1.  TV accesa da 30 minuti. Per mirare, rettangolo al **10%**, non al 2%. Telefono parallelo allo schermo.
2.  VLC, video 12, Gioco SDR a Luminosità **30**: `.venv\Scripts\python tools\v0\cattura.py out\picco-fase2\inclinazione 185 --video 12-gamma-sdr-apl.mp4`
3.  Analisi: `.venv\Scripts\python tools\v0\picco_fase2.py out\picco-fase2`. `INCLINAZIONE` deve essere `PASS`; se no si raddrizza il telefono e si ripete. **Da qui il telefono non si tocca più.**
4.  Kodi, Game HDR acceso, Xbox a 0 / 1000 / 1000, menu di Gioco HDR come nella sezione 12.
5.  Serie su nero, cartelle in quest'ordine: `nero-1000-inizio`, `nero-600`, `nero-800`, `nero-1200`, `nero-1500`, `nero-2000`, `nero-1000-fine`. Per esempio: `.venv\Scripts\python tools\v0\cattura.py out\picco-fase2\nero-800 285 --video f2-nero-800-nits.mp4`
6.  Analisi del passo 3: dice `PICCO` e il secondo. Se dice `DECIDE L'AUTORE` ci si ferma e sceglie lui.
7.  Quei due su grigio, cartelle `grigio-<picco>`: `.venv\Scripts\python tools\v0\cattura.py out\picco-fase2\grigio-<picco> 270 --video f2-grigio-<picco>-nits.mp4`
8.  Analisi del passo 3.
9.  Colore, **da saltare per primo se manca il tempo**. Video `0k` del picco vincente: `0k-saturazione-hdr-kodi.mp4` per il 1000, se no `0k-picco-<picco>-nits.mp4`. Colore **25**: `.venv\Scripts\python tools\v0\cattura.py out\picco-fase2\colore-25 185 --video <nome letto>`
10. Colore **26**, solo quello: `.venv\Scripts\python tools\v0\cattura.py out\picco-fase2\colore-26 185 --video <nome letto>`. Analisi del passo 3, poi rimetti Colore **25**: tra i due sceglie l'autore.

## 15. HDR10+ in Film HDR, dalla USB (ADR 0051)

Regole e limiti: ADR 0051. Nessuna cattura senza il "via" dell'autore con il nome letto sullo schermo: basta "via A" o "via B".

### I video

Due, **solo dalla USB della TV, mai da Kodi**, non pubblicati:

```powershell
.venv\Scripts\python patterns\gen.py --manifest tools\v0\hdr10plus.json --out out\hdr10plus
.venv\Scripts\python patterns\verify.py --manifest tools\v0\hdr10plus.json out\hdr10plus
```

Verificato il 2026-12-26, file sul PC in `out\hdr10plus`:

*   `verify.py` è `OK` per tutti e due. Guarda **ogni** fotogramma, 6044 per video: immagine uguale al manifest; in B l'HDR10+ con i valori del suo gradino, in A nessuno. Lo legge ffprobe, non il programma che l'ha scritto. Dura circa 7 minuti;
*   controllo a parte sui byte: il codice dell'HDR10+ c'è 6044 volte in B e 0 in A;
*   tolti i SEI (comando `ffmpeg` della sezione 12), il flusso dei due video è identico;
*   copiati sulla chiavetta, impronte rilette dalla chiavetta. Gli altri file non sono stati toccati.

Impronte SHA-256:

*   `A-solo-hdr10.mp4`: `aa23d5bfb6140a0013742bcec39b8b6213ccfd3e9f55ad06c4ce66891dfc7676`
*   `B-hdr10plus.mp4`: `ef3c57e3b3175d128cfd521bc785cb88ca8d18fa6bf1979535e70428f3a6704d`

### I passi

**Ogni cattura HDR:** video in pausa nel nero iniziale; menu della TV: Film, **ST.2084 0**, local dimming **Basso**, Contrasto **50**, Colore **25**; chiudi il menu; leggi il nome del file e scrivi "via A" o "via B". Play entro 15 secondi da `PLAY ORA`. Pausa nel nero finale, poi ricontrolla menu e nome. Una da rifare si sposta in `out\hdr10plus-film-scartate\`.

1.  TV accesa da 30 minuti, chiavetta nella TV, telefono parallelo allo schermo. Per mirare, rettangolo al **10%**.
2.  Video 12 dalla USB, **Film SDR** (Contrasto 45, Luminosità 25, Colore 25, local dimming Basso): `.venv\Scripts\python tools\v0\cattura.py out\hdr10plus-film\inclinazione 185 --video 12-gamma-sdr-apl.mp4`
3.  Analisi: `.venv\Scripts\python tools\v0\hdr10plus_film.py out\hdr10plus-film`. `INCLINAZIONE` deve essere `PASS`; se no si raddrizza il telefono e si ripete. **Da qui il telefono non si tocca più.**
4.  Apri A e metti in pausa. Film HDR come sopra; foto del menu intero, con Luminosità, Dettaglio ombre e Tinta.
5.  A: `.venv\Scripts\python tools\v0\cattura.py out\hdr10plus-film\a1 285 --video <nome letto>`
6.  Apri B e metti in pausa. Ricontrolla **tutte** le voci del menu immagine e fotografalo: se una è diversa da A, o è bloccata, **ci si ferma** (ADR 0051, regola 6). Se è tutto uguale: `.venv\Scripts\python tools\v0\cattura.py out\hdr10plus-film\b 285 --video <nome letto>`. Prima e dopo guarda se la TV scrive **HDR10+** (o solo HDR). Se nel nero non lo scrive, dopo la cattura fai ripartire B e guarda anche con un rettangolo acceso.
7.  A di nuovo: `.venv\Scripts\python tools\v0\cattura.py out\hdr10plus-film\a2 285 --video <nome letto>`
8.  Analisi, con quello che ha mostrato la TV: `.venv\Scripts\python tools\v0\hdr10plus_film.py out\hdr10plus-film --mostrato si` (oppure `no`).

## 16. Gioco HDR: local dimming Alto contro Basso, e ST.2084 in Alto (ADR 0052)

Regole e limiti: ADR 0052. Subito dopo la sezione 14, telefono mai toccato, stessi video da Kodi. **Ogni cattura HDR:** come nella sezione 12, ma con l'ST.2084 e il local dimming del passo. Dopo un cambio di local dimming 2 minuti di attesa; a ogni cambio si rilegge tutto il menu. Una da rifare si sposta in `out\picco-fase2-alto-scartate\`.

Comandi: su nero `.venv\Scripts\python tools\v0\cattura.py <cartella> 285 --video <nome letto>`, su grigio lo stesso con 270 secondi. Analisi, anche a metà: `.venv\Scripts\python tools\v0\picco_alto.py out\picco-fase2-alto out\picco-fase2`. Dice lei se serve un altro valore di ST.

1.  **Alto, ST 0:** `out\picco-fase2-alto\nero-1000`, `grigio-1000`, `nero-2000`. Se l'analisi chiede −2 o −3: `nero-1000-st-2`, `grigio-1000-st-2`, e lo stesso con `-st-3`.
2.  **Basso, ST 0:** `out\picco-fase2-alto\nero-1000-ritorno`.

**Film HDR con HDR10+, Alto contro Basso** (ADR 0051, sezione 5): **sostituita dalla sezione 17, non si fa.** Chiavetta nella TV, menu come nella sezione 15; dopo ogni cambio di local dimming 2 minuti e menu riletto.

1.  Alto, B: `.venv\Scripts\python tools\v0\cattura.py out\hdr10plus-film-alto\b-alto 285 --video <nome letto>`. La TV mostra HDR10+?
2.  Alto, A, INFO: `.venv\Scripts\python tools\v0\cattura.py out\hdr10plus-film-alto\a-alto 285 --video <nome letto>`
3.  Basso, B: `.venv\Scripts\python tools\v0\cattura.py out\hdr10plus-film-alto\b-basso 285 --video <nome letto>`
4.  Analisi, anche a metà: `.venv\Scripts\python tools\v0\hdr10plus_alto.py out\hdr10plus-film-alto out\hdr10plus-film --mostrato si` (oppure `no`).

## 17. Film HDR dalla USB: Alto, ST.2084, HDR10 e HDR10+ (ADR 0051, sezione 6)

Regole, impostazioni e limiti: ADR 0051, sezione 6. Telefono mai toccato. **Ogni cattura:** video in pausa nel nero iniziale, menu riletto, nome letto sullo schermo, "via". Una da rifare si sposta in `out\film-hdr-scartate\`.

```powershell
.venv\Scripts\python patterns\gen.py --manifest tools\v0\film-usb.json --out out\film-usb
.venv\Scripts\python patterns\verify.py --manifest tools\v0\film-usb.json out\film-usb
```

Comandi: `.venv\Scripts\python tools\v0\cattura.py out\film-hdr\<cartella> <secondi> --video <nome letto>`, 285 secondi su nero e 270 su grigio. Analisi, anche a metà: `.venv\Scripts\python tools\v0\film_hdr.py out\film-hdr`. Dice lei quali mancano.

**2026-12-27** (ADR 0051, sezione 6, ordine in vigore): `alto-nero-plus`, `alto-st-2-nero-plus`, `alto-grigio-plus`, `alto-grigio-1000`, `alto-st-2-grigio-1000`, `alto-nero-1000`, `alto-st-2-nero-1000` solo se l'errore di quella prima è oltre il 6,9%, `basso-grigio-1000`, `basso-nero-1000`, `basso-grigio-plus`, `ritorno`.

| Impostazione | Cartelle, in ordine |
|---|---|
| Basso, ST 0 | `basso-grigio-1000`, `basso-nero-1000`, `basso-grigio-plus` |
| Alto, ST 0 | `alto-nero-plus`, `alto-grigio-plus`, `alto-grigio-1000`, `alto-nero-1000` |
| Alto, ST −2 | `alto-st-2-grigio-1000`, `alto-st-2-nero-1000`, `alto-st-2-nero-plus`, `alto-st-2-grigio-plus` |
| Basso, ST 0 | `ritorno` |

`nero-1000` è `usb-nero-1000.mp4`, `grigio-1000` è `usb-grigio-1000.mp4`, `nero-plus` e `ritorno` sono `B-hdr10plus.mp4`, `grigio-plus` è `usb-grigio-hdr10plus.mp4`.

## 18. Gioco HDR in Basso: ST.2084 a 0 o a −1? (ADR 0053)

Regole e limiti: ADR 0053. Nessuna cattura senza il via dell'autore. I comandi li lancia Claude, un passo alla volta.

### Il video

Uno nuovo, **solo da Kodi, mai dalla USB**, non pubblicato:

```powershell
.venv\Scripts\python patterns\gen.py --manifest tools\v0\fase2-cinque.json --out out\fase2
```

Verificato il 2026-12-27, file sul PC in `out\fase2`: tutti i 5693 fotogrammi sono uguali al manifest; il file dichiara picco 1000, minimo 50, MaxCLL 402 e MaxFALL 41 (`trace_headers`); i tag danno solo i **due errori previsti** (`max_luminance` e `min_luminance`, sezione 7). Impronta SHA-256:

*   `f2-cinque-1000-nits.mp4`: `476c690bf85d7be844c74052eb4315e20dd19cb18a5fe1470c24e4b1c076bc23`

**Sulla chiavetta servono quattro file:** `f2-cinque-1000-nits.mp4`, `f2-nero-1000-nits.mp4`, `f2-grigio-1000-nits.mp4` e `12-gamma-sdr-apl.mp4`. Ci sono tutti, impronte verificate il 2026-12-27. La chiavetta non si formatta e gli altri file non si toccano.

### I passi

**Prima di iniziare l'autore conferma:** ora in cui ha acceso la TV; firmware **2310**; Kodi a **60 Hz**, 24 Hz disattivati sull'Xbox; telefono fermo e collegato; impostazioni fisse di Gioco HDR (ADR 0053, sezione 2), Game HDR acceso, Xbox 0 / 1000 / 1000.

**Ogni cattura HDR:** video in pausa nel nero iniziale; menu della TV: **Gioco**, local dimming **Basso**, **ST.2084 del passo**; chiudi il menu; leggi il nome del file; "via". Play entro 15 secondi da `PLAY ORA`. Una da rifare si sposta in `out\st-basso-scartate\`.

I passi 1 e 2 si fanno **durante i 30 minuti di riscaldamento**. Dal passo 3 in poi la TV deve essere accesa da 30 minuti.

**Controllo rapido della mira, solo un aiuto, quante volte serve.** VLC, video 12, Gioco SDR a Luminosità **30**, in pausa sul primo rettangolo bianco (circa 33 secondi), senza scritte sullo schermo. Qui `PLAY ORA` si ignora: il video resta fermo. Cartelle `1`, `2`, `3` e così via:

```powershell
.venv\Scripts\python tools\v0\cattura.py out\st-basso-mira\1 15
.venv\Scripts\python tools\v0\mira.py out\st-basso-mira
```

"Vicino" non è un PASS e "lontano" non è un FAIL: decide il passo 1. Dal secondo tentativo dice "migliora" o "peggiora"; da che parte girare il telefono non lo sa.

1.  Video 12 riportato all'inizio, in pausa nel nero, Gioco SDR a Luminosità **30**: `.venv\Scripts\python tools\v0\cattura.py out\st-basso\inclinazione 185 --video 12-gamma-sdr-apl.mp4`
2.  Analisi: `.venv\Scripts\python tools\v0\st_basso.py out\st-basso`. `INCLINAZIONE` deve essere `PASS` (limite 0,04); se no la cattura si sposta tra le scartate, si raddrizza il telefono e si ripete. **Da qui il telefono non si tocca più;** se succede, si rifanno i passi 1 e 2 e le catture HDR già fatte.
3.  **TV accesa da almeno 30 minuti.** Kodi, **ST.2084 0**: `.venv\Scripts\python tools\v0\cattura.py out\st-basso\nero-1000 285 --video <nome letto>`
4.  `.venv\Scripts\python tools\v0\cattura.py out\st-basso\grigio-1000 270 --video <nome letto>`
5.  `.venv\Scripts\python tools\v0\cattura.py out\st-basso\cinque-1000 270 --video <nome letto>`
6.  **ST.2084 −1.** Poi un video SDR in Gioco: i valori devono essere ancora 40 / 30 / Colore 21, ombre 0, **BT.1886 −1**, guadagno R−1 V−1 B0, Basso. **Se sono cambiati ci si ferma.** Torna in HDR e rileggi il menu.
7.  `.venv\Scripts\python tools\v0\cattura.py out\st-basso\cinque-1000-st-1 270 --video <nome letto>`
8.  `.venv\Scripts\python tools\v0\cattura.py out\st-basso\grigio-1000-st-1 270 --video <nome letto>`
9.  `.venv\Scripts\python tools\v0\cattura.py out\st-basso\nero-1000-st-1 285 --video <nome letto>`
    *   Analisi del passo 2, **prima del ritorno**. Se scrive `PASSO A ST -2: SERVE` (ADR 0053, sezione 3c): **ST.2084 −2**, poi, con il comando del passo 7 e questi nomi: `cinque-1000-st-2` (270 secondi), `grigio-1000-st-2` (270), `nero-1000-st-2` (285).
    *   Di nuovo l'analisi. Se scrive `PASSO CON OMBRE +1: SERVE` (ADR 0053, sezione 3e): **ST.2084 −2 e Dettaglio ombre +1**, poi `nero-1000-st-2-ombre-1` (285 secondi, video su nero) e `cinque-1000-st-2-ombre-1` (270, video a 5 nits). Dopo, **Dettaglio ombre di nuovo a 0, confermato dall'autore**, prima del ritorno. Se su nero 10 o 20 nits restano oltre il limite, la cattura a 5 nits non serve.
    *   Solo INFO (sezione 3f): ST.2084 −2, **Contrasto 43**, ombre 0, video su nero: `nero-1000-st-2-contrasto-43` (285 secondi). Poi lo stesso con **local dimming Alto**, dopo 2 minuti di attesa (sezione 3g): `nero-1000-st-2-contrasto-43-alto` (285). Poi **Basso, 2 minuti di attesa,** Contrasto 50, ombre 0, ST.2084 0, confermati dall'autore.
10. **ST.2084 0**, sempre l'ultima cattura: `.venv\Scripts\python tools\v0\cattura.py out\st-basso\cinque-1000-ritorno 270 --video <nome letto>`
11. Analisi del passo 2. Rimetti ST.2084 al valore che ha vinto, oppure a **0** se la serata non vale.

Se scrive `AL LIMITE` (ombre a ST 0 tra +12% e +18% su 5 nits) decide l'autore, **prima del ritorno**: se sceglie −1 può servire il passo a −2.

Dopo ogni cattura si rifà l'analisi: se scrive `DA RIFARE`, si ripete prima di andare avanti.

## 19. Due prove brevi: ombre −1 in Gioco SDR, Contrasto 43 in Film HDR10+ (ADR 0054; ADR 0051, sezione 8)

Regole e previsioni negli ADR. Telefono mai toccato dalla sezione 18. Da rifare: si sposta in `out\prove-finali-scartate\`.

1.  Menu di Gioco SDR: 40 / 30 / Colore 21, ombre 0, BT.1886 −1, guadagno R−1 V−1 B0, Basso, Caldo2.
2.  **Ombre −1**, video Black Clipping di AVS HD 709 (`1-Black Clipping.mp4`): la barra 17 si vede ancora? Se no la prova finisce, ombre di nuovo a 0.
3.  Video 12, ombre −1: `.venv\Scripts\python tools\v0\cattura.py out\prove-finali\ombre-1 210 --video 12-gamma-sdr-apl.mp4`
4.  Video 12, **ombre 0**: lo stesso con `out\prove-finali\ombre0`
5.  `.venv\Scripts\python tools\v0\prove_finali.py ombre out\prove-finali --barra-17 si`
    *   **I passi 6–8 non sono stati eseguiti,** per scelta dell'autore (2026-12-28; ADR 0051, sezione 8).
6.  Chiavetta nella TV, senza toccare il telefono. `B-hdr10plus.mp4`, Film, **Contrasto 43**, la TV scrive HDR10+: `.venv\Scripts\python tools\v0\cattura.py out\prove-finali\film-43 285 --video <nome letto>`
7.  **Contrasto 50**: lo stesso con `out\prove-finali\film-50`
8.  `.venv\Scripts\python tools\v0\prove_finali.py film out\prove-finali --hdr10plus si`

## 20. Contrasto sopra 40 in Gioco SDR, solo INFO (ADR 0055)

Telefono mai toccato dalla sezione 19. Gioco SDR, Luminosità 30, Colore 21, ombre 0, BT.1886 −1, guadagno R−1 V−1 B0, Basso, Caldo2. Cambia solo il Contrasto: **45, 50, 40**.

1.  `.venv\Scripts\python tools\v0\cattura.py out\prove-finali\contrasto-45 210 --video 12-gamma-sdr-apl.mp4`, poi `contrasto-50` e `contrasto-40`
2.  `.venv\Scripts\python tools\v0\prove_finali.py contrasto out\prove-finali`, anche dopo ogni cattura
3.  Alla fine Contrasto **40**.
4.  **Luminosità 35,** solo INFO (ADR 0049, in fondo), Contrasto 40: la stessa cattura con `out\prove-finali\luminosita-35`, poi `.venv\Scripts\python tools\v0\prove_finali.py luminosita out\prove-finali`

## 21. Contrasto 40 e 49 in Film SDR, solo INFO (ADR 0056)

Film SDR, Luminosità 25, Colore 25, ombre 0, BT.1886 0, guadagno e offset 0, Basso, Caldo2, funzioni automatiche spente. TV accesa da 30 minuti, telefono fermo. Cambia solo il Contrasto: **45, 40, 49, 45**.

1.  `.venv\Scripts\python tools\v0\cattura.py out\film-sdr-contrasto\film-45 210 --video 12-gamma-sdr-apl.mp4`, poi `film-40`, `film-49`, `film-40-l30` (Contrasto 40, Luminosità 30) e `film-45-fine` (di nuovo 45 e 25)
2.  `.venv\Scripts\python tools\v0\prove_finali.py film-sdr out\film-sdr-contrasto`, anche dopo ogni cattura
3.  Alla fine il Contrasto scelto dall'autore, e si rilegge il menu.

## 22. Gioco HDR in Alto: ST.2084 −3 contro −2, e −3 con Contrasto 43, solo INFO (ADR 0061)

Regole e previsioni nell'ADR 0061. Parte solo con **"via Alto"**. Circa un'ora (STIMATO), di cui 35 minuti di catture. TV accesa da 30 minuti; sulla chiavetta `f2-cinque-1000-nits.mp4`, `f2-nero-1000-nits.mp4` e `12-gamma-sdr-apl.mp4`.

**Ogni cattura:** video in pausa nel nero iniziale, menu riletto e chiuso, "via", Play entro 15 secondi da `PLAY ORA`. Una da rifare si sposta in `out\alto-st-3-scartate\`.

1.  VLC, **Gioco SDR** 40 / 30, video 12 dall'inizio: `.venv\Scripts\python tools\v0\cattura.py out\alto-st-3\inclinazione 185 --video 12-gamma-sdr-apl.mp4`
2.  `.venv\Scripts\python tools\v0\alto_st3.py out\alto-st-3`, anche dopo ogni cattura. `INCLINAZIONE` deve essere `PASS`. **Da qui il telefono non si tocca più.**
3.  Kodi, Gioco HDR: **Alto**, **ST.2084 −2**, Contrasto 50. **Aspetta 2 minuti.** Poi, con lo stesso comando:

| Cartella | ST.2084 | Contrasto | Secondi | Video |
|---|---|---|---|---|
| `cinque-1000-st-2` | −2 | 50 | 270 | `f2-cinque-1000-nits.mp4` |
| `nero-1000-st-2` | −2 | 50 | 285 | `f2-nero-1000-nits.mp4` |
| `cinque-1000-st-3` | **−3** | 50 | 270 | `f2-cinque-1000-nits.mp4` |
| `nero-1000-st-3` | −3 | 50 | 285 | `f2-nero-1000-nits.mp4` |
| `nero-1000-st-3-c43` | −3 | **43** | 285 | `f2-nero-1000-nits.mp4` |
| `cinque-1000-st-3-c43` | −3 | 43 | 270 | `f2-cinque-1000-nits.mp4` |
| `cinque-1000-st-2-ritorno` | **−2** | **50** | 270 | `f2-cinque-1000-nits.mp4` |

4.  Gioco HDR di nuovo a **Basso, ST.2084 −2, Contrasto 50, ombre 0, Colore 25**, riletto. Poi il menu di Gioco SDR: 40 / 30 / Colore 21, BT.1886 −1.

## 23. Gioco HDR: sfondo da nero a 5 nits, solo INFO (ADR 0062)

Regole e previsioni nell'ADR 0062. Parte solo con **"via sfondi"**. Video `f3-sfondi-1000-nits.mp4`, **solo da Kodi**; manifest `sfondi-hdr.json`.

1.  Mira, solo un aiuto: Gioco SDR a Luminosità 30, video 12 in pausa sul primo rettangolo bianco. `.venv\Scripts\python tools\v0\cattura.py out\sfondi-mira\1 15`, poi `.venv\Scripts\python tools\v0\mira.py out\sfondi-mira`. L'inclinazione non serve.
2.  Kodi, Gioco HDR, **Basso**, ST.2084 −2, Contrasto 50, menu riletto, video in pausa nel nero iniziale: `.venv\Scripts\python tools\v0\cattura.py out\sfondi\basso 315 --video f3-sfondi-1000-nits.mp4`
3.  Lo stesso con **Alto** (ADR 0062, sezione 2b), telefono sempre fermo:
    *   `out\sfondi\alto-st-2`: ST.2084 −2, Contrasto 50, dopo **2 minuti**
    *   `out\sfondi\alto-st-3`: ST.2084 **−3**, Contrasto 50, dopo 30 secondi
    *   `out\sfondi\alto-st-3-c43`: ST.2084 −3, Contrasto **43**, dopo 30 secondi
4.  `.venv\Scripts\python tools\v0\sfondi.py out\sfondi`, anche dopo ogni cattura.
5.  Gioco HDR di nuovo a **Basso, ST.2084 −2, Contrasto 50, ombre 0, Colore 25**, riletto. Poi Gioco SDR: 40 / 30 / Colore 21, BT.1886 −1.

Una cattura da rifare si sposta in `out\sfondi-scartate\`.

## 24. Gioco SDR: Dettaglio ombre 0 contro −1, due volte (ADR 0063)

**Annullata, non eseguire** (autore, 2026-12-31).

Regole e previsioni nell'ADR 0063. Parte solo con **"via ombre"**. TV accesa da almeno 30 minuti, stanza buia, Xbox con VLC, `12-gamma-sdr-apl.mp4`.

1.  Menu di Gioco SDR: Contrasto 40, Luminosità 30, Colore 22, Tinta 0, ombre 0, BT.1886 −1, guadagno R−1 V−1 B0, offset 0, Basso, Caldo2, Spazio colore Auto. **Un valore diverso: ci si ferma.**
2.  Telefono a 2 cm sul rettangolo bianco. Mira, solo un aiuto: `.venv\Scripts\python tools\v0\cattura.py out\ombre-mira\1 15`, poi `.venv\Scripts\python tools\v0\mira.py out\ombre-mira`. **Da qui il telefono non si tocca più.**
3.  Quattro catture, ognuna con menu riletto e "via": `.venv\Scripts\python tools\v0\cattura.py out\ombre-ripetizione\ombre0-a 210 --video 12-gamma-sdr-apl.mp4`, poi `ombre-1-a`, `ombre0-b`, `ombre-1-b`. Cambia solo Dettaglio ombre.
4.  `.venv\Scripts\python tools\v0\ombre_ripetizione.py out\ombre-ripetizione`, anche dopo ogni cattura: i numeri compaiono solo dopo la quarta.
5.  Solo con **"via scuri"**, INFO: `.venv\Scripts\python tools\v0\cattura.py out\grigi-scuri\ombre0 205 --tempi 8.333,33.333,133.333,533.333`, poi lo stesso con `ombre-1`, poi `.venv\Scripts\python tools\v0\grigi_scuri.py out\grigi-scuri\ombre0 out\grigi-scuri\ombre-1`.
6.  Di nuovo **ombre 0**, menu riletto.

Una cattura da rifare si sposta in `out\ombre-ripetizione-scartate\`.

## File

*   `capture/`: l'app di cattura (progetto Gradle separato, usa e getta).
*   `analyze_dng.py` e `test_analyze_dng.py`: analisi e test (`pytest tools`).
*   `m5b_passo2.py` e `m5b_saturazione.py`: prove della M5b (gamma e saturazione SDR), con i loro test; `saturazione.json` è il manifest del video di laboratorio, `saturazione-h264.json` quello della versione H.264.
*   `m5b_saturazione_hdr.py`: la stessa prova in HDR, con i suoi test; `saturazione-hdr.json` e `barre-hdr.json` sono i manifest dei video.
*   `m5b_somma_hdr.py`: Colore in Gioco HDR contro il proprio bianco (ADR 0030, sezione 3d), con i suoi test.
*   `m5b_curva_hdr.py`: curva, bianco e Colore di Gioco HDR (ADR 0031), con i suoi test; `grigi-hdr.json` è il manifest del video.
*   `seconda_tv.py`: gamma senza calibrazione su una seconda TV (ADR 0032), con i suoi test.
*   `somma_sdr.py`: rosso, verde e blu pieni divisi per il bianco, in SDR (`docs/proposta-equilibrio-colore.md`), con i suoi test; con `--valori` applica le regole del colore sulla LG (ADR 0057).
*   `gamma_info.py`: righe INFO su una gamma già misurata (quadranti, nero / bianco, assestamento, numero di grigi, secondo 1 contro secondo 3): `python tools/v0/gamma_info.py <cartelle>`.
*   `attesi_core.py`: i numeri degli script per ogni cattura vera del video 12, da confrontare con `core` (`gradlew :core:realCaptures`, ADR 0036).
*   `letture_migliori.py`: perché la gamma cambia dentro la zona (ADR 0035). I test dei due script sono in `test_gamma_info.py`.
*   `m5b_ricontrollo_sdr.py`: verifica dei valori SDR nuovi del QN90A (ADR 0033), con i suoi test.
*   `picco_gioco_hdr.py`: picco in Gioco HDR (ADR 0048), con i suoi test; `picco-kodi.json` è il manifest delle sei copie di `5k`.
*   `picco_fase2.py`: picco in Gioco HDR, fase 2 (ADR 0050), con i suoi test; `fase2-nero.json`, `fase2-grigio.json` e `colore-picco-kodi.json` sono i manifest.
*   `film_hdr.py`: Alto, ST.2084, HDR10 e HDR10+ in Film HDR (ADR 0051, sezione 6), con i suoi test; `film-usb.json` è il manifest dei tre video.
*   `hdr10plus_alto.py`: Alto contro Basso in Film HDR con HDR10+ (ADR 0051, sezione 5), con le funzioni di `picco_alto.py`.
*   `picco_alto.py`: local dimming Alto contro Basso e ST.2084 in Alto, in Gioco HDR (ADR 0052), con le funzioni di `picco_fase2.py`.
*   `st_basso.py`: ST.2084 a 0, a −1 o, se serve, a −2 in Basso, in Gioco HDR (ADR 0053), con le funzioni di `picco_fase2.py` e `picco_alto.py` e i suoi test; `fase2-cinque.json` è il manifest del video.
*   `alto_st3.py`: ST.2084 −3 contro −2 in Alto, e −3 con Contrasto 43, in Gioco HDR (ADR 0061), con le funzioni di `picco_alto.py` e `st_basso.py` e i suoi test.
*   `sfondi.py`: luce della stessa finestra con lo sfondo da nero a 5 nits, in Gioco HDR (ADR 0062), con le funzioni di `picco_fase2.py` e i suoi test; `sfondi-hdr.json` è il manifest del video.
*   `prove_finali.py`: ombre −1 e Contrasto sopra 40 in Gioco SDR, Contrasto 40 e 49 in Film SDR, Contrasto 43 in Film HDR10+ (ADR 0054, 0055 e 0056; ADR 0051, sezione 8), con i suoi test.
*   `ombre_ripetizione.py`: Dettaglio ombre 0 contro −1 in Gioco SDR, due volte (ADR 0063), con le funzioni di `prove_finali.py` e i suoi test.
*   `colore_gioco.py`: Colore 21, 22 o 23 in Gioco SDR a 40 / 30 (ADR 0060), con i suoi test.
*   `mira.py`: controllo rapido della mira del telefono su un bianco fermo (ADR 0053, sezione 3b), solo un aiuto, con i suoi test.
*   `hdr10plus_film.py`: HDR10+ in Film HDR (ADR 0051), con i suoi test; `hdr10plus.json` è il manifest dei due video.
*   `cattura.py`: una cattura con i tempi della M5b, o altri con `--tempi`, copiata e controllata sul PC.
*   `grigi_scuri.py`: grigi al 10% e al 5% (ADR 0043), solo INFO, con i suoi test; `grigi-scuri.json` è il manifest del video.
*   `luce_nota.py`: prova 1, una luce conosciuta sul monitor (`docs/validation/monitor-luce-nota.md`), con i suoi test.
*   `limiti_metodo.py`: rifà i numeri di `docs/validation/limiti-del-metodo.md`, con i suoi test.
*   `video-4.json`: il video 4, uscito dall'app (QC3, ADR 0026). Serve solo a rileggere le catture vecchie.
*   `requirements.txt`: rawpy, per leggere i DNG (ADR 0009).
