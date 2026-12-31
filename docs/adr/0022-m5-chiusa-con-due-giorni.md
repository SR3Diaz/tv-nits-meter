# ADR 0022 — M5 chiusa con due giorni: K3 non giudicato, modalità supportata Film

*   **Stato:** accettato
*   **Data:** 2026-12-16
*   **Decisione dell'autore**, dopo il giorno 2 della M5
*   **Fonte:** `docs/validation/m5.md` (giorni 1 e 2, confronto tra sessioni); ADR 0020 e 0021

## Contesto

Il piano della M5 (ADR 0020) prevedeva tre giorni alla TV. K3 (ripetibilità tra giorni) chiede almeno tre sessioni e il rapporto di picco della prima misura di ogni sessione a TV fredda. Dopo due giorni:

*   **Una sola sessione con la misura a TV fredda.** Il giorno 1 la misura HDR10 arriva circa 9 minuti dopo l'accensione. Il giorno 2 la prima misura con numeri arriva dopo circa 25 minuti, perché prima c'erano la prova Film contro Filmmaker e una misura rifiutata NON_RIEMPITA.
*   **Confronto tra le sessioni dell'app** in Film (M4, giorno 1, giorno 2; INFO, in `m5.md`): dal 5% al 100% tutte le finestre sono entro il 3%, sia in HDR10 sia in SDR. In HDR10 l'1% e il 2% sono oltre il 3% (4,4% e 3,2%), e li alza solo il giorno 1.
*   **In Filmmaker** la calibrazione esce SATURO: la patch a 203 sfarfalla da un frame all'altro (CV 35% contro 2% a 2,2 ms).

## Decisione

1.  **Niente altre sessioni alla TV per la M5.** La M5 si chiude con i giorni 1 e 2.
2.  **K3 non è giudicato,** né PASS né FAIL: c'è una sola sessione con la misura entro 10 minuti dall'accensione. La ripetibilità tra giorni secondo K3 resta **NON VERIFICATA**. Né l'app, né il README, né questo progetto possono dichiararla.
3.  **Dichiarazione dell'autore,** non una misura: per esperienza sua e di altri utenti, in Film le misure restano stabili tra un giorno e l'altro. È scritta come dichiarazione in `m5.md` e non sostituisce K3.
4.  **La prova del telefono spostato apposta** (giorno 3, INFO) non è stata fatta.
5.  **Modalità supportata: Film (Movie).** Filmmaker per ora non è supportata, perché la calibrazione esce SATURO per lo sfarfallio.

## Conseguenze

*   **Esiti della M5:** K1 PASS, K2 PASS, K3 non giudicato, K4 PASS con la lettura dell'ADR 0021 (FAIL alla lettera).
*   **Il riscaldamento della TV come causa** della differenza sull'1% e sul 2% è un'ipotesi NON VERIFICATA. Va in "Per dopo la M5" il consiglio, nel README, di scaldare la TV prima di misurare. La durata è da decidere.
*   **I testi che dicono "Filmmaker"** sono lista di controllo dell'app, ipotesi dei nits in README, design, CONSTRAINTS e `Reading.kt`. Questo ADR non li cambia: il cambio è in "Per dopo la M5", insieme a Filmmaker (esposizioni multiple di 8,33 ms, con un altro ADR).
*   **Il criterio "Fatto quando" del todo della M5** chiedeva un esito per K1–K4 e lo screenshot della dispersione dopo 3 sessioni. Per K3 e per lo screenshot vale questo ADR.

## Alternative

*   **Giorno 3 a TV fredda, come da piano:** scartata dall'autore.
*   **Giudicare K3 su due sessioni**, togliendo il giorno 1 o abbassando il numero di sessioni: scartata, perché vorrebbe dire cambiare il criterio dopo aver visto i dati (ADR 0015).
