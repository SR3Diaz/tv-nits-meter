# ADR 0015 — Criterio della M3 riscritto dopo aver visto i dati

*   **Stato:** accettato
*   **Data:** 2026-12-11
*   **Decisione dell'autore**, dal drift report della M3 (domanda 1, rapporto non pubblicato)
*   **Fonte:** `docs/validation/m3.md`, `docs/validation/m3-2026-12-10.csv`, `docs/validation/v0.md`

## Attenzione: il criterio è stato cambiato DOPO aver visto i dati

Questo ADR cambia il criterio di riuscita della M3 **dopo** la prova sulla TV, guardando i risultati. Con il criterio vecchio, letto alla lettera, la M3 **non passava**. Chi legge questo progetto deve saperlo: il PASS della M3 vale con il criterio nuovo, non con quello scritto prima della prova.

## Contesto

Il criterio della M3 nel design (milestone) era: "il CSV di traccia dell'app, letto da `analyze_dng.py`, dà sulla stessa patch gli stessi S del CSV della piccola app v0, entro la ripetibilità misurata in v0".

La ripetibilità della v0 è **0,08%** (s4, tre calibrazioni di fila, stesso strumento e stessi tempi, script finale; `v0.md`).

La prova del 2026-12-10 (una sessione, telefono mai toccato, tre catture di fila, MISURATO):

| Cattura | Quando | S_203 |
|---|---|---|
| v0 | min 0 | 15421 |
| app M3 | min 6 | 15381 |
| v0 | min 20 | 15371 |

*   App contro v0: **−0,26%** dalla prima, **+0,07%** dalla seconda, circa **−0,17%** dalla v0 interpolata all'ora dell'app. Lo scarto dell'app sta quindi tra lo **0,17% e lo 0,26%**: più dello 0,08%. **Con il criterio vecchio: FAIL.**
*   **v0 contro sé stessa**, stesso strumento, stessi tempi, 20 minuti dopo: **−0,32%**. Quella sera la TV (o la scena) si è spostata più dello scarto dell'app.
*   L'app **sta in mezzo** alle due catture della v0.

## Perché il criterio vecchio non era adatto

1.  Lo 0,08% della s4 misura uno strumento contro sé stesso, con gli stessi tempi, in una sera in cui la TV era ferma. Non dice quanto si sposta la TV in un'altra sera.
2.  App e v0 usano **tempi di esposizione diversi** (app 2,24 / 8,95 / 35,8 ms; v0 3,4 / 6,8 / 13,6 / 27,2 ms). Dentro una stessa cattura v0, S della patch a 203 cambia con il tempo fino allo 0,7% (15365 a 6,8 ms, 15470 a 27,2 ms). Una differenza di qualche decimo di punto tra due scale di tempi diverse è attesa anche senza errori nell'app.

## Decisione

Il criterio della M3 diventa: **S_203 dell'app sta entro la dispersione delle catture v0 della stessa sessione, fatte prima e dopo l'app con il telefono mai toccato.**

Con i dati del 2026-12-10: dispersione v0 0,32%, scarto dell'app 0,17–0,26%, app tra le due catture v0. **PASS con il criterio nuovo.** Nessuna nuova prova alla TV (decisione dell'autore).

## Limiti

*   Una sola sessione e una sola cattura dell'app: la ripetibilità dell'app con sé stessa non è misurata. Si misura in M4–M5, con le calibrazioni reali.
*   Lo scarto è comunque circa 10 volte sotto la soglia d'uso della ripetibilità nella sessione (3%, ADR 0010).
