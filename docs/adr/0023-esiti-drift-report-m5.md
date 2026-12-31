# ADR 0023 — Esiti del drift report di fine M5

*   **Stato:** accettato
*   **Data:** 2026-12-16
*   **Decisione dell'autore**, sul drift report del 2026-12-16 (fuori dal repository, come gli altri report)
*   **Fonte:** `docs/validation/m5.md`; ADR 0012 (stesso schema), 0021, 0022

## Contesto

Il drift report di fine M5 ha confrontato il design con quello che la M5 ha misurato e deciso. Ha trovato sette differenze:

1.  "Filmmaker" come modalità di riferimento in design, CONSTRAINTS (O2), `Reading.kt`, testi dell'app e `analyze_dng.py`, mentre l'ADR 0022 supporta Film.
2.  Riga M5 della tabella delle milestone, Verification Plan e Q5 senza l'esito reale.
3.  Riga degli errori su posizionamento e stato della TV ancora "non quantificata".
4.  Sfarfallio da PWM lento, che fa uscire SATURO invece di BANDING, e scala di esposizioni non adatta a 120 Hz.
5.  Liste di controllo senza riscaldamento, senza local dimming, e con "HDR Tone Mapping", che forse non c'è sul QN90A.
6.  Distanziale nel design e nell'app, mentre la validazione ha usato scatola e treppiede.
7.  `checklistConfirmed`, che registra solo la spunta.

## Decisione

**Si correggono ora (punti 1–3):**

1.  **"Film (Movie)" è la modalità di riferimento.** Cambiano:
    *   design: righe dell'ipotesi, CUJ, sezione 2, lista di controllo Samsung e generica, esempio JSON, regola delle stringhe;
    *   CONSTRAINTS O2, `Reading.kt` e README, che ripetono la frase di O2;
    *   testi dell'app:
        *   valore predefinito del campo: "Film", uguale in tutte le lingue;
        *   esempio nel suggerimento;
        *   liste di controllo: Samsung "Film, non Filmmaker", generica "Film o Cinema";
        *   "Cosa fare" di SATURO, che ora nomina lo sfarfallio di Filmmaker;
    *   `analyze_dng.py`.

    I CSV già scritti non si toccano: la nota sull'etichetta sbagliata è in `m5.md`.
2.  **Design, riga M5 e Verification Plan:** esito reale, cioè 2 giorni, K3 non giudicato, ADR 0022. "Coerenza tra le finestre" diventa la stabilità di c (ADR 0021). In Q5 c'è "scheda tecnica" al posto di "report di fabbrica".
3.  **Design, riga degli errori su posizionamento e stato della TV:** i numeri misurati sul QN90A. Tre calibrazioni di fila col telefono fermo danno 0,95%. Mentre la TV si scalda, le misure calano di circa l'1% ogni 10 minuti. Tra giorni diversi resta non quantificata.

**Vanno in "Per dopo la M5", da chiudere prima della release (punti 4–7):**

4.  Sfarfallio da PWM lento e scala di esposizioni a 120 Hz, insieme al supporto di Filmmaker.
5.  Liste di controllo: riscaldamento (durata da decidere), local dimming, "HDR Tone Mapping" (l'autore controlla se esiste nel menu del QN90A).
6.  Distanziale: o si allineano design e istruzioni dell'app a quello che è stato validato (supporto fermo o treppiede), o lo si valida.
7.  `checklistConfirmed`: il design dirà che registra solo la spunta, non che le impostazioni corrispondono alla lista.

## Conseguenze

*   **Cambia solo testo**, nessuna soglia e nessuna logica. Il valore predefinito del campo della modalità resta uguale in tutte le lingue ("Film"): `cWarnings` e la dispersione confrontano la modalità come testo esatto, e un valore tradotto separerebbe le sessioni di uno stesso utente che cambia la lingua del telefono.
*   **Confronto tra un CSV vecchio e uno nuovo.** `cWarnings` e la dispersione confrontano solo misure con la stessa modalità. Un CSV vecchio con "Filmmaker" e uno nuovo con "Film" non si confrontano tra loro, anche se la TV era nella stessa modalità. È accettato: le misure da confrontare sono quelle nuove.
*   **Prima della release** vanno chiusi i punti 4–7, oppure il README e l'app devono dire esplicitamente che restano aperti.
