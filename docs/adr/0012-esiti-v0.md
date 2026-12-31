# ADR 0012 — Esiti della v0: banding mostrato, mira, regole di calcolo

*   **Stato:** accettato
*   **Data:** 2026-12-09
*   **Decisioni dell'autore** (D2, D3: cambiano cosa fa l'app) e **tecniche** (S1–S4, D1, A1), dopo il drift report di M1
*   **Fonte:** `docs/validation/v0.md` (scostamenti S1–S4, voci D1–D3, "Risultati"); `docs/design.md`, sezioni 2, 4, 5 e 7

## Contesto

La v0 (Find X9, QN90A in Filmmaker, 10 catture del 2026-12-09) ha risposto alle domande di G1. Lo script si è discostato dal design in quattro regole (S1–S4) e ha sollevato tre domande (D1–D3). Il drift report del 2026-12-09 le ha raccolte con una proposta ciascuna.

## Decisioni

1.  **D3 — il banding per righe si mostra e non scarta.** Il banding (max − min del profilo per righe) resta un dato MISURATO della finestra, mostrato accanto al numero. Il numero si scarta (`BANDING`) solo se il CV tra frame supera il 3%. *Dato:* finestre all'1% e al 2% con banding 25–29% a 1,25 ms (PWM, periodo 219 righe) e CV sotto lo 0,1%: la zona alta 1536 righe copre circa 7 periodi e la media non ne risente. Con la soglia del 10% quelle finestre non avrebbero avuto un numero. *Decisione dell'autore.*
2.  **D2 — mira.** Prima della misura l'app mostra l'inquadratura con la zona di misura (M3). La soglia dei quadranti per le finestre piccole diventa più stretta del 5%; il valore si tara in M2 sulle catture già fatte. *Dato:* nella s4 la finestra al 2% fuori centro è risultata il 10% più bassa con uno scarto dei quadranti del 4,3%, sotto il 5%. *Decisione dell'autore.*
3.  **S1 — gradini pieni.** S usa solo i gradini con almeno il 90% di frame validi.
4.  **S2 — primo secondo.** S, gradini, CV e sfarfallio agganciato partono 1 s dopo l'inizio della patch. Il picco e il conto dei frame nei primi 3 s partono dall'inizio.
5.  **S3 — solo frame delle patch.** Larghezza della zona valida e DNG del banding solo dai frame delle patch abbinate (con un numero, per il banding).
6.  **S4 — ultimo frame.** L'ultimo frame di ogni patch non conta.
7.  **D1 — ancora a 203.** S_203 è la media dal secondo 1, non il picco. Il picco di una patch di calibrazione non si usa. *Dato:* le patch di calibrazione hanno un lampo all'accensione fino al +46% nel primo secondo; le finestre del video di misura hanno il picco entro lo 0,8% da S, quindi il confronto picco/media non sposta i loro rapporti.
8.  **A1 confermata al 2%.** La mediana dei rapporti tra frame consecutivi di gradini vicini sta tra −0,15% e +1,20% su 39 patch (MISURATO). La soglia provvisoria del 2% diventa definitiva per il Find X9.
9.  **Ombreggiatura nel profilo per righe:** polinomio di grado 4 su righe mediate a gruppi di 8, al posto della retta. *Dato:* con la retta l'ombreggiatura dava un banding finto del 28% (Checkpoint A).

## Conseguenze

*   Design: sezioni 2 (S1, S4, D1), 4 (S3, banding, ombreggiatura), 5 (D2), 7 (S2, picco), Gruppo 2 e file 18 aggiornati.
*   `tools/v0/analyze_dng.py`: controllo A1 per patch (`NON_LINEARE`), A1 nella domanda Linearità; la domanda Banding decide sul CV e mostra il banding per righe.
*   Le soglie (90%, 1 s, 2%, 3%, grado 4, 8 righe) entrano in `Thresholds.kt` in M2.
*   Una TV con più sfarfallio tra frame, o un telefono con una zona di misura più bassa, può ancora dare `BANDING` sul CV: la regola non nasconde lo sfarfallio che sposta il numero.
