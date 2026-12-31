# ADR 0050 — Picco in Gioco HDR, fase 2: quale picco dichiarato è più vicino alla PQ

*   **Stato:** accettato (regole dell'autore, 2026-12-26), scritto prima delle catture. **Serie su nero fatta (2026-12-27):** vince 1000, secondo 800, `docs/validation/m5b.md`. **Verifica su grigio PASS: picco 1000 confermato. Colore resta 25** (sezione 2b). Local dimming Alto: ADR 0052
*   **Data:** 2026-12-26
*   **Fonte:** ADR 0048 (fase 1). Sostituisce la sua sezione 5
*   **Priorità, aggiornata dall'autore il 2026-12-26:** prima HDR10+ in Film HDR (ADR 0051), poi questa prova, poi la LG. L'Xbox, smontata il 26, è rimontata e funziona (autore, 2026-12-27): dopo l'esito dell'HDR10+ l'autore decide se continuare subito. Prima la LG veniva per prima. Questa prova non blocca la release

**Scopo:** trovare il picco dichiarato che dà la curva più vicina alla PQ in Gioco HDR con local dimming Basso. Fino ad allora Game HDR acceso e Xbox 0 / 1000 / 1000 restano valori **provvisori**.

## 1. I video

Solo laboratorio, solo da Kodi. Sostituiscono le copie di `5k`, che non si cancellano.

**Già sulla chiavetta** (2026-12-26): i 17 video, `0k-saturazione-hdr-kodi.mp4` e `12-gamma-sdr-apl.mp4`, impronte verificate dal consigliere dell'autore.

| Serie | Manifest | Preambolo | Durata |
|---|---|---|---|
| Finestra al 10% su **nero** | `tools/v0/fase2-nero.json` | ID 0, versione 4 | 251 s |
| Finestra al 10% su **grigio** a circa 40 nits | `tools/v0/fase2-grigio.json` | ID 0, versione 5 | 237 s |

*   Per il Colore, in coda (sezione 2b): `0k-saturazione-hdr-kodi.mp4` per il 1000 e cinque copie con immagini identiche, `0k-picco-600-`, `-800-`, `-1200-`, `-1500-` e `-2000-nits.mp4` (`tools/v0/colore-picco-kodi.json`).
*   Ogni serie ha sei video, con picco 600, 800, 1000, 1200, 1500 e 2000 nits. **Cambia solo il picco del mastering**, scritto con la scala per Kodi (ADR 0030, 3b).
*   Gradini: 10, 20, 50, 100, 203, 400, 600, 700, 800, 900, 1000, 1100, 1200, 1350, 1500 e 2000 nits. I codici a 10 bit cadono lì vicino (1000 è 1004,192).
*   MaxCLL 402 e MaxFALL 41 in tutti, come `5k`. Per queste immagini non sono veri: contano perché sono uguali. Nella fase 1 un loro effetto non si è visto.
*   **Su grigio,** tra un gradino e l'altro la finestra torna a 203 nits (aggiunta di Claude). Senza, sopra il picco i gradini avrebbero la stessa luce e lo script non vedrebbe dove cambiano.
*   Le immagini di una serie sono identiche: quale video era aperto lo dice solo il nome letto sullo schermo (ADR 0048, sezione 2). All'autore basta dire il numero, per esempio "via 800".

## 2. Regole (autore)

1.  **Telefono dritto, prima della serie.** Una cattura del video 12 in Gioco SDR, a Luminosità 30: la gamma nei quattro quadranti può differire al massimo di **0,04**. Se è di più, si raddrizza il telefono e si ripete. Il 2026-12-26 quella buona era 0,035.
2.  **Per mirare si usa il rettangolo al 10%,** non quello al 2%. Da lì in poi il telefono non si tocca fino alla fine.
3.  **1000 si misura all'inizio e alla fine:** gradini uguali entro il **2%**, altrimenti nessun verdetto.
4.  **Errore di un picco N:** radice della media dei quadrati di ln(luce / PQ), sui gradini da 50 a N, con la scala migliore per quella cattura. 10 e 20 nits sono INFO.
5.  **Vince l'errore più basso.** Entro **2 punti percentuali** è pari, e tra i pari vince il picco più alto.
6.  **Confronto alla pari** (autore, 2026-12-26, aggiunto prima delle catture). Per tutti si calcola anche l'errore da **50 a 600 nits**, la zona che ogni picco copre. Il vincitore deve stare entro **2 punti** dal migliore anche lì. Se no, **nessun vincitore automatico**: si riportano le due classifiche e decide l'autore. L'errore da 50 a 1000 resta INFO.
7.  **Verifica:** il vincitore e il secondo si rimisurano su grigio. Se l'ordine si inverte di oltre 2 punti, si riporta e decide l'autore.
8.  Si riportano anche la luce massima e il gradino dove la luce si ferma (ADR 0048: non sale più di oltre il 2%).

Precisazioni di Claude: per il 1000 vale la prima cattura, la seconda serve solo al controllo. Il controllo del 2% guarda i gradini da 50 nits in su. Il secondo è il migliore tra tutti gli altri. Si giudica il verde.

**Il calcolo è stato provato sulla fase 1,** da 100 a 1000 nits: a 4,6%, c 15,2%, e 8,1%, f 17,5%, come quelli dell'autore. È un test fisso di `picco_fase2.py`.

## 2b. Ricontrollo del Colore, in coda: solo INFO (autore, 2026-12-26)

*   Con il picco vincente, Game HDR acceso e telefono fermo: una cattura a **Colore 25** e una a **26** con il video `0k` di quel picco.
*   Si riportano la somma R+G+B / bianco dei colori pieni e la luce / attesa dei dodici colori, con il metodo dell'ADR 0030, sezione 3d.
*   ~~Nessun verdetto: tra 25 e 26 sceglie l'autore.~~ Sostituito dal criterio qui sotto.
*   **Criterio (autore, 2026-12-27, scritto prima delle due catture):** si passa a **26 solo se è migliore sia nella somma sia nell'errore dei dodici colori**. Altrimenti resta 25.
    *   Somma: distanza da 1 della media R, G, B dei tre primari pieni sommati, divisi per il bianco. Errore: radice della media dei quadrati di (luce / attesa − 1) sui dodici colori, pieni e al 50% (precisazioni di Claude).
    *   "Migliore" vuol dire più basso, senza margine. Accanto si scrivono i valori vecchi a 23, 25 e 27 e quanto si spostavano le due catture a 25: dice se la differenza è solo rumore.
    *   Se in una delle due un colore non è leggibile, nessuna scelta.
    *   **Limite:** dice se i colori sono coerenti con il bianco della TV, non se sono giusti in assoluto.
*   **Se il tempo non basta, è la prima cosa da saltare.**
*   Se il vincitore lo decide l'autore, si usa il picco scelto da lui.

## 3. Impostazioni, ordine, durata

Come la fase 1 (ADR 0048, sezione 3): Kodi, Game HDR **acceso**, Xbox 0 / 1000 / 1000, Gioco HDR, local dimming Basso, Contrasto 50, Luminosità 50, ST.2084 0, ombre 0, Colore 25.

Ordine: inclinazione, 1000, 600, 800, 1200, 1500, 2000, 1000, poi il vincitore e il secondo su grigio, poi Colore 25 e 26.

**Durata: circa 1 ora e mezza,** più 30 minuti di TV accesa (STIMATO); senza il Colore circa 1 ora e un quarto. Una decina di minuti per mirare e controllare l'inclinazione, circa 6 minuti per ognuna delle nove catture delle serie, circa 5 per ognuna delle due del Colore, il resto per passare da SDR a HDR e per le analisi. Passi: `tools/v0/README.md`, sezione 14.

## 4. Limiti

*   **I picchi non si giudicano sugli stessi gradini:** 600 da 50 a 600, 2000 da 50 a 2000. Per questo c'è il confronto alla pari da 50 a 600.
*   **Kodi mostra come reagisce la TV, non quali metadati manda un gioco.** Che il picco vincente sia anche il valore giusto da dare alla calibrazione dell'Xbox è NON VERIFICATO.
*   Nella fase 1 il telefono era inclinato: quegli errori non si confrontano con questi.
*   La differenza tra i quadranti è un indizio dell'inclinazione, non una sua misura. Il limite di 0,04 viene da poche catture.
*   Due video su grigio: gli altri quattro picchi si vedono solo su nero.
*   Colore 25 contro 26: una cattura per valore. Uno scatto sposta la somma di circa 0,03 (STIMATO dalle catture a 23, 25 e 27).
*   Vale per questa TV, con local dimming Basso e finestra al 10%.
