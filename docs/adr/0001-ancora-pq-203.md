# ADR 0001 — L'ancora assoluta è la patch PQ a 203,7 nits sulla stessa TV

*   **Stato:** accettato
*   **Data:** 2026-12-08
*   **Fonte:** `docs/design.md`, sezioni "The Problem", 2 e 3; alternative A, B, C

## Contesto

La fotocamera di un telefono, letta in RAW a esposizione fissa, dà un segnale proporzionale alla luce, ma non sa quanti nits vede. Serve un riferimento assoluto. Le strade possibili sono:
*   l'ISO e il tempo dichiarati dal telefono: l'ISO nominale differisce da quello reale del 23–41% (misure DxOMark raccolte da Photons to Photos);
*   un valore di *k* per modello di telefono: tra esemplari dello stesso modello *k* varia del 3–13% (Sensors 2024), e lo spettro dello schermo usato per ricavarlo non è quello della TV;
*   uno schermo di riferimento con luminanza nota: il numero lo digita la persona e l'app non può controllarlo.

Il segnale HDR10 PQ (SMPTE ST 2084) codifica nits assoluti, e ITU-R BT.2408 fissa il bianco di riferimento a 203 cd/m². Il codice 573 a 10 bit, range limitato, vale esattamente 203,7 nits.

## Decisione

*   L'app misura solo **rapporti** tra segnali RAW. Il riferimento è la patch al codice 573 (203,7 nits), mostrata dalla stessa TV in modalità Filmmaker, nel video di calibrazione generato dal progetto.
*   k = 203,7 / S_203. I rapporti r = S / S_203 sono MISURATI; i nits L = r × 203,7 sono sempre STIMATI, con l'ipotesi "se la TV mostra 203,7 nits correttamente in Filmmaker".
*   Il calcolo usa i nits esatti del codice (203,7), non il valore nominale (203).

## Alternative

*   *k* da ISO, tempo e apertura: errore più grande delle differenze tra TV da confrontare.
*   Database di *k* per modello: ripete l'ancora non verificata del prototipo.
*   Schermo di riferimento come fonte di *k*: resta solo come controllo incrociato (CUJ 4).

## Conseguenze

*   Il limite resta: se l'intera curva della TV è più alta o più bassa, nessun controllo interno lo vede. Il controllo 100/203/400 vede solo gli errori di forma. Per questo i nits sono sempre STIMATI (regola O2).
*   Ogni TV richiede una calibrazione con il suo video, sullo stesso telefono.
*   Una TV che non arriva a 400 nits non supera il controllo di forma e non si può calibrare.
