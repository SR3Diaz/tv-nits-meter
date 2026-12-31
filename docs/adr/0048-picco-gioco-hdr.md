# ADR 0048 — Picco in Gioco HDR: quale valore di nits dare all'Xbox

*   **Stato:** accettato per la fase 1 (regole dell'autore, 2026-12-26), scritto prima di ogni cattura. La fase 2 è nell'ADR 0050
*   **Data:** 2026-12-26
*   **Richiesta dell'autore:** trovare il miglior valore di nits da dare all'Xbox in Gioco HDR con local dimming Basso. **Non è una calibrazione.** Sostituisce ogni richiesta precedente sul picco, su 1000 nits e su Game HDR
*   **Priorità:** la fase 1 si fa prima della LG (autore, 2026-12-26). Questa prova non blocca la release
*   **Fonte:** ADR 0030, sezione 3b (i video per Kodi); ADR 0025 (metadati dei video 5–11)

## 1. I video

Solo laboratorio, non si pubblicano, **solo da Kodi**. Manifest: `tools/v0/picco-kodi.json`.

| File | Picco del mastering per Kodi | MaxCLL / MaxFALL |
|---|---|---|
| `5k-scala-pq-kodi.mp4` (c'era già) | 1000 | 402 / 41 |
| `6-scala-pq-m10000.mp4` (c'era già) | 10000 (vedi sotto) | 10000 / 10000 |
| `5k-picco-400-nits.mp4`, `-600-`, `-800-`, `-1200-`, `-2000-`, `-4000-` | quello del nome | 402 / 41 |

*   Le sei copie hanno le stesse immagini di `5k`, fotogramma per fotogramma. Cambia solo il picco, scritto con la stessa scala: `L(400,50)` … `L(4000,50)`.
*   Il 6 è il file normale. Da Kodi il suo valore esce 10000 volte troppo grande e l'autore lo considera 10000. In Film il video 9 da Kodi si comportava così (ADR 0030, 3b); in Gioco è NON VERIFICATO.
*   Scala: 100, 200, 300, 400, 500, 600, 700, 800, 1000, 2000, 4000 e 10000 nits nominali, finestra al 10% su nero.

**Il 6 cambia tre valori, non uno.** Rispetto a `5k` cambiano il picco, MaxCLL e MaxFALL. Quindi:

*   se a e c **non cambiano**, la TV non guarda nessuno dei tre a questi livelli;
*   se **cambiano**, guarda i metadati dichiarati, ma non si sa quale: lo dice il video 9 (sezione 4).

## 2. Come si distinguono i video

Le immagini sono identiche, quindi lo è anche il preambolo: **dalla cattura nessuno script può distinguere `5k` dalle sue copie.** Cambiare il preambolo toglierebbe l'identità delle immagini, che qui conta di più.

1.  L'autore legge il **nome del file sullo schermo**, con il video in pausa, e lo scrive insieme al "via". Lo rilegge a fine cattura.
2.  Quel nome, non quello della lista, va in `cattura.py --video` e finisce in `video.txt`.
3.  `picco_gioco_hdr.py` rifiuta la cattura se `video.txt` manca o non è il video previsto per quella cartella. In più controlla il preambolo, che distingue da solo i video 5 e 6.

Resta un errore possibile: leggere male il nome. Nella fase 1 riguarda solo l'originale `5-scala-pq-m1000.mp4` e le copie, che hanno il preambolo di `5k`.

## 3. Fase 1: impostazioni, ordine, durata

**Fermi per tutta la prova:** Kodi (60 Hz, Pixel shader, scaler HQ 0%, "Regola modalità HDR dello schermo" accesa), Xbox a 24 Hz disattivati, Gioco HDR, local dimming Basso, Contrasto 50, Luminosità 50, ST.2084 0, Dettaglio ombre 0, Colore 25. Il resto come nell'ADR 0031: guadagno 0/0/0, Caldo2, Spazio colore Auto. TV accesa da 30 minuti, telefono mai toccato.

**Versione di Kodi:** la stessa delle prove del 19–20 dicembre (dichiarata dall'autore, 2026-12-26), cioè la 21.2 dell'ADR 0030. Il numero non è stato riletto in questa sessione.

| Cattura | Game HDR | Calibrazione dell'Xbox | Video |
|---|---|---|---|
| a | acceso | 0 / 1000 / 1000 | `5k-scala-pq-kodi.mp4` |
| b | acceso | 0 / 1000 / 1000 | `5k-scala-pq-kodi.mp4`, ripetuto |
| c | acceso | 0 / 1000 / 1000 | `6-scala-pq-m10000.mp4` |
| d | acceso | circa 400 / 400, poi si rimette 0 / 1000 / 1000 | `5k-scala-pq-kodi.mp4` |
| e | spento | 0 / 1000 / 1000 | `5k-scala-pq-kodi.mp4` |
| f | spento | 0 / 1000 / 1000 | `6-scala-pq-m10000.mp4` |
| g, solo se a e c cambiano, **subito dopo c** | acceso | 0 / 1000 / 1000 | `9-scala-pq-m10000-cll402.mp4` |
| h, solo se e ed f cambiano, **subito dopo f** | spento | 0 / 1000 / 1000 | `9-scala-pq-m10000-cll402.mp4` |

*   Kodi si chiude e si riapre dopo ogni calibrazione. Per d si scrivono i valori davvero ottenuti.
*   La fase 1 si fa prima della LG, che sarà un altro giorno (autore, 2026-12-26).
*   Sei catture da 225 secondi (fino a otto con il video 9), circa 5 minuti l'una con i controlli, più due calibrazioni da circa 5 minuti: **circa 40–45 minuti**, fino a 55 con g e h, più 30 di TV accesa (STIMATO).
*   Passi e comandi: `tools/v0/README.md`, sezione 12.

## 4. Regole (autore), scritte prima di misurare

*   **Ripetibilità:** b uguale ad a entro il **2% su ogni gradino**, compresi quelli oltre 1000 nits. Altrimenti **nessun verdetto**, neanche per e e f.
*   **"Cambia":** almeno un gradino **da 100 a 1000 nits** diverso di oltre il **4%**, in luce assoluta. I gradini oltre 1000 si riportano come INFO e non decidono.
*   **a contro d:** Kodi usa la calibrazione dell'Xbox?
*   **a contro c, ed e contro f:** in Gioco la TV guarda il picco dichiarato? Vale con il limite della sezione 1.
*   **Video 9 (autore, 2026-12-26, scritta prima delle catture):** rispetto a `5k` cambia solo il picco del mastering.
    *   Se a e c risultano diversi si fa subito con Game HDR acceso (g); se e ed f risultano diversi si fa anche con Game HDR spento (h). Il controllo si fa sul posto, prima di muovere il telefono.
    *   Si confronta con `5k` nello stesso stato di Game HDR: g con a, h con e. Se cambia oltre il 4%, la TV guarda il **picco del mastering**. Se non cambia, guarda **MaxCLL o MaxFALL** e le sei copie non servono.
*   **Si riporta sempre da quale gradino la luce non sale più di oltre il 2%:** il primo dopo il quale nessun gradino è più luminoso di così.

Precisazioni di Claude: si giudica il verde, come tutte le curve finora. Un gradino non leggibile o non lineare entro il 2% fa rifare la cattura.

## 5. Fase 2: decide l'autore (superata dall'ADR 0050)

**Se la TV guarda il picco dichiarato:** catture con le sei copie. `picco_gioco_hdr.py` le legge già (cartelle `picco-400` … `picco-4000`) e le mette in tabella, senza verdetti. Le regole si scrivono prima di misurarle. Se è un'altra serata, o il telefono è stato toccato, `5k` si rifà due volte.

**Se la curva è fissa:** le copie non servono. **Proposta, solo progetto: niente è stato generato.**

1.  **Gradini fitti.** Finestra al 10% su nero, da Kodi, stessi metadati di `5k`: 203, poi 500, 600, 700, 800, 900, 1000, 1200, 1400, 1600, 2000, 2500, 3000 e 4000 nits, poi 203 ripetuto. Durate alternate di 8 e 10,5 secondi, circa 4 minuti (STIMATO). Il 203 finale deve tornare entro il 2%. Dà il punto in cui la luce smette di salire tra due gradini vicini.
2.  **Grigio fermo.** Una finestra grigia a 203 nits resta sotto il telefono. Lontano da lì, sul bordo dello schermo, una seconda zona passa da nero a 1000, 4000 e 10000 nits, 10 secondi l'una, tornando ogni volta al nero. Prima con la zona al 10% dello schermo, poi al 25%.
    *   Si confronta il grigio con la zona accesa e con la zona spenta. Soglia proposta: si scurisce se scende di oltre il 4%.
    *   Gli stessi passaggi si ripetono con la finestra sotto il telefono **nera**: dicono quanta luce della zona arriva al telefono, che può nascondere uno scurimento.
    *   Serve estendere `gen.py`, che oggi mette una sola finestra al centro nei video con il preambolo.

**Esito della fase 1 (2026-12-26, `docs/validation/m5b.md`):** ripetibilità PASS (0,3%). Kodi non usa la calibrazione dell'Xbox (0,9%). La TV guarda il picco del mastering con Game HDR acceso (−21,8% a 1000 nits) e spento (−34,7%); il video 9 fa come il 6. Vale quindi il primo caso qui sopra: le sei copie servono. Decide l'autore.

## 6. Limiti

*   **Nella fase 1 il telefono era storto** (autore, 2026-12-26): mirava con la finestra al 2% e il treppiede è basso. È rimasto fermo per tutte le catture, quindi i confronti tra una e l'altra valgono; la vicinanza alla PQ può contenere un po' di quell'errore.
*   **Kodi mostra come reagisce la TV, non quali metadati manda un gioco.** Se Kodi ignora la calibrazione dell'Xbox, un gioco può usarla lo stesso.
*   Finestra al 10% su nero: con una zona luminosa più grande il picco può essere più basso.
*   I nits sono **STIMATI**: contano i rapporti. I valori dei gradini sono quelli nominali del video.
*   I gradini sono larghi: tra 1000 e 2000 non c'è niente. **La fase 1 non dà il valore finale**, solo un intervallo.
*   Se la luce sale piano fino all'ultimo gradino, come in Film con il video 6 il 2026-12-18, un punto di arresto netto non c'è e il valore da dare all'Xbox è una scelta, non una misura.
*   a e b sono vicine nel tempo: non dicono se la TV si sposta entro la fine della serata. La soglia del 4% lascia un margine, non una garanzia.
*   Vale per questa TV, con local dimming Basso.

## Alternative

*   **Un preambolo diverso per ogni copia:** respinta, le immagini non sarebbero più identiche.
*   **Distinguere le copie dal solo nome della cartella:** respinta. Un video aperto per sbaglio passerebbe senza avviso.
