# ADR 0045 — Bianco di riferimento SDR in dubbio: tre catture, regole scritte prima

*   **Stato:** accettato (richiesta e regole dell'autore, 2026-12-23), prima di ogni cattura
*   **Data:** 2026-12-23
*   **Riguarda:** ADR 0029 (S4), ADR 0034 (sezione 2). I valori di riferimento **non cambiano** con questo ADR
*   **Fonte:** dichiarazione dell'autore; `docs/validation/m5b.md`, "Saturazione SDR"; `tools/v0/bianco_film.py`

> **ADR 0046 (2026-12-23):** le tre catture non si fanno. La calibrazione nuova parte da un Film rimisurato, quindi R0 V−11 B−13 non si usa più.

## Contesto

L'autore ha trovato il bilanciamento del bianco di **Film SDR** diverso da 0 e l'ha rimesso a 0 il 2026-12-22, mentre fotografava i menu: **dopo** le misure del 19. I valori di prima non li ricorda. Il guadagno di Gioco SDR (R0 V−11 B−13) è stato scelto il 2026-12-19 per copiare il bianco di Film SDR. Quella sera il bilanciamento di Film **non è stato annotato**: potrebbe quindi copiare una regolazione fatta a mano.

**Molto probabile che il 19 dicembre Film SDR avesse un bilanciamento diverso da 0; dichiarazione dell'autore, coerente con i RAW, valori non noti.** Non è una prova.

Riletto dai RAW, bianco (MISURATO):

| | R/G | B/G |
|---|---|---|
| Film SDR, 14 dicembre, 100% | 0,447 | 0,636 |
| Film SDR, 15 dicembre, 100% | 0,449 | 0,632 |
| Film SDR, 16 dicembre, 100% | 0,446 | 0,636 |
| Film SDR, 19 dicembre: video 12, 100% | 0,445 | 0,639 |
| Film SDR, 19 dicembre: `film-1` e `film-2`, 75% | 0,447 e 0,446 | 0,629 e 0,630 |
| Gioco SDR con guadagno 0, dal 15 al 19 dicembre, 100% (oltre 20 catture, impostazioni diverse) | 0,415–0,421 | 0,627–0,643 |
| Gioco SDR con guadagno 0, 19 dicembre: `bianco-1`, 75% | 0,416 | 0,643 |

*   Il bianco di Film era quasi lo stesso il 14, il 15, il 16 e il 19: se era regolato a mano, lo era già il 14.
*   **Indizio, non prova:** il bianco di Film **HDR**, con lo stesso Caldo2, ha R/G 0,425 e B/G 0,652 (ADR 0031): più vicino a Gioco con guadagno 0 che a Film SDR. La differenza era già segnata senza una causa.
*   **La causa resta NON VERIFICATA.** Non si sa quali fossero i valori, né da quando c'erano.

Il dubbio tocca anche gli altri confronti con Film SDR: la scelta di Colore 21 e la gamma di Film (2,41). Non tocca l'app né la prima release, che non usano Film come riferimento.

## Decisione

Tre catture di `0-saturazione-sdr.mp4`, la stessa sera, telefono fermo. Foto del menu prima di ognuna.

| | Cartella | Impostazioni |
|---|---|---|
| a | `gioco` | Gioco SDR, valori di riferimento (13 / 38 / Colore 21, ombre −1, BT.1886 0, R0 V−11 B−13) |
| b | `film` | Film SDR: Contrasto 43, Luminosità 20, Colore 25, ombre 0, BT.1886 0, guadagno **e offset 0** |
| c | `gioco-guadagno-0` | come a, ma guadagno 0/0/0 |

**Regole, scritte prima.** Si guarda il bianco al 75%, R/G e B/G.

1.  **Film è cambiato?** Si confronta b con `film-1` del 19 dicembre. Il telefono non è nello stesso punto: la differenza tra a e `gioco-21-l38` (stessa sera, stessi valori di a) si toglie, dividendo. Vale se Gioco con quei valori non è cambiato da allora.
2.  **Uguale entro l'1%** in R/G e in B/G: R0 V−11 B−13 resta.
3.  **Diverso:** il guadagno di Gioco va rifatto sul Film di oggi. Se c è già entro l'1% da b, in R/G e in B/G, si propone 0/0/0. Se no, serve un'altra serata.
4.  **Distanza dei colori da Film (E, ADR 0029):** ricalcolata per a e c contro b, accanto a quella di allora (0,0515). È INFO: Colore 21 non si cambia con queste tre catture.
5.  Se l'esito del punto 1 cambia senza la correzione della posizione, lo script lo scrive.
6.  Una cattura non buona (S1 o sincronia) si rifà. Senza tutte e tre non c'è nessun esito.

**Decide l'autore**, qualunque cosa esca. Fino ad allora, e per le altre prove sul QN90A, restano i valori di riferimento, così si confrontano con le catture vecchie. Dopo la cattura c si rimettono.

## Conseguenze

*   Le quattro catture con Colore 21, 20, 19 e 18 escono dalla scaletta. Per "Equilibrio del colore" restano i valori già misurati il 2026-12-19 e le catture della LG.
*   Se la proposta è 0/0/0 e l'autore l'accetta, la gamma di Gioco va ricontrollata: V−11 agisce sul verde, il canale con cui si misura.
*   "Uguale a Film" non vuol dire "colore giusto".
