# ADR 0054 — Gioco SDR: Dettaglio ombre −1 rende la gamma più piatta?

*   **Stato:** accettato (regole dell'autore, 2026-12-28), prima delle catture. **Esito (2026-12-28): nessun verdetto,** il ritorno non torna; Dettaglio ombre resta 0. Una ripetizione era stata preparata (ADR 0063), annullata dall'autore prima delle catture
*   **Data:** 2026-12-28
*   **Fonte:** ADR 0046 (BT.1886 −1, ombre 0), ADR 0049 (Luminosità 30), ADR 0053 (cattura `inclinazione` della stessa sera)
*   **Priorità:** prova breve, telefono già montato. Non blocca la release

**Domanda:** con BT.1886 −1, Dettaglio ombre a **−1** rende la gamma più piatta di **0** senza togliere luce al bianco?

## Impostazioni e ordine

**Fisse:** Gioco SDR, Contrasto 40, Luminosità 30, Colore 21, BT.1886 −1, guadagno R−1 V−1 B0, local dimming Basso, Caldo2. Video 12, Xbox con VLC. **Cambia solo Dettaglio ombre.** Telefono fermo dalla cattura `inclinazione`.

1.  **Lettura del menu,** anche per vedere se cambiare ST.2084 ha toccato l'SDR.
2.  **Barra 17 di Black Clipping (AVS HD 709) a ombre −1, a occhio.** Se sparisce la prova finisce: nessuna cattura, resta 0.
3.  Cattura `ombre-1`.
4.  Cattura `ombre0`.

Il primo riferimento a ombre 0 è `out/st-basso/inclinazione`, di circa due ore prima.

## Regole (autore)

*   **Ritorno:** `ombre0` uguale a `inclinazione` entro **0,02** su ogni grigio **dal 20 all'80%**. Se no, nessun verdetto.
*   **−1 è un candidato solo se valgono tutte:**
    *   a) la differenza tra gamma massima e minima, dal 20 all'80%, scende di almeno **0,02** rispetto alla media dei due riferimenti;
    *   b) la media resta tra **2,15 e 2,25**;
    *   c) il bianco cambia **meno dell'1%**;
    *   d) la barra 17 si vede ancora.
*   **"Al limite":** se il miglioramento di a) è tra **0,015 e 0,025** decide l'autore a occhio.

Precisazioni di Claude, scritte prima delle catture:

*   Il ritorno era su ogni grigio; al 90% un errore di 0,02 vale solo lo 0,2% di luce, meno di quanto variano i bianchi dentro la cattura di stasera (0,47%). L'autore ha accettato di giudicare dal 20 all'80%. Il 90% si riporta.
*   La media di b) è quella dei sette grigi dal 20 all'80%. Il bianco di c) si confronta con la media dei due riferimenti.
*   Se b), c) o d) non valgono, −1 è scartato anche con a) al limite.

## Previsioni, STIMATE, scritte prima

*   **Consigliere:** differenza da 0,08 a circa 0,055, effetto quasi solo tra 20 e 40%.
*   **Claude:** lo stesso, circa **0,055** (da 0,079). È l'effetto di ombre −1 misurato il 23 dicembre a Luminosità 25 e BT.1886 0, sommato alla curva di stasera: +0,039 al 20%, +0,027 al 30%, +0,016 al 40%, +0,012 al 50%. Miglioramento atteso 0,024: **"al limite" è l'esito più probabile.** Il grigio al 20% dovrebbe avere circa il 6% di luce in meno.

## Esito (2026-12-28): nessun verdetto, Dettaglio ombre resta 0

Numeri in `docs/validation/m5b.md`. Il ritorno a ombre 0 differisce da `inclinazione` fino a **0,048** (all'80%), oltre il limite di 0,02. Barra 17 a ombre −1 ancora visibile (dichiarato dall'autore). Valori di Gioco SDR letti uguali dal menu (autore): cambiare ST.2084 in HDR non li ha toccati.

## Limiti

*   Una cattura a ombre −1. In una coppia di catture della stessa sera, il 19 dicembre, la gamma si ripeteva entro 0,003 per grigio (MISURATO); stasera i bianchi variano di più.
*   Il primo riferimento è di circa due ore prima.
*   Sotto il 20% non c'è nessuna misura: la barra 17 è a occhio.
*   Gioco 40 / 30 / ombre 0 resta il valore di riferimento finché l'autore non decide.

Script: `tools/v0/prove_finali.py ombre`. Passi: `tools/v0/README.md`, sezione 19.
