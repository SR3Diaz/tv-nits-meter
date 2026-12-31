# ADR 0046 — Calibrazione di Gioco SDR vicino a Film, con Contrasto 40

*   **Stato:** accettato (decisioni e regole dell'autore, 2026-12-23), prima di ogni cattura. La regola della gamma è stata sostituita dall'autore durante la serata, dopo la prima cattura di Gioco: è scritto sotto che cosa si era già visto
*   **Data:** 2026-12-23
*   **Aggiorna:** ADR 0034, sezione 2: 13 / 38 non è più il riferimento da usare. I dati vecchi restano validi per i valori vecchi. ADR 0045: la cattura a) non si fa, serviva solo a capire il passato

## Decisione

**Contrasto di Gioco SDR fisso a 40, né sopra né sotto.** Sotto, per l'autore, l'immagine è spenta. Sopra 40 altri utenti dicono che il bianco cambia: **NON VERIFICATO**, e non si prova.

| Partenza | Film SDR | Gioco SDR |
|---|---|---|
| Contrasto | 45 | 40, fisso |
| Luminosità | 25 | 25, fissa |
| Colore | 25, da ricontrollare a occhio in solo blu | 20 |
| Dettaglio ombre | 0 | 0 |
| BT.1886 | 0 | 0, fisso |
| Guadagno e offset | 0/0/0 | 0/0/0 |
| Local dimming, tono, Spazio colore | Basso, Caldo2, Auto | Basso, Caldo2, Auto |

TV accesa da 30 minuti. Telefono fermo dalla prima all'ultima cattura di calibrazione. Foto dei menu a ogni cambio di modalità.

## Regole, scritte prima

**Film (riferimento)**

*   **F1.** Valori della tabella, foto dei menu.
*   **F2.** Colore a occhio, in solo blu, con le barre SDR di AVS Forum, prima di montare il telefono. Vale il valore scelto dall'autore. Poi si esce dal solo blu.
*   **F3.** `0-saturazione-sdr.mp4`: bianco e colori di riferimento. Da qui Film non si tocca più.
*   **F4.** Video 12: gamma di Film, INFO. Gioco punta comunque a 2,2.

**Gioco**

1.  **Bianco**, `0-saturazione-sdr.mp4`. R/G e B/G del bianco al 75% entro l'1% da F3: il guadagno resta 0/0/0. Se no si cambia solo il guadagno: al massimo 6 tentativi brevi, abbassando e mai alzando. Nei tentativi brevi si cerca di stare entro lo 0,7%, perché il 2026-12-19 la prova breve dava −0,73% e la cattura intera −1,06%; l'1% si giudica sulla cattura intera. Se non rientra si tiene il più vicino e si scrive.
2.  **Gamma**, video 12. Obiettivo 2,2, tutti i grigi entro 0,10. Prima ombre 0. Se non passa: +1 se i grigi scuri sono troppo scuri, −1 se troppo chiari. Vince lo scarto massimo più piccolo.
    *   **Sostituita durante la serata: vedi "Regola nuova della gamma" sotto.**
    *   Proposta di Claude, mai approvata e non usata: il segno e la scelta guardano solo i grigi dal 50% al 20%, quelli che le ombre muovono di più. Con 40 / 20 / −1 il 90% era già a 0,096: se è lui il peggiore, le ombre non lo correggono. Finché non risponde vale la regola scritta sopra.
3.  **Colore**, `0-saturazione-sdr.mp4`, con guadagno e ombre finali: 20, 19 e 21. Conta E contro F3 (ADR 0029). Se 20 è a meno di 0,0014 dal migliore, si tiene 20. Se no, e il migliore è a un estremo, si misura uno scatto in più, una volta sola. La cattura a 20 del punto 1 vale già se guadagno e ombre non sono cambiati.
4.  Foto finale dei menu e tabella dei valori proposti. **Decide l'autore.**

**Quando ci si ferma**

*   **Il grigio al 90% si confonde col bianco**, in Film o in Gioco: la sua luce supera il 90% di quella del bianco, o la cattura perde la sincronia. È lo stesso 10% con cui l'app vede un cambio di patch. Decide l'autore; in Gioco il Contrasto non si cambia.
*   **Una cattura è satura:** alla posa più breve si supera lo 0,8 del fondo scala.
*   La stessa cattura è da rifare due volte di fila.

**Controllo finale, se c'è tempo:** F3 ripetuta. Se il bianco di Film è cambiato oltre l'1%, o E supera 0,010, la serata non vale come confronto. Se non si fa, la stabilità della serata è NON VERIFICATA.

Il confronto con Film del 19 dicembre (43 / 20) è solo INFO.

## Regola nuova della gamma (autore, 2026-12-23, durante la serata)

Sostituisce il punto 2. **Scritta dopo aver visto questi risultati di oggi**, e prima delle altre due catture:

*   Film (`gamma-film`): media 2,411, grigi da 2,39 a 2,44;
*   bianco di Gioco: con guadagno 0/0/0 B/G a −1,04% da Film; con R−1 V−1 B0, prova breve, −0,08% e −0,47%;
*   Colore 20 con guadagno 0/0/0: E 0,0332;
*   **candidato 1** (`gamma-ombre0`): 90% 2,096, 80% 2,140, 70% 2,149, 60% 2,131, 50% 2,149, 40% 2,111, 30% 2,116, 20% 2,088. Scarto massimo dall'80% al 20%: 0,112 (il 20%). Si sapeva quindi già che il 90% è FUORI (0,104).

Si conoscevano anche le catture del 2026-12-19, fra cui 40 / 20 / ombre −1.

| Candidato, il resto uguale (40 / 25, R−1 V−1 B0) | Dettaglio ombre | BT.1886 | Cattura |
|---|---|---|---|
| 1 | 0 | 0 | `gamma-ombre0`, già misurata |
| 2 | −1 | 0 | `gamma-ombre-1` |
| 3 | 0 | −1 | `gamma-bt-1` |

*   Si guardano i grigi **dall'80% al 20%**. Vince lo scarto massimo più piccolo da 2,2.
*   Un candidato che migliora il primo di meno di 0,02 non lo batte: resta il primo.
*   Se il 2 e il 3 differiscono di meno di 0,02, vince quello con lo scarto medio più piccolo.
*   Il **90% non decide**, ma va in tabella, segnato FUORI se supera 0,10. Il limite di 0,10 non cambia.
*   Se il vincitore ha un grigio tra 80% e 20% oltre 0,10, **ci si ferma**. Ombre −1 con BT.1886 −1, o altri valori, solo chiedendo all'autore.
*   Il Colore si misura dopo, con il vincitore impostato. Prima si ricontrolla con una prova breve che il bianco sia entro l'1% da Film.

## Esito (2026-12-23)

Proposta: Colore 21, ombre 0, BT.1886 −1, guadagno R−1 V−1 B0, a 40 / 25. **Scelti dall'autore il 2026-12-23 e definitivi dal 2026-12-24** ("prova a occhio ok", vedi sotto). Film ripetuto è rimasto uguale (E 0,0014), quindi la serata vale. Scostamenti: F4 fatta prima di F3; Colore 19 saltato dall'autore; foto dei menu non mandate. Numeri in `docs/validation/m5b.md`.

## Prova a occhio e valori definitivi (autore, 2026-12-24)

*   **Aggiornato il 2026-12-26 (ADR 0049): Luminosità di Gioco SDR 30.** Il resto non cambia.
*   **Gioco SDR:** Contrasto 40, Luminosità 25, Colore 21, ombre 0, BT.1886 −1, guadagno R−1 V−1 B0, offset 0/0/0, local dimming Basso, Caldo2, Spazio colore Auto.
*   **Film SDR**, invariato: Contrasto 45, Luminosità 25, Colore 25, il resto a 0. *Dal 2026-12-29 Film SDR è a 40 / 30 / Colore 25 (ADR 0056).*
*   **Prova:** con BT.1886 −1 e ombre 0, la barra 17 del video Black Clipping di AVS HD 709 si vede ancora; la 16 e quelle sotto restano nere.
*   **Scostamento:** la prova prevista era una scena molto scura di un gioco, con BT.1886 −1 contro 0. L'autore ha usato quel video al suo posto; il risultato con BT.1886 0 non è riportato.
*   È una prova a occhio, **non una misura**.

## Conseguenze

*   A3, A4 e A5 si fanno dopo, con i valori nuovi. A2 e i grigi scuri per ultimi o un altro giorno: A2 confronta solo catture della stessa sera.
*   Il "nero / bianco 0,025%" era per 13 / 38. Con 40 / 20 era 0,019%; con 40 / 25 non è mai stato misurato.
*   **Colore 21 o 22 (2026-12-30, INFO):** con dE2000 sono pari nel totale; 22 è migliore a metà saturazione, 21 nei colori pieni. Dati e limiti in `docs/validation/m5b.md`, "Nota: Colore 21 o 22?". Gli esiti di questo ADR non cambiano. **Deciso (autore, 2026-12-30): il Colore resta 21.** Motivo: 21 e 22 sono pari in dE2000 (INFO), e 21 è ricontrollato anche a Luminosità 30, 22 no. Nessun altro valore cambia.
*   Il risultato dice "vicino a Film", mai "colore giusto". Vale per questa TV, con local dimming Basso, Xbox e VLC.
*   Script: `tools/v0/calibrazione_sdr.py`.
