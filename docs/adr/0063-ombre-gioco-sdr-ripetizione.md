# ADR 0063 — Gioco SDR: Dettaglio ombre 0 contro −1, due volte ciascuno

*   **Stato:** **annullato dall'autore prima delle catture, 2026-12-31.** Nessuna cattura fatta. Regole scritte lo stesso giorno
*   **Motivo (autore):** in Gioco SDR l'obiettivo resta 2,2 e il valore attuale, ombre 0 con BT.1886 −1, ci arriva già entro l'errore del telefono. L'esito non cambierebbe le sue impostazioni
*   **Regole e previsioni restano scritte com'erano:** nessun dato le ha confermate o smentite
*   **Data:** 2026-12-31
*   **Doveva riaprire, solo per ricerca:** ADR 0054, che resta "nessun verdetto" perché il ritorno non tornava
*   **Fonte:** ADR 0046 (BT.1886 −1), ADR 0049 (Luminosità 30), ADR 0060 (Colore 22), ADR 0043 (grigi scuri)

**Domanda:** con BT.1886 −1, a Contrasto 40 e Luminosità 30, ombre −1 rende la gamma più piatta di ombre 0? E la porta più vicina a 2,2?

## 1. Impostazioni e catture

**Fisse:** Gioco SDR, Contrasto 40, Luminosità 30, Colore 22, Tinta 0, BT.1886 −1, guadagno R−1 V−1 B0, offset 0, local dimming Basso, Caldo2, Spazio colore Auto. Xbox con VLC, `12-gamma-sdr-apl.mp4`. TV accesa da almeno 30 minuti, stanza buia. **Cambia solo Dettaglio ombre.** Se nel menu c'è un valore diverso ci si ferma e si chiede all'autore.

Telefono mai toccato, una dopo l'altra, in `out/ombre-ripetizione`: `ombre0-a`, `ombre-1-a`, `ombre0-b`, `ombre-1-b`. Prima di ognuna l'autore rilegge il menu e scrive "via".

## 2. Regole (autore), scritte prima e da non cambiare dopo

1.  **Validità:** `ombre0-a` contro `ombre0-b`, e `ombre-1-a` contro `ombre-1-b`, entro **0,02** di gamma su ogni grigio dal 20 all'80%; bianco entro l'**1%** tra tutte e quattro. Se no, nessun verdetto.
2.  **Piattezza** = gamma massima meno minima, dal 20 all'80%. Due coppie: a contro a, b contro b. Vince −1 se in tutte e due è più piatta di almeno **0,015**. Vince 0 se in tutte e due lo è 0 di almeno 0,015. Se no PARI.
3.  **Vicinanza a 2,2** = media quadratica, sugli otto grigi, dell'errore percentuale di luce rispetto a V^2,2. Uno dei due vince se in tutte e due le coppie è migliore di almeno **1,0 punti**. Se no PARI. Vale per quella sera e quel telefono, non dice "gamma giusta": l'errore del telefono sulla gamma è circa ±0,03–0,04 (STIMATO).
4.  Il 90% e nero / bianco si riportano solo come INFO.
5.  Una cattura rovinata si rifà una volta. Un risultato che non piace non si rifà. I numeri che decidono si leggono dopo la quarta.
6.  Qualunque sia l'esito i valori dell'autore non cambiano da soli: resta ombre 0 finché non scrive altro.

Precisazioni di Claude, scritte prima delle catture:

*   **Il 90%:** la regola 3 dice "otto grigi", quindi lì il 90% conta; la regola 4 si applica a validità e piattezza. Lo script scrive accanto anche la vicinanza senza il 90%, solo INFO.
*   "Entro" e "almeno" comprendono il limite esatto. Il bianco si giudica tra il più alto e il più basso dei quattro.
*   "Rovinata" = lo script non la legge, o a un grigio o al bianco manca il numero, oppure c'è stato un gesto o un'impostazione sbagliata. La vecchia si sposta in `out/ombre-ripetizione-scartate`, non si cancella.
*   Fino alla quarta lo script scrive solo "buona" o "da rifare", senza numeri.

## 3. Facoltative, solo INFO, solo con "via scuri" dopo la quarta

`0-grigi-scuri-sdr.mp4` (ADR 0043), telefono fermo, prima ombre 0 (`out/grigi-scuri/ombre0`) e poi −1 (`out/grigi-scuri/ombre-1`). Il 5% resta sotto la zona valida: solo il rapporto, senza gamma. **Nessuna vittoria da queste catture.**

La copia sul PC è integra (sha256 controllato il 2026-12-31). Che sia anche sul disco da cui legge l'Xbox **non risulta dagli appunti**: si chiede all'autore.

## 4. Previsioni, STIMATE, scritte prima

*   **Consigliere:** −1 più piatta di circa 0,02–0,03; vicinanza a 2,2 PARI.
*   **Claude:** −1 più piatta di circa **0,02** in tutte e due le coppie: vince −1. Vicinanza: −1 migliore di circa **1,4 punti**, quindi **vince −1**, ma con fiducia bassa. Vengono dalle due catture vicine del 28 dicembre rilette con questo script: 0,083 contro 0,063 di piattezza, 3,29% contro 1,88% di errore. Dipende da quanto è alta la gamma quella sera: con tutta la curva più alta di qualche centesimo il vantaggio sparisce.

## 5. Limiti

*   Un telefono, una sera, un montaggio. Sotto il 20% non decide niente.
*   **L'ordine è sempre 0 e poi −1:** se la TV si sposta piano in una direzione, lo spostamento si somma allo stesso modo nelle due coppie. La validità lo limita (0,02 tra a e b) ma non lo toglie.
*   Colore 22 invece di 21 come il 28 dicembre: che la gamma sia la stessa è NON VERIFICATO. Tra ombre 0 e −1 il Colore non cambia, quindi il confronto non ne risente.

Script: `tools/v0/ombre_ripetizione.py`, con `prove_finali.py` e `gamma_info.py` non modificati. Passi: `tools/v0/README.md`, sezione 24.

## 6. Se si riapre (autore, 2026-12-31)

*   **Il 90% conta** nella vicinanza a 2,2, come nello script.
*   **L'ordine diventa 0, −1, −1, 0,** che compensa una deriva lenta e regolare. Le coppie della regola 2 vanno riscritte prima delle catture, e con loro le cartelle e lo script.
*   Il video dei grigi scuri non serve più.
