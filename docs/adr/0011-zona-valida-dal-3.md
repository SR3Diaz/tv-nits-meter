# ADR 0011 — Limite basso della zona valida al 3%

*   **Stato:** accettato
*   **Data:** 2026-12-09
*   **Decisione tecnica** di Claude, presa con i dati della v0 (regola dell'autore: le questioni tecniche interne si decidono e si scrivono nel report)
*   **Fonte:** `docs/validation/v0.md` (sezione "Zona valida"); `docs/design.md`, sezione 4, "Condizioni dalla v0"

## Contesto

La sezione 4 del design chiede una zona valida larga davvero almeno 16×: un frame è valido tra il 5% e l'80% del fondo scala. Se la v0 la misura più stretta, si sceglie con un ADR tra **abbassare il 5%** e **passare a gradini ×3**.

La v0 (Find X9, 10 catture contate del 2026-12-09) la misura più stretta (MISURATO):
*   col pixel più luminoso all'80% (la definizione del design): **12,8–13,0×**;
*   con la regola dello 0,1% di pixel saturi (quella che decide se il frame è valido): 13,7–16,3×, nelle catture dove il dato c'è.

L'ombreggiatura dell'obiettivo dentro la zona di misura porta il pixel più luminoso all'80% quando la media è ancora intorno al 64%.

## Decisione

Il limite basso della zona valida passa **dal 5% al 3%** del fondo scala. Il limite alto resta all'80%, pixel per pixel. I gradini restano ×4.

## Motivi

*   **Il segnale tra il 3% e il 5% è lineare** (MISURATO). Nelle due catture di linearità, i gradini della patch a 100 che entrano col nuovo limite (6,2 e 8,4 ms) stanno entro lo 0,06% dalla mediana dei gradini della stessa patch. Su tutte le patch contate, S cambia al massimo dello 0,32% tra limite al 5% e al 3%.
*   **Larghezza misurata col 3%:** 21,3–21,5× col pixel più luminoso, 22,9–27,2× con la regola dello 0,1%, sopra i 16× in tutte le catture.
*   **Il 4% non basta:** darebbe 16,0–16,3× col pixel più luminoso, senza margine.
*   **Gradini ×3 scartati:** con 4 tempi l'escursione scende da 64× a 27×, e la copertura dichiarata (60–3840 nits) si restringe di circa 2,4 volte. Abbassare il limite non toglie copertura in alto e ne aggiunge in basso.

## Conseguenze

*   Design, sezioni 4 e 5: zona valida 3%–80%; i limiti bassi della copertura scendono di 5/3 (STIMATO): calibrazione da circa 15 nits, misura da circa 36 nits. Il limite alto non cambia.
*   `tools/v0/analyze_dng.py`: `VALID_LOW = 0.03`. Da M2 il valore sta in `Thresholds.kt`.
*   **Effetto sul banding** (MISURATO, da decidere al drift report, voce D3 di `docs/validation/v0.md`): col nuovo limite entrano i frame a 1,25 ms delle finestre all'1% e al 2%, che prima stavano appena sotto il 5%. Hanno un banding del 25–29% con periodo di 219 righe, mentre il CV delle stesse finestre resta sotto lo 0,1%. La domanda Banding di G1 passa da PASS a FAIL. La soglia del banding (10%, provvisoria nel design) non cambia con questo ADR.
*   Se un altro telefono ha più rumore nel nero, il 3% va ricontrollato con la sua v0 (CUJ 3 e sezione 10).
