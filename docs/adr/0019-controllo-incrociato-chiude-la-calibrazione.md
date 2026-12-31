# ADR 0019 — Dopo il controllo con lo schermo di riferimento la calibrazione si cancella

*   **Stato:** accettato
*   **Data:** 2026-12-14
*   **Decisione dell'autore**, dopo la revisione della M4 (`/code-review` medium dei commit da `ef411cb` a `fd23d0f`)
*   **Fonte:** ADR 0010; design, CUJ 4 e sezione 9

## Contesto

Nel controllo incrociato (CUJ 4) la persona appoggia il telefono su un altro schermo. Fino ad ora la calibrazione della sessione restava valida e Misura restava acceso. Se poi la persona rimetteva il telefono davanti alla TV e misurava, k, S_203 e la forma dei quadranti venivano dalla mira di prima: l'esito poteva essere OK con un numero sbagliato. Solo un errore di mira grande dava `NON_RIEMPITA`. L'ADR 0010 dice che la calibrazione vale finché il telefono non si sposta.

## Decisione

Alla fine di ogni controllo incrociato, riuscito, fallito o interrotto, la calibrazione della sessione si cancella (`Session.crossChecked`), come dopo una calibrazione interrotta. Misura e Controllo si spengono e compare "Prima calibra". Nessun avviso al posto della cancellazione.

`Session` passa da `app` a `core`, così la regola ha il suo test (`SessionTest`), rosso con il codice di prima.

## Conseguenze

*   Un controllo incrociato per calibrazione. Per misurare dopo il controllo serve un'altra calibrazione in Filmmaker (circa 2 minuti).
*   Il controllo sta solo nell'intestazione del CSV del controllo, non più nei CSV delle misure successive: dopo il controllo non ci sono misure con la stessa calibrazione. Cambia il punto 3 dell'ADR 0010 per la parte "controlli incrociati".
*   Onestà dei numeri: nessuna misura usa più una calibrazione fatta prima di spostare il telefono sul monitor.

## Alternative

*   **Avviso "ricalibra" senza cancellare:** respinta dall'autore. Un avviso si può ignorare, e la misura uscirebbe con esito OK.
