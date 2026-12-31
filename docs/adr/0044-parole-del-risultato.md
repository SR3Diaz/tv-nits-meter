# ADR 0044 — Parole del risultato: "più chiaro", curva più vicina, "Lettura riuscita"

*   **Stato:** accettato (autore, 2026-12-22)
*   **Data:** 2026-12-22

## Contesto

Nelle prime foto delle schermate "troppo chiaro" compariva anche per uno scarto di +0,4%, e "Esito: OK" faceva pensare che la TV fosse a posto.

## Decisione

1.  **"Più chiaro del riferimento" / "Più scuro del riferimento"** al posto di "troppo chiaro" / "troppo scuro" dell'ADR 0039, sempre con la percentuale. La regola dei quattro quadranti non cambia e non c'è nessuna soglia nuova.
2.  **"Lettura riuscita"** al posto di "Esito: OK", con la frase "Non vuol dire che la TV è regolata bene".
3.  **Una frase in alto:** la curva più vicina tra 2,2, 2,4 e sRGB, e il grigio più lontano dal riferimento scelto.
    *   La più vicina è quella con la media dei quadrati degli scarti di luce più piccola. Si scrive "delle tre, la più vicina", non "vicino a": senza una soglia l'app non sa dire quanto vicino è abbastanza, e una TV può essere lontana da tutte e tre.
    *   Il calcolo sta in `core` (`Reference.closest`, `Gap.largest`), con i test.

## Limite

Tra due curve quasi alla stessa distanza, un piccolo errore di lettura può cambiare quale esce come la più vicina. Lo scarto più grande è spesso su un grigio scuro, dove la lettura è anche più incerta: l'intervallo sta nell'elenco sotto, non nella frase.
