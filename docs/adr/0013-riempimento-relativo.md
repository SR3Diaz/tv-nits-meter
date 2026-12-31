# ADR 0013 — Riempimento: scarto dei quadranti rispetto alla patch a 203 della sessione

*   **Stato:** accettato (soglia provvisoria)
*   **Data:** 2026-12-09
*   **Decisione tecnica** di Claude, presa con i dati della v0, come previsto dall'ADR 0012 (D2: "soglia più stretta per le finestre piccole, valore da tarare in M2")
*   **Fonte:** catture v0 in `out/v0/` (sessioni s4 e s5), stessa procedura di `tools/v0/analyze_dng.py` (quadranti dal secondo 1, frame validi, mediana sui frame); `docs/design.md`, sezione 5

## Contesto

La sezione 5 del design scarta una finestra (`NON_RIEMPITA`) se un quadrante della zona di misura differisce dalla media dei quattro più del 5%. Nella s4 la finestra al 2%, col telefono un po' a sinistra, è risultata il 10% più bassa con uno scarto del 4,3%, quindi senza avviso. L'ADR 0012 chiede una soglia più stretta.

I dati della v0 mostrano che una soglia assoluta più stretta non funziona (MISURATO, scarto assoluto):
*   finestre grandi e ben riempite: 2,0–2,3% (s5), 2,9–3,5% (s4), 4,3–5,4% (giorno 1);
*   patch di calibrazione: fino al 9,6% (s3, supporto che si muoveva).

È l'ombreggiatura dell'obiettivo dentro la zona, più la posizione del telefono, non la mira sulla finestra. La finestra fuori centro (4,3%) cade in mezzo ai valori delle finestre buone.

## Decisione

1.  **Lo scarto si misura rispetto alla forma dei quadranti della patch a 203 della calibrazione della stessa sessione.** Per ogni patch si prende la mediana sui frame dei quattro quadranti divisi per la loro media; lo scarto è il massimo di |quadrante / quadrante della patch a 203 − 1|. L'ombreggiatura è la stessa nelle due patch, col telefono mai spostato (ADR 0010), quindi si toglie.
2.  **Soglia: 3%** (`Thresholds.FILL_MAX`, da 0,05 a 0,03), uguale per tutte le patch del video di misura, finestre e patch di controllo. Provvisoria.
3.  Le patch del video di calibrazione non hanno questo controllo: sono il riferimento.

## Dati (MISURATO, scarto relativo)

| Sessione | Finestre ben riempite | Finestra fuori centro |
|---|---|---|
| s4 (riferimento: calibrazione 3, stessa sessione) | 0,07–0,5% (controllo a 203, 5–100%) | 2%: **4,3%** (−10% sul numero); 1%: 114% (già `SATURO` e `NON_RIEMPITA`) |
| s5 (centrata) | 5–100%: 0,06–0,23%; 2%: 1,4%; 1%: 2,2% | — |

Il 3% sta tra il 2,2% della finestra all'1% centrata e il 4,3% di quella al 2% fuori centro.

## Conseguenze

*   **Margine stretto e pochi dati:** un solo caso fuori centro e una sola sessione centrata. La soglia resta provvisoria e si ricontrolla con le misure di M5. Una finestra fuori centro con uno scarto sotto il 3% può ancora dare un numero più basso; l'inquadratura con la zona di misura prima della misura (M3, ADR 0012) resta la prima difesa.
*   **La finestra all'1% centrata ha già il 2,2%:** se in M5 le finestre piccole centrate superano il 3%, la regola va rivista (per esempio con una soglia per dimensione di finestra).
*   `Measurement.kt` riceve la forma dei quadranti della patch a 203 dalla calibrazione della sessione.
*   Il design, sezione 5, va aggiornato al prossimo drift report: lo scarto è relativo alla patch a 203, non alla media dei quattro quadranti.

## Alternative

*   **Soglia assoluta più bassa (per esempio 4%):** scarta le finestre buone del giorno 1 (4,3–5,4%) e non vede comunque il 4,3% della s4 con margine.
*   **Soglia per dimensione di finestra sullo scarto assoluto:** stesso problema, l'ombreggiatura non dipende dalla finestra.
*   **Riferimento alla finestra al 100% dello stesso video:** arriva alla fine del video, quindi lo scarto non si potrebbe mostrare durante la cattura; la patch a 203 c'è già prima.
