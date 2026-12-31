# ADR 0037 — CSV alla versione 4: la gamma senza calibrazione non scrive niente in nits

*   **Stato:** accettato (autore, 2026-12-22: "va bene togliere i nits dal CSV dell'app")
*   **Data:** 2026-12-22
*   **Aggiorna:** ADR 0025, punto 9, e ADR 0027, punto 4, solo per la gamma senza calibrazione

## Decisione

1.  `schemaVersion` passa a **4**. Le versioni 2 e 3 si leggono ancora.
2.  **Gamma senza calibrazione:** le chiavi e le colonne che esistono solo con la calibrazione HDR (nits, S delle patch a 100, 203 e 400, k, c, controlli incrociati, picco e sustained, avviso sullo spettro, lista di controllo) **non si scrivono, nemmeno vuote.** Un campo "nits" vuoto farebbe pensare a un numero mancante.
3.  **Con una calibrazione,** e per gli altri video, le colonne restano quelle della versione 3.
4.  **Colonne nuove** `ratio_q1`…`ratio_q4`: per ogni grigio, il rapporto con il bianco in ognuno dei quattro quadranti della zona (ADR 0039). Colonna `settling`: quanto cambia la luce dalla prima alla seconda metà della patch (ADR 0040). Vuote per gli altri video.
5.  Il blocco dei frame non cambia: gli script rileggono il CSV dell'app e danno gli stessi numeri (21 catture vere, MISURATO).

Il lettore cerca chiavi e colonne per nome, quindi un campo che manca vale "nessun numero".
