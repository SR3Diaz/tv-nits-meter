# ADR 0033 — Valori SDR nuovi del QN90A e ricontrollo

*   **Stato:** **superato dall'ADR 0034 (autore, 2026-12-22), senza nessuna cattura.** Tornano i valori "prima" della tabella. Era: valori accettati (decisione dell'autore, 2026-12-20). Quattro valori ancora da chiedere. Criteri del ricontrollo scritti qui, prima di ogni cattura
*   **Data:** 2026-12-20
*   **Riapre:** "Gioco SDR è chiuso" e "Film SDR non si tocca" (ADR 0030 e 0031). Riguarda **solo il QN90A in SDR**: non la LG, non i profili HDR

## 1. I valori

| | Gioco SDR, prima | Gioco SDR, **adesso** | Film SDR, prima | Film SDR, **adesso** |
|---|---|---|---|---|
| Contrasto | 13 | **40** | 43 | **45** |
| Luminosità | 38 | **25** | 20 | **25** |
| Colore | 21 | **20** | 25 | DA CHIEDERE |
| Local dimming | Basso | **Basso** | Basso | **Basso** |
| Dettaglio ombre | −1 | DA CHIEDERE | 0 | DA CHIEDERE |
| BT.1886 | 0 | DA CHIEDERE | 0 | DA CHIEDERE |
| Guadagno a 2 punti | R0 V−11 B−13 | DA CHIEDERE | non annotato | DA CHIEDERE |

"DA CHIEDERE" non vuol dire "uguale a prima". Finché la tabella non è completa il ricontrollo e la serata HDR non partono.

**Le misure vecchie restano valide per i valori vecchi.** Tutto quello che è in `docs/validation/m5b.md` fino al 2026-12-20 si riferisce alle impostazioni scritte accanto a ogni misura, mai a quelle nuove.

## 2. Ricontrollo

È una verifica, non una ricerca: non si prova nessun altro valore. Se qualcosa non passa, decide l'autore. Cinque catture da Xbox con VLC, script `tools/v0/m5b_ricontrollo_sdr.py`, passi in `tools/v0/README.md`, sezione 10. Circa 25 minuti più 30 di TV accesa (STIMATO).

| Prova | Cattura | Passa se | Da dove viene il limite |
|---|---|---|---|
| S1 | tutte e tre le saturazioni | al massimo 2 patch scartate, linearità entro il 2% | ADR 0029 |
| S2 | `film-1` e `film-2`, inizio e fine | E entro 0,010, nessuna patch oltre 0,020 | ADR 0029 |
| gamma-gioco | video 12 in Gioco | media entro 0,05 da 2,18, ogni grigio entro 0,10 dalla cattura di riferimento | S6, invariata |
| gamma-film | video 12 in Film | media entro 0,05 da 2,409, ogni grigio entro 0,10 dalla cattura vecchia di Film | gli stessi limiti di S6 |
| S4 | bianco al 75% di Gioco contro Film | R/G e B/G entro l'1% | ADR 0029 |
| S5 | saturazione di Gioco contro Film | E entro 0,050 | ADR 0029 |
| F1 | saturazione di Film contro Film del 2026-12-19 | E entro 0,050 | lo stesso limite di S5 |

*   **INFO, senza limite:** luce del bianco di Gioco rispetto a Film; luce di ogni grigio rispetto a una gamma 2,2 (Gioco) e 2,4 (Film).
*   **F1 confronta due sere.** Quanto cambi da sola la misura da una sera all'altra è NON VERIFICATO, per questo il limite è quello largo. Il colore del bianco di Film non si giudica contro la sera vecchia: con il telefono rimontato si sposta.
*   **S3 non si fa:** serve a cercare il Colore.

## 3. Cosa aspettarsi (STIMATO, scritto prima)

*   **gamma-gioco può non passare.** Con Contrasto 40, Luminosità 20 e ombre −1 (MISURATO il 2026-12-19) la media era 2,256 e un grigio era a 0,102 dal riferimento: fuori da tutti e due i limiti. I grigi al 30% e 20% avevano circa il 10% di luce in meno di una gamma 2,2. Con Contrasto 13 la sola Luminosità spostava la gamma al massimo di 0,008. Dettaglio ombre invece conta: ogni scatto verso l'alto schiarisce i grigi scuri.
*   **S5 può non passare di pochissimo:** con Contrasto 13, Colore 20 dava E 0,0514 e Colore 21 dava 0,0511. Tra 20 e 21 non c'era una differenza misurabile.
*   **S4 dipende dal guadagno:** con il guadagno a zero, il 2026-12-19, R/G era a −7%.

Un FAIL dice che i valori nuovi sono lontani da quelli di riferimento, non che sono sbagliati. Se l'autore li preferisce così, la decisione si scrive qui.

## Conseguenze

*   La serata di Gioco HDR (ADR 0031) controlla che SDR resti sui valori **nuovi**. Le sue regole non cambiano.
*   Il bianco di Film SDR in quella serata è già solo INFO, quindi i valori nuovi di Film non la toccano.
