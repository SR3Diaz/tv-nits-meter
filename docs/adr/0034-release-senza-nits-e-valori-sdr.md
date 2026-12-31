# ADR 0034 — Prima release senza nits, valori SDR di riferimento, ordine nuovo

*   **Stato:** accettato (decisioni dell'autore, 2026-12-22)
*   **Data:** 2026-12-22
*   **Aggiorna:** ADR 0032 (sezione 1, punti 2 e 6; la sezione 2 non si usa nella prima release). **Supera:** ADR 0033
*   **Fonte:** le due revisioni del 2026-12-21 e 2026-12-22 (non pubblicate)

## 1. La prima release non mostra nits

La prima release è solo la gamma SDR, senza calibrazione. **L'app non mostra nessun numero in nits,** nemmeno "sperimentale": né nelle schermate, né nel testo copiato, né nel CSV che scrive. Il codice resta in `core` e nell'app, con i suoi test: si nasconde, non si toglie.

Perché: valgono per una TV, una modalità e un telefono, e lo sfarfallio a 120 Hz può falsarli senza avviso. Una frase accanto al numero non lo rende giusto.

Il resto dell'ADR 0032 vale ancora: gamma senza calibrazione, regolazione guidata e Curva PQ dopo la release, prova sulla LG con la regola di T4.

## 2. Valori SDR di riferimento del QN90A

> **Aggiornato dall'ADR 0046 (2026-12-23):** 13 / 38 non è più il riferimento da usare. I valori qui sotto restano quelli delle misure vecchie.

> **Nota del 2026-12-23: riferimento del bianco IN DUBBIO, causa NON VERIFICATA.** Molto probabile che il 19 dicembre Film SDR avesse un bilanciamento diverso da 0; dichiarazione dell'autore, coerente con i RAW, valori non noti. L'autore l'ha rimesso a 0 il 2026-12-22, dopo le misure. Il guadagno di Gioco R0 V−11 B−13 potrebbe copiare una regolazione fatta a mano. I valori qui sotto restano come sono stati misurati. Prova e regole: ADR 0045.

Tornano quelli del 2026-12-19, **da non cambiare**. L'ADR 0033 non ha mai avuto una cattura.

| | Gioco SDR | Film SDR |
|---|---|---|
| Contrasto | 13 | 43 |
| Luminosità | 38 | 20 |
| Colore | 21 | 25 |
| Dettaglio ombre | −1 | 0 |
| BT.1886 | 0 | 0 |
| Guadagno a 2 punti | R0 V−11 B−13 | 0/0/0, offset 0/0/0 (autore, 2026-12-22) |
| Local dimming | Basso | Basso |
| Tono colore | Caldo2 | Caldo2 |

Il ricontrollo dell'ADR 0033 non si fa. Script e passi restano nel repository.

## 3. Ordine

1.  Serata "letture migliori" sul QN90A (ADR 0035).
2.  LG, più avanti (ADR 0032, sezione 3).
3.  Gamma senza calibrazione in `core` e nell'app, e la release.
4.  Gioco HDR (ADR 0031), dopo la release.

## 4. Come si scrive la gamma della TV

La gamma di Gioco SDR è **circa 2,17 ± 0,04 (STIMATO)**: dentro la stessa zona di misura va da 2,14 a 2,21 (MISURATO, quattro quadranti). Il 2,173 resta nelle tabelle, dove serve a confrontare catture della stessa sera. Rispetto a uno strumento è NON VERIFICATA.
