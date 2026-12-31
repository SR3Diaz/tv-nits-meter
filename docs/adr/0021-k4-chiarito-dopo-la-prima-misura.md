# ADR 0021 — K4 della M5 chiarito dopo la prima misura: c stabile tra le misure HDR10 della stessa sessione

*   **Stato:** accettato
*   **Data:** 2026-12-15
*   **Decisione dell'autore** (strada B), durante il giorno 1 della M5
*   **Fonte:** `docs/validation/m5.md`, criteri e giorno 1; design, sezione 2 (indicatore c); ADR 0015

## Contesto

I criteri K1–K4 della M5 sono stati approvati prima delle misure (commit `9c044d0`). Il testo di K4 diceva: "in ogni misura HDR10, la patch di controllo a 203 del video di misura resta vicina alla calibrazione (indicatore c, nessun C_CAMBIATO col telefono fermo) — entro il 5% (`Thresholds.C_CHANGE_MAX`)".

Il testo si poteva leggere in due modi:

*   **alla lettera:** |c − 1| entro il 5%;
*   **come la regola dell'app:** c non si sposta oltre il 5% tra le misure (C_CAMBIATO, design sezione 2).

La prima misura HDR10 del giorno 1 ha dato c = 0,924. Lo stesso valore c'era già nella M4 (0,923 e 0,919): il video di misura ha metadati a 10000 nits, quello di calibrazione a 1000, e la TV adatta i mezzitoni ai metadati. Il design lo prevede: c non scarta mai una misura. Il valore era nei dati prima che il criterio fosse scritto, e Claude non l'ha visto: l'ambiguità è un errore di Claude.

Scegliere la lettura dopo aver visto i dati è l'errore dell'ADR 0015. Per questo la scelta l'ha fatta l'autore.

## Decisione

K4 si legge così: **c resta stabile entro il 5% tra le misure HDR10 della stessa sessione** (`Thresholds.C_CHANGE_MAX`), cioè con la stessa calibrazione, nella stessa modalità della TV e col telefono fermo.

Il chiarimento è arrivato **dopo** la prima misura del giorno 1. In `m5.md` si riportano tutti e due gli esiti: quello alla lettera (FAIL, c = 0,924, cioè −7,6%) e quello con la lettura chiarita. Il valore c = 0,92 è INFO.

## Conseguenze

*   Le soglie di `Thresholds.kt` non cambiano; cambia solo il testo del criterio di validazione.
*   La regola dell'app è un po' diversa: C_CAMBIATO confronta c con la **prima misura nella stessa modalità**, anche tra sessioni diverse. K4 guarda solo dentro la stessa sessione.
*   Un K4 PASS non dice che la TV mostri 203 nits giusti nel video di misura: dice che la catena telefono + TV è rimasta stabile durante la sessione.

## Alternative

*   **A. K4 alla lettera**, con FAIL a ogni misura: scartata dall'autore. Misurerebbe una scelta voluta del design (metadati diversi tra i due video), non un difetto.
