# ADR 0060 — Gioco SDR a Contrasto 40 e Luminosità 30: Colore 21, 22 o 23?

*   **Stato:** accettato (regole dell'autore, 2026-12-30), **prima di ogni cattura. Esito (2026-12-30): PARI tra 21 e 22,** 23 peggiore. **Scelta dell'autore (2026-12-31): 22**
*   **Data:** 2026-12-30
*   **Riapre,** solo per questa domanda: ADR 0046 (il Colore resta 21, deciso lo stesso giorno). Fino all'esito resta **21**
*   **Fonte:** ADR 0029 (video e lettura dei colori), ADR 0049 (Luminosità 30), ADR 0056 (Film a 40 / 30), `ricontrollo22.py` del consigliere (non pubblicato: le stesse formule sono in `tools/v0/colore_gioco.py`)

**Domanda:** a Contrasto 40 e Luminosità 30, quale Colore di Gioco SDR è più vicino a Film: 21, 22 o 23?

## Condizioni e catture

QN90A accesa da almeno 30 minuti, stanza buia, Xbox con VLC, `0-saturazione-sdr.mp4`. App di cattura della v0, 185 secondi, tempi 8,33 / 33,3 / 133 ms. Telefono a 2 cm, **mai toccato tra le catture**. L'autore rilegge il menu prima di ogni cattura.

| # | Modalità | Colore | Cartella |
|---|---|---|---|
| 1 | Film SDR, 40 / 30 | 25 | `out/colore-40-30/film-1` |
| 2 | Gioco SDR | 21 | `out/colore-40-30/gioco-21` |
| 3 | Gioco SDR | 22 | `out/colore-40-30/gioco-22` |
| 4 | Gioco SDR | 23 | `out/colore-40-30/gioco-23` |
| 5 | Gioco SDR, ritorno | 21 | `out/colore-40-30-ritorno/gioco-21` |

*   **Gioco, fisso:** Contrasto 40, Luminosità 30, ombre 0, BT.1886 −1, guadagno R−1 V−1 B0, offset 0, Tinta 0, local dimming Basso, Caldo2, Spazio colore Auto.
*   **Film, come nell'ADR 0056:** Contrasto 40, Luminosità 30, Colore 25, ombre 0, BT.1886 0, guadagno e offset 0, Caldo2, local dimming Basso.

## Regole (autore)

1.  **Validità:** tra le due catture a 21, E entro **0,010** e bianco R/G e B/G entro l'**1%**. Se no **nessun verdetto**.
2.  **Numero che decide:** la media dei quattro dE2000 "tutti" (i dodici colori) di `ricontrollo22.py`. Cambiano solo le cartelle e la gamma di Film, **2,36**. Il 21 vale come media delle sue due catture.
3.  **Margine:** il più grande tra **0,06** e la differenza tra le due catture a 21.
4.  **Un valore vince solo se è migliore di ognuno degli altri due di più del margine.** Se no l'esito è **PARI** tra quelli entro il margine dal migliore: sceglie l'autore a occhio e **la domanda non si riapre**.
5.  **Solo INFO:** E da Film, somma R+G+B / bianco, dE2000 e saturazione separati per colori medi (50%) e pieni (100%).
6.  Una cattura rovinata da un gesto si rifà **una volta**. Un risultato che non piace non si rifà. **Le regole non cambiano dopo aver visto i dati.**
7.  **La LG ha la precedenza.** Se i colori non sono finiti entro **un'ora dal "via colori"**, o se una cattura è da rifare due volte, ci si ferma, si scrive "nessun verdetto" e si passa alla LG. Nessun esito dei colori blocca la LG.
8.  Alla fine l'autore rimette Colore **21**, salvo sua scelta diversa.

## Cambio del video (autore, 2026-12-30, scritto prima di ogni cattura dei colori)

**Si comincia con l'H.264,** `0-saturazione-sdr-h264.mp4` (ID 0 versione 8), al posto di `0-saturazione-sdr.mp4`. Motivo dell'autore: l'Xbox esce a 8 bit (dichiarato da lui). **Se è FAIL si passa all'HEVC, se è PASS si resta con l'H.264.** Tutte e cinque le catture con lo stesso video, nelle cartelle della tabella.

Che cosa vuol dire, scritto da Claude prima dei dati:

*   **FAIL dell'H.264,** solo per un motivo tecnico: VLC non lo apre o lo mostra male; `film-1`, senza gesti sbagliati, non si legge o perde un colore; oppure la prova non è valida (regola 1).
*   **PASS:** le cinque catture si leggono e la prova è valida. Vale l'esito che esce, **anche PARI: non è un FAIL** e non si rifà con l'HEVC per averne un altro.
*   **Se è FAIL,** si rifà **tutta** la serie con `0-saturazione-sdr.mp4`, in `out/colore-40-30-hevc` e `out/colore-40-30-hevc-ritorno`. I due video non si mescolano mai. L'esito dell'H.264 resta scritto.
*   **L'ora massima dal primo "via colori" vale per tutto.** Se il FAIL arriva alla quinta cattura, il tempo per l'HEVC quasi certamente non c'è: nessun verdetto e si passa alla LG.
*   **Limiti in più:** la gamma di Film 2,36 è misurata con l'HEVC e non si cambia. Il ricontrollo del 21 a Luminosità 30 (ADR 0049) è con l'HEVC: con queste catture non si confronta. Lo script usa i codici veri dell'H.264.

## Mira, 2026-12-30

Video 12 in pausa sul bianco, in Film (`out/colore-mira/1`, fuori dalla prova). Il bianco riempie tutta l'inquadratura. Scarto dalla forma buona 0,014 (limite 0,01 di `mira.py`, solo un aiuto, ricavato in Gioco). Non raddrizzato: qui conta che il telefono resti fermo.

## Precisazioni di Claude, scritte prima delle catture

*   **I "quattro" numeri** sono le righe "tutti" dello script: due modi di passare dai dati del telefono ai colori, ognuno contro Film e contro la teoria (BT.709, gamma 2,2).
*   **Script:** `tools/v0/colore_gioco.py`, con le stesse formule. Sulle catture del 19 e del 23 dicembre ridà tutti i numeri pubblicati dal consigliere, 96 su 96. La formula dE2000 sta entro 0,00012 da quella di `colour-science`.
*   **Servono tutti e dodici i colori.** Se in una cattura lo script ne scarta uno, quella cattura è da rifare, una volta. In sette catture vecchie controllate non è mai successo.
*   **"Da rifare due volte":** la cattura rifatta è di nuovo da rifare. Non si lancia una cattura che finirebbe dopo l'ora.
*   I numeri si confrontano senza arrotondarli. Durante la serata si guarda solo se ogni cattura è buona: i numeri che decidono si leggono dopo la quinta, così non influenzano niente.

## Previsioni, STIMATE

*   **Consigliere:** 21 e 22 pari, 23 un po' peggio.
*   **Claude:** lo stesso, cioè **PARI tra 21 e 22**. Con le catture vecchie il numero era 1,456 e 1,439 (23 dicembre, a 40 / 25) e 2,321, 2,327 e 2,480 per 21, 22 e 23 (19 dicembre, altri valori).

## Limiti

*   Una cattura per valore, a parte il 21. Nessun colorimetro: i colori sono ricostruiti dal telefono, quindi dE2000 è STIMATO.
*   Vale "vicino al Film di questa TV", non "colore giusto". Due dei quattro numeri guardano la teoria e non Film.

## Esito (2026-12-30)

**PARI tra 21 e 22.** Il 23 è peggiore, oltre il margine. La prova è valida e l'H.264 è PASS: l'HEVC non serve. Cinque catture su cinque buone alla prima, nessun colore scartato. Il menu lo ha riletto l'autore prima di ogni cattura.

**Validità:** tra le due catture a 21, E **0,0010** (max 0,010); bianco R/G **−0,20%**, B/G **+0,10%** (max 1%).

| dE2000, STIMATO | 21 | 21, ritorno | **21, media** | **22** | **23** |
|---|---|---|---|---|---|
| **Numero che decide, dodici colori** | 1,563 | 1,580 | **1,571** | **1,572** | **1,705** |
| Colori medi (50%), INFO | 1,649 | 1,661 | 1,655 | 1,554 | 1,564 |
| Colori pieni (100%), INFO | 1,476 | 1,499 | 1,488 | 1,590 | 1,847 |

**Margine:** 0,060 (le due catture a 21 differiscono di 0,017). Tra 21 e 22 c'è 0,001; il 23 è a 0,133 dal migliore.

I quattro numeri "tutti", INFO:

| | 21 | 21, ritorno | 22 | 23 |
|---|---|---|---|---|
| Primari, contro Film | 1,15 | 1,17 | 1,16 | 1,26 |
| Minimi quadrati, contro Film | 1,08 | 1,09 | 1,05 | 1,17 |
| Primari, contro la teoria | 2,44 | 2,47 | 2,52 | 2,73 |
| Minimi quadrati, contro la teoria | 1,58 | 1,59 | 1,56 | 1,65 |

Altri numeri, INFO, MISURATI (la saturazione è STIMATA):

| | Film 25 | 21 | 21, ritorno | 22 | 23 |
|---|---|---|---|---|---|
| E da Film | — | 0,0259 | 0,0260 | 0,0276 | 0,0402 |
| Somma R / G / B sul bianco | 0,991 / 0,987 / 1,086 | 1,023 / 1,012 / 1,080 | 1,024 / 1,013 / 1,081 | 1,051 / 1,024 / 1,114 | 1,088 / 1,052 / 1,151 |
| Saturazione da Film, colori medi | — | −7,3% | −7,3% | −5,9% | −4,3% |
| Saturazione da Film, colori pieni | — | −2,7% / −2,6% | −2,8% / −2,6% | −2,1% / −1,9% | −1,3% / −1,1% |
| Bianco da Film, R/G e B/G | — | −0,39%, −0,09% | −0,58%, +0,01% | −0,49%, −0,05% | −0,55%, 0,00% |
| Luce del bianco al 75%, da Film | — | +8,4% | +8,5% | +8,5% | +8,5% |

Dove ci sono due valori sono i due modi di passare ai colori (primari / minimi quadrati).

*   **Le previsioni erano giuste,** quella del consigliere e quella di Claude: 21 e 22 pari, 23 un po' peggio.
*   **Perché sono pari:** il 22 è migliore nei colori medi, il 21 in quelli pieni. Come il 23 dicembre.
*   **Annotato:** in Film i quattro bianchi variano tra loro dello 0,71%, in Gioco al massimo dello 0,19%. Nessuna regola lo guarda; ogni colore è diviso per i bianchi vicini.
*   **Dati:** `out/colore-40-30`, `out/colore-40-30-ritorno`, mira in `out/colore-mira`. Solo sul PC, fuori da git. Conti: `tools/v0/colore_gioco.py`.
*   **La domanda non si riapre.** Sceglie l'autore a occhio tra 21 e 22; finché non scrive altro resta **21**.
*   **Scelta dell'autore (2026-12-31): Colore 22.** Gioco SDR: 40 / 30 / **Colore 22**, il resto invariato. È una scelta tra due valori pari: la misura non dice che 22 è migliore. La gamma a Colore 22 non è stata rimisurata: NON VERIFICATA. Gioco HDR (Colore 25) e Film non cambiano. Dove i documenti di prima scrivono Colore 21 per Gioco SDR a 40 / 30, da oggi vale 22; le misure già fatte restano a 21.
