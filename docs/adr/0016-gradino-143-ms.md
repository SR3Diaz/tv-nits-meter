# ADR 0016 — Il gradino da 143 ms della calibrazione resta

*   **Stato:** accettato
*   **Data:** 2026-12-11
*   **Decisione dell'autore**, dal drift report della M3 (domanda 2, rapporto non pubblicato)
*   **Fonte:** `docs/validation/m3.md`, `docs/validation/m3-2026-12-10.csv`, `docs/validation/m3-2026-12-10-ritmo-scrivania.csv`; design, sezione 4

## Contesto

La sezione 4 del design diceva: "il gradino più lungo è circa 143 ms, più del frame di 66,7 ms. Si misura per primo in M3; se il ritmo dei frame cala, un ADR limita il gradino più lungo".

Misure della M3 (MISURATO, Find X9, camera 2):
*   **Scrivania (2026-12-10):** scala di calibrazione 2,24 / 8,95 / 35,8 / 143,3 ms. Durata del frame riportata 66,7 ms per i primi tre gradini e 143,3 ms per l'ultimo: un giro di 4 frame dura 343,5 ms, cioè **11,6 frame al secondo invece di 15**. 931 frame in 83 s, nessuno perso.
*   **TV (2026-12-10, una sessione):** 930 frame in 83 s (11,2 al secondo, compreso l'avvio della raffica).
    *   Il gradino da 143 ms è **sempre saturo**: non è mai un gradino pieno su nessuna delle tre patch. S viene da 8,95 e 35,8 ms (patch a 100), 2,24, 8,95 e 35,8 ms (203), 2,24 e 8,95 ms (400).
    *   Frame validi nei primi 3 s: **minimo 16** (16 / 26 / 17 per 100 / 203 / 400), contro 35 della v0. La soglia è 10.
    *   CV della patch a 203: 0,37% (v0 0,23%; soglia 3%).

Il ritmo è calato, quindi la regola del design chiede un ADR.

## A cosa serve il gradino

Le patch del video di calibrazione hanno nits fissi (100, 203,7, 400) su ogni TV che segue la curva PQ. La scala si centra con la stima nominale (sezione 4), che sbaglia di mezzo EV da un montaggio all'altro: quella sera il fattore tra tempo vero e stima era 7,9 contro 11,4 in `Thresholds.kt` (STIMATO). Il gradino da 143 ms è il **margine** nel caso la stima sbagli per difetto, su questo o su un altro telefono. Sul Find X9 di quella sera non è servito.

## Decisione

**Il gradino resta.** La scala di calibrazione resta di 4 gradini ×4. Il calo del ritmo è accettato in calibrazione, perché:
*   S della calibrazione è la media dal secondo 1 su 8–14 s di patch: con meno frame sale solo il CV, che resta lontano dal 3%;
*   la regola dei 10 frame validi nei primi 3 s passa comunque (minimo 16);
*   nella misura (M4) il gradino più lungo porta 150 nits al 50% del fondo scala: sul Find X9 circa 40–60 ms (STIMATO), sotto il frame da 66,7 ms. Il calo riguarda solo la calibrazione.

## Alternative

*   **Limitare il gradino più lungo alla durata minima del frame** (66,7 ms sul Find X9): si torna a 15 frame al secondo, ma la scala non è più ×4 pura e il margine verso il basso scende di circa 1 EV (STIMATO). Scartata: toglie proprio il margine per cui il gradino esiste.

## Limiti e quando rivedere

*   Una sola sessione su un solo telefono.
*   Se un telefono scende sotto 10 frame validi nei primi 3 s di una patch di calibrazione, la scala si rivede con un nuovo ADR.
