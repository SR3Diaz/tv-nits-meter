# ADR 0038 — Telefoni che non riportano fuoco o apertura

*   **Stato:** accettato (autore, 2026-12-22)
*   **Data:** 2026-12-22
*   **Aggiorna:** `docs/design.md`, sezione 6 (accettazione dei frame). Nessuna soglia cambia

## Contesto

Un frame si accetta solo se fuoco e apertura sono quelli della sessione. In Camera2 però i due valori sono **facoltativi**: la documentazione li garantisce solo sui telefoni di livello FULL ([CaptureResult](https://developer.android.com/reference/android/hardware/camera2/CaptureResult), verificata il 2026-12-22). Su un telefono che non li riporta ogni frame veniva scartato. E senza l'elenco delle aperture, anche lui facoltativo, l'app si chiudeva.

## Decisione

1.  **Se un valore manca in tutti i frame, vale come uguale.** Se manca solo in alcuni, quelli diversi dal primo si scartano, come prima. Stessa regola in `core` e negli script.
2.  **Nel CSV** un valore che manca è un campo vuoto. L'app di cattura prima scriveva `null`: gli script leggono tutti e due.
3.  **Senza apertura dichiarata** la stima nominale usa f/1,8. Serve solo alla soglia "acceso" del preambolo: con f/1,2 o f/2,8 al posto di f/1,6 la cattura vera nei test dà gli stessi numeri.
4.  **Idoneità:** la fotocamera deve arrivare ai tempi della gamma, da 8,3 a 133 ms. Camera2 garantisce solo "oltre 100 ms" ai FULL. Un telefono che non ci arriva riceve il motivo, invece di una cattura che fallisce.
5.  **App di cattura della v0:** senza `--camera` sceglie la fotocamera con le regole dell'app. Prima usava sempre la 2, che è giusta solo sul Find X9.

## Limite

Se il telefono non riporta il fuoco, l'app non può accorgersi che è cambiato. Lo chiede fisso, ma non lo può controllare. Provato solo con dati finti e con una cattura vera a cui sono stati tolti i valori: **su un telefono vero è NON VERIFICATO.**
