# ADR 0010 — Calibrazione per sessione, senza riuso

*   **Stato:** accettato
*   **Data:** 2026-12-09
*   **Decisione dell'autore** (prodotto), dopo il giorno 1 della v0
*   **Fonte:** `docs/validation/v0.md` (giorno 1); `docs/brief.md`, decisioni 5 e 9; `docs/design.md`, G1, G3, CUJ 1, 2 e 5, sezioni 8 e 9, gruppo 2 (file 16)

## Contesto

Lo scopo dell'app non è una calibrazione assoluta da riusare. È usare Filmmaker come riferimento **della stessa sessione**: misurare i nits e, dopo la v1, confrontare e regolare le altre modalità della TV senza muovere il telefono tra una cattura e l'altra.

Il giorno 1 della v0 ha mostrato che il riferimento non regge un rimontaggio:
*   tra due calibrazioni a 5 minuti di distanza il telefono si è spostato di poco e S_203 è cambiato del 9%;
*   il segnale del giorno 1 era circa 2/3 di quello della prova del giorno prima (fattore 11,4–13,3 contro 8,10).

Il design prevedeva il contrario: la calibrazione si salvava con una chiave di validità (stati VALID, RECHECK, rifiutata), si esportava e importava in JSON, e dopo la prima volta bastava il video di misura.

## Decisione

1.  **La calibrazione vale solo per la sessione** in cui è fatta: dal video di calibrazione al video di misura, con il telefono mai spostato. Non si salva per essere riusata, né tra giorni diversi né dopo un rimontaggio.
2.  **Ogni sessione ha due passaggi:** `1-calibrazione.mp4` in Filmmaker, poi il video di misura (nella stessa modalità o in un'altra).
3.  **Escono dalla v1:** `calibrations.json` con la chiave di validità, gli stati VALID e RECHECK, l'export e l'import delle calibrazioni, il CUJ 5. Resta l'elenco delle TV, che serve alla ripetibilità (G4). I numeri della calibrazione (S_100, S_203, S_400, rapporti, R/G e B/G, k, controlli incrociati) vanno nell'intestazione dei CSV della sessione.
4.  **Domanda "stabilità" della v0** sostituita da due:
    *   **Ripetibilità nella sessione** (PASS/FAIL): 2 o 3 calibrazioni di fila senza toccare il telefono, dispersione di S_203 sotto il 3%. Il 3% è la soglia di prima, applicata a un caso più facile: lo scopo è dimostrare che dentro una sessione il riferimento regge.
    *   **Rimontaggio** (solo informativo, nessun PASS/FAIL): scarto di S_203 tra la sessione e una calibrazione dopo aver tolto e rimesso il telefono. Serve a mostrare perché la calibrazione non si riusa.
5.  **Giorni 2 e 3 della v0 facoltativi:** se le prove della sessione passano, la v0 si può chiudere.
6.  **G4 resta:** la dispersione dei rapporti della stessa finestra tra sessioni diverse ha senso, perché ogni sessione ha la sua calibrazione e i rapporti sono relativi a quella.

## Conseguenze

*   **Onestà dei numeri:** invariata. I rapporti restano MISURATI rispetto alla patch a 203 della stessa sessione; i nits restano STIMATI, con l'ipotesi che la TV mostri 203,7 nits in Filmmaker.
*   **Cosa non si può più dire:** che una calibrazione resta valida nel tempo. La v1 non lo afferma; il README lo spiegherà con il dato del rimontaggio.
*   **Soglie:** nessuna abbassata. `MIN_DAYS` dello script v0 diventa il numero minimo di calibrazioni nella sessione (2).
*   **Esperienza d'uso:** ogni sessione chiede circa 2 minuti in più per il video di calibrazione.
*   **Meno codice:** spariscono chiave di validità, RECHECK, export/import e il loro JSON (design, sezione 8; `Calibration.kt` più piccolo).

## Alternative

*   **Calibrazione salvata con chiave di validità (design di prima):** respinta. Il giorno 1 mostra che un rimontaggio sposta S_203 del 9%, più delle soglie; la chiave non vede la posizione del telefono.
*   **Calibrazione salvata solo come storico, senza riuso:** respinta dall'autore. Il CSV della sessione registra già la calibrazione usata.
