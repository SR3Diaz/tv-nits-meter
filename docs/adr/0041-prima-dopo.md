# ADR 0041 — Confronto prima / dopo: solo differenze, solo sugli stessi grigi

*   **Stato:** accettato (autore, 2026-12-22)
*   **Data:** 2026-12-22

## Decisione

1.  Dal risultato si sceglie una misura della gamma **fatta prima sulla stessa TV, con la stessa versione del video** (aggiunto il 2026-12-23: HEVC e H.264 non si confrontano, ADR 0042). La modalità può essere diversa, ed è scritta accanto alla data.
2.  Si confrontano **solo i grigi letti in tutte e due**. Le due medie si rifanno su quei grigi.
3.  Per ogni grigio: gamma prima e dopo, e quanto è cambiata la luce rispetto al bianco, con l'intervallo dei quadranti.
4.  **Nessun giudizio:** mai "migliorato" o "peggiorato".
5.  Vale solo se il telefono non si è mosso. L'app non lo può controllare e lo scrive accanto ai numeri.

## Limite

Ogni grigio si confronta con il bianco della sua misura. Se cambia solo la luminosità di tutto lo schermo, il confronto non lo mostra: servirebbero i nits (ADR 0034).
