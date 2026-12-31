# ADR 0026 — Video della gamma con APL costante, segmentazione per fronti

*   **Stato:** accettato (autore, 2026-12-18), con le risposte a QC1–QC3 e due aggiunte
*   **Data:** 2026-12-18
*   **Decisione dell'autore** (2026-12-18): la gamma misurata su finestre circondate di nero puro non vale su TV con local dimming. Il passo 3 della M5b è fermo finché la gamma non è affidabile.
*   **Fonte:** `docs/validation/m5b.md` (passo 2); `docs/design-m5b.md`, sezione 7; ADR 0011, 0013, 0024, 0025

## Contesto

Nella prova del passo 2 il video 4 ha i grigi in una finestra al 10% e il nero puro tutto intorno e tra una patch e l'altra. In Gioco via Xbox ha dato una gamma di 2,46 con BT.1886 0 e di 2,95 con BT.1886 −2 e la Luminosità a 20. L'autore sospetta il local dimming, e altri utenti con pannello VA vedono lo stesso: NON VERIFICATO. Le spiegazioni possibili sono due:
*   la TV abbassa la retroilluminazione delle zone in modo diverso per un grigio e per un bianco;
*   le decisioni che la TV prende sulla scena intera (APL, cioè il livello medio dell'immagine) cambiano molto tra "bianco su nero" e "grigio scuro su nero". L'APL della luce va da circa 0,3% a 10% del bianco.

Sugli OLED c'è lo stesso problema con l'ABL, che abbassa la luminosità quando sale l'APL.

Il nero tra le patch è anche il modo in cui oggi si riconoscono le patch (`Segmenter`: tratti accesi sopra una soglia, durate in ordine). Togliere il nero cambia la segmentazione.

## Decisione (proposta)

1.  **Video nuovo della gamma, ID 12** (`12-gamma-sdr-apl.mp4`, `bt709`, senza metadati HDR), con l'opzione scelta nella sezione 7 del progetto. **Opzione 2** (QC2): finestra al 10% e sfondo che cambia con la finestra, così che l'APL resti al 18%.
    *   **Il 18% è in luce lineare, non sui valori del segnale** (aggiunta dell'autore). Per ogni segmento: APL = a · V_f^2,2 + (1 − a) · V_s^2,2 = 0,18, con V = (codice − 64)/876 la V esatta del codice, a l'area vera della finestra generata (10,01%) e gamma 2,2 nominale. Lo sfondo è quindi V_s = ((0,18 − a · V_f^2,2) / (1 − a))^(1/2,2), arrotondato al codice.
    *   **Livelli dello sfondo:** col bianco codice **355** (V 0,332); col grigio al 20% codice 482; con la patch nera codice **486** (V 0,482). Assestamento iniziale: schermo intero al codice 466 (0,18^(1/2,2)).
    *   La gamma vera della TV non è 2,2: con un'altra gamma l'APL resta quasi fermo, ma non esattamente al 18%. È voluto: la formula deve dipendere solo dal segnale.
    *   Stessi grigi del video 4 (90%–20%) alternati al bianco, stesse durate (bianchi 5 s, grigi 8 s, A3), **nessun nero tra le patch**.
    *   In più una **patch nera nel contesto**: finestra nera con lo sfondo all'APL di prova, 8 s, tra gli ultimi due bianchi. Misura la luce parassita (alone del pannello e riflessi nell'obiettivo) e la fioritura del local dimming. **L'alone misurato va nel report come INFO e non si sottrae dai grigi** senza un'altra decisione (aggiunta dell'autore).
    *   Il preambolo resta su nero, come in tutti i video, seguito da 5 s di nero. Poi 8 s di schermo all'APL di prova (assestamento, ruolo `gammaSettle`, nessuna misura; 8 s per la regola A3 delle durate) e la sequenza. Dopo l'ultimo bianco, 5 s di nero.
    *   Il manifest scrive il codice dello sfondo di ogni segmento (`surroundCode`); `test_manifest.py` lo ricalcola dalla formula.
2.  **Il video 4 resta** fino alla prova della sezione 7 del progetto: serve da controllo "su nero". **QC3:** esce dall'app prima della release se C2 passa e se il video 12 riconosce le patch anche in Film. Dati e file restano in git e in `docs/validation/m5b.md`.
3.  **Segmentazione per fronti** per le sequenze con sfondo (campo `surround` nel manifest):
    *   preambolo letto come oggi, con la soglia di acceso di tutti i video (`ON_NITS`, circa 10 nits). Il preambolo è al codice 509 (circa 45 nits con un bianco a 200 e gamma 2,2): resta sopra la soglia anche con un bianco di 100 nits e gamma 2,6 (circa 17 nits, STIMATO);
    *   dopo il preambolo, un **fronte** è un cambio di S di almeno il **10%** (`EDGE_MIN_CHANGE`) tra la mediana dei 3 frame utili prima e dei 3 dopo, che dura almeno 3 frame utili;
    *   "frame utile", solo per i fronti, è un frame non saturo con almeno lo **0,2%** del fondo scala (`EDGE_MIN_FRAC`). Sotto il 3% (ADR 0011) un frame serve a trovare i fronti ma non dà mai numeri;
    *   precisazione (2026-12-19, prima della prova alla TV): al tempo di esposizione più lungo un frame sotto lo 0,2% è utile lo stesso e vale quel limite ("buio"). Senza, il nero prima e dopo la sequenza non avrebbe frame utili e il primo e l'ultimo fronte non si vedrebbero;
    *   precisazione (2026-12-19, prima della prova): i cambi a meno di 1 s l'uno dall'altro (`SETTLE_S`, l'assestamento che c'è già) sono un fronte solo, e contano se il livello finale è diverso di almeno il 10% da quello iniziale. Serve per le rampe lente: al passo 2, con BT.1886 −2, il grigio al 20% dopo il nero è salito da 82 a 131 DN/s in 1,6 s. L'istante del fronte è a metà tra l'ultimo frame utile di prima e il primo di dopo; gli ultimi 0,2 s di ogni patch non entrano nei numeri. Le soglie del 10%, dello 0,2% e delle durate non cambiano;
    *   gli intervalli tra due fronti si abbinano in ordine ai segmenti del manifest, con le durate entro il 10% (`SYNC_TOL`, D2). Un intervallo fuori tolleranza fa perdere la sincronia da lì in poi, come oggi.
4.  **ADR 0024 cambiato:**
    *   punto 3 (`GAMMA_ON_NITS` = 1 nit) tolto: con i fronti la soglia di acceso serve solo al preambolo. Sparisce anche il rischio "nero sopra 1 nit, sincronia persa su tutto il video";
    *   punto 4: le condizioni del passo 2 sono state misurate (`m5b.md`); al loro posto valgono i criteri C1 e C2 della sezione 7 del progetto. **QC1:** C2 si fa in Gioco con local dimming Basso contro Alto (cambia una sola cosa). **C2 vale solo se il video 4 di controllo mostra tra Basso e Alto una differenza di gamma media oltre 0,05** (la soglia di C2); altrimenti C2 è "non giudicabile", non PASS (aggiunta dell'autore, scritta prima della misura);
    *   copertura: il grigio più scuro misurabile si calcola con la k della sessione. Il 2,8 nits dell'ADR 0024 non vale per tutte le sessioni: il 2026-12-18 era circa 4,0;
    *   **limite dei 4 nits (scelta A, autore):** un grigio sotto il 3% del fondo scala a 133 ms non ha numero e prende l'avviso dei grigi senza numero (passo 4). La gamma media si calcola sui grigi con un numero;
    *   punti 1 (scala lenta) e 2 (gradino singolo) invariati.
5.  **ADR 0025 cambiato:** il punto 7 giustificava 160 nits con la copertura di 2,8 nits. Con la copertura della sessione, a 160 nits e gamma 2,4 il grigio al 20% può restare senza numero: lo dice l'avviso prima del Play. Il valore 160 resta (QB2).
6.  **Costanti nuove, provvisorie:** `EDGE_MIN_CHANGE` = 0,10, `EDGE_MIN_FRAC` = 0,002, APL di prova 0,18. Si confermano con la prova della sezione 7 del progetto; un valore diverso richiede un altro ADR.

**Esito della prova (2026-12-19, `docs/validation/m5b.md`, passo 2b):** C1, C2-controllo e C2 PASS sul QE50QN90A. `EDGE_MIN_CHANGE`, `EDGE_MIN_FRAC` e l'APL di prova restano come scritti. Il video 12 è stato riconosciuto anche in Film, via Xbox con VLC: la condizione di QC3 per togliere il video 4 dall'app è soddisfatta.

**QC3 fatto (2026-12-23).** Il video 4 non è più in `patterns/manifest.json`, quindi nemmeno nell'app e nei video della release. La sequenza, identica, sta in `tools/v0/video-4.json`: serve a rileggere le catture vecchie (`m5b_passo2.py`, `gamma_info.py`) e a rigenerare il file. L'ID 4 non si riusa.

## Conseguenze

*   Il passo 3 della M5b riparte solo se C2 passa. Se C2 non passa, si torna al progetto.
*   Il preambolo occupa l'ID 12: ne restano 3 (13–15).
*   `Segmenter` ha due modi: tratti accesi (video 1–11) e fronti (video 12). Il primo non cambia, quindi calibrazione e misura restano come sono. Il secondo si scrive con il TDD e il doubt-driven-development (misura e sincronia).
*   La gamma resta quella della catena lettore + TV con questo video. Con l'APL costante dipende meno da come la TV reagisce alla scena: quanto meno lo dice C2, ed è NON VERIFICATO prima della prova.
*   La patch nera nel contesto vale di solito molto meno del 3% del fondo scala: si riporta come INFO, "STIMATA fuori dalla zona valida", e non corregge i rapporti. Una correzione per la luce parassita si decide dopo, con i dati.

## Alternative

Opzioni 1 e 3 e la domanda D nella sezione 7 del progetto. Inoltre:
*   **Separatori a un livello fisso al posto del nero** (per esempio uno sfondo al 35% tra un grigio e l'altro), con la soglia di acceso di oggi. Respinta: i grigi al 20% e al 30% stanno sotto il separatore e una soglia sola non li distingue; servono comunque i fronti.
*   **Segmentazione solo per tempo**, ancorata alla fine del preambolo. Più semplice, ma un lettore che rallenta o salta frame (Xbox, USB) sposta tutto senza accorgersene. Respinta: i fronti con le durate in ordine danno lo stesso controllo di oggi.
