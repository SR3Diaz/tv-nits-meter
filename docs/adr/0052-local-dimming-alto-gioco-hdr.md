# ADR 0052 — Gioco HDR: local dimming Alto o Basso? Con ST.2084 in Alto

*   **Stato:** accettato (regole dell'autore, 2026-12-27), scritto prima delle catture con Alto e con ST.2084 diverso da 0; le sezioni 2c, 2d e 2e dopo le prime. **Esito (2026-12-27):** Alto contro Basso senza verdetto; Alto con ST −2 "candidato", INFO; Contrasto resta 50 (`docs/validation/m5b.md`). ST.2084 in Basso: ADR 0053. **Decisione dell'autore (2026-12-28): resta Basso.** Ha già guardato Alto a occhio, in Gioco e in Film: perde dettaglio nelle piccole luci. È dichiarato, non misurato. Il "candidato" è chiuso e le prove a occhio in Alto non servono più.
*   **Data:** 2026-12-27
*   **Fonte:** ADR 0050 (serie con Basso, calcolo dell'errore), ADR 0048 (dove la luce si ferma), ADR 0031 (Alto era una prova facoltativa)

**Scopo:** vedere se in Gioco HDR, con picco dichiarato 1000, il local dimming **Alto** dà una curva più vicina alla PQ di **Basso**, e se in Alto serve un **ST.2084 diverso da 0**. I valori di riferimento non cambiano con questa prova: decide l'autore.

## 1. Le catture

Cartella separata, `out/picco-fase2-alto`: `picco_fase2.py` rifiuta le cartelle che non conosce. Stessi video della fase 2, da Kodi: `f2-nero-1000`, `f2-grigio-1000` e, solo in Alto, `f2-nero-2000`. Ordine:

| | Local dimming | ST.2084 | Catture |
|---|---|---|---|
| 1 | Alto | 0 | `nero-1000`, `grigio-1000`, `nero-2000` (INFO: i dettagli sopra i 1000 nits) |
| 2 | Alto | −2, poi −3, solo se serve | `nero-1000-st-2`, `grigio-1000-st-2`, poi le stesse con `-st-3` |
| 3 | Basso | 0 | `nero-1000-ritorno`: la TV è tornata come prima? |

Il confronto a Basso e ST 0 sono le catture già fatte in `out/picco-fase2`.

*   **Cambiano solo ST.2084 e il local dimming.** Dopo un cambio di local dimming si aspettano **2 minuti**; a ogni cambio, anche di ST, l'autore rilegge tutto il menu. Contrasto resta 50 e Colore 25. Il resto è come nell'ADR 0050, sezione 3.
*   Il telefono non si tocca dalla prova HDR10+ dello stesso giorno. L'inclinazione è quella già controllata con Basso (0,029): con Alto non si ripete.

## 2. Regole (autore)

1.  **Ritorno a Basso.** `nero-1000-ritorno` uguale a `nero-1000-fine` della serie con Basso entro il **2%**, da 50 nits in su. Se no, **nessun verdetto, né su Alto né su ST**: il local dimming può essere rimasto bloccato, o qualcosa si è spostato.
2.  **Confronto:** errore di forma dalla PQ da **50 a 1000 nits** (ADR 0050, regola 4), Alto, con il valore di ST scelto (sezione 2b), contro Basso a ST 0, su nero e su grigio.
3.  **"Alto più vicino":** oltre **2 punti** in meno su almeno uno dei due sfondi, e non oltre 2 punti in più sull'altro. Altrimenti **resta Basso**.
4.  **Gradini non leggibili.** Con Basso, nella posa da 8,33 ms, il pixel più alto è a circa il 56% del fondo scala (MISURATO); il limite è l'80%. Se con Alto qualche gradino non si legge, lo si scrive, e Alto e Basso si confrontano solo sui gradini leggibili in tutti e due, dicendo quali. Se ne manca qualcuno **da 50 a 1000 nits, il confronto è INFO, non un verdetto**.
5.  **La posa non si accorcia:** in Gioco la retroilluminazione può lavorare a 120 Hz. Il telefono non si sposta.
6.  Si riportano anche, come INFO: luce massima rispetto a Basso, gradino dove la luce si ferma, gradini a 10 e 20 nits, quanti gradini si distinguono sopra i 1000.

Precisazioni di Claude, anche queste scritte prima delle catture:

*   Su nero, Basso è `nero-1000-fine`: è la cattura più vicina nel tempo, ed è la stessa del controllo del ritorno. Su grigio è `grigio-1000` della verifica di oggi.
*   **Un gradino sopra i 1000 "si distingue"** se la sua luce supera di oltre il **2%** quella dell'ultimo gradino distinto, partendo da quello a 1000. Il 2% è quello dell'ADR 0048. I gradini sono cinque: 1100, 1200, 1350, 1500 e 2000 nits.
*   Se un gradino alto non si legge, la luce massima è "almeno" quella letta, e dove la luce si ferma non si sa.
*   Un gradino mancante su un solo sfondo rende INFO tutto il confronto, perché la regola 3 li usa tutti e due.
*   Si giudica il verde.

Lo script è `tools/v0/picco_alto.py`: usa le funzioni di `picco_fase2.py`.

## 2b. ST.2084 (autore, 2026-12-27)

Scritta prima delle catture. Sostituisce due versioni dello stesso giorno ("−1, massimo −2" e "anche in Basso"), con cui non è stata fatta nessuna cattura.

1.  **Quando si prova, solo in Alto.** −2 solo se a ST 0, su grigio, i gradini a **50 e 100 nits sono tutti e due oltre il 10% sopra la PQ**. −3 solo se a −2, su grigio, il gradino a **50 nits è ancora oltre il 10% sopra la PQ**.
2.  **Un ST diverso da 0 vince da solo** se la **media dei due errori** (nero e grigio, da 50 a 1000 nits) scende di oltre **2 punti** e nessuno dei due sfondi peggiora di oltre 2 punti.
3.  Se uno sfondo migliora e l'altro peggiora, tutti e due di oltre 2 punti: **DECIDE L'AUTORE**. In tutti gli altri casi **resta 0**.
4.  Se passano sia −2 sia −3 vince la media più bassa; entro 2 punti, il più vicino a 0.
5.  **Alto contro Basso:** il valore scelto in Alto si confronta con Basso a ST 0, con la regola 3 della sezione 2. Se ST è DECIDE L'AUTORE, si confronta Alto a ST 0 e si riportano anche gli altri valori. Se cambiano sia il local dimming sia ST, il risultato è della coppia.
6.  Se in Alto a ST 0 manca un gradino leggibile da 50 a 1000 nits, il confronto è INFO e ST in Alto **si salta**.
7.  Si riportano i gradini a 10, 20, 50 e 100 nits in luce assoluta, contro Basso a ST 0: abbassare ST può chiudere le ombre.

**Previsione del consigliere dell'autore, scritta prima** (errore nero / grigio): −2 circa 9% / 4,5%; −3 circa 13% / 1,5%. Riguardava ST in Basso, che poi non si è provato. È una simulazione, non un dato.

Precisazioni di Claude: "sopra la PQ" è con la scala migliore della cattura, da 50 a 1000 nits come per l'errore. Un valore di ST con un gradino da 50 a 1000 non leggibile non può vincere. Se un valore vince da solo e l'altro sarebbe DECIDE L'AUTORE, vale quello che vince da solo.

## 2c. Eccezione: ST.2084 su nero in Alto, solo INFO (autore, 2026-12-27)

Scritta **dopo** le tre catture in Alto a ST 0 e **prima** di queste due. In Alto, su grigio, i gradini da 1000 nits in su sono saturi, quindi per la regola 6 ST si saltava. Su nero però sono tutti leggibili: l'autore decide di provare lo stesso.

*   Due catture in Alto con `f2-nero-1000-nits.mp4`: ST.2084 **−2**, poi **−3** (`nero-1000-st-2`, `nero-1000-st-3`). Cambia solo ST, menu riletto ogni volta. Poi il ritorno a Basso e ST 0, come previsto: se non è uguale entro il 2% non valgono né Alto né ST.
*   **Solo INFO:** senza il grigio la regola 2 della sezione 2b non si può applicare, e nessun valore di ST può vincere.
*   **Previsione del consigliere, scritta prima** (errore da 50 a 1000 nits, su nero in Alto): 10,0% a ST 0 (già misurato), circa 3,9% a −2, circa 4,5% a −3. È una simulazione, non un dato.
*   Il grigio in Alto non si rifà: si riportano, come INFO, errore e scarto dalla PQ sui soli gradini leggibili, accanto a Basso sugli stessi gradini.

## 2d. Alto con ST.2084 −2: grigio, Colore e "candidato", solo INFO (autore, 2026-12-27)

Eccezione decisa dall'autore **dopo aver visto ST −2 su nero** (errore 3,2%) e scritta prima di queste catture. **ST −3 e Contrasto 43 non si fanno:** a −2 l'errore è già basso e i gradini a 10 e 20 nits sono già sotto la PQ. Contrasto resta 50. (Contrasto 43 è poi stato rimesso dall'autore, sezione 2e.)

1.  `grigio-1000-st-2`: `f2-grigio-1000-nits.mp4`. I gradini da 1000 nits in su saranno saturi, si sa già. Errore da **50 a 904 nits**, sugli stessi gradini, per Alto a ST −2, Alto a ST 0 e Basso a ST 0. Si riportano anche 10 e 20 nits. **Previsione del consigliere, scritta prima:** circa 5%, contro circa 12% in Basso. È una simulazione.
2.  `colore-25-st-2`: `0k-saturazione-hdr-kodi.mp4` a Colore 25. Somma R+G+B / bianco e dodici colori, accanto alla cattura a 25 dello stesso giorno in Basso. Se la somma è fuori da **0,97–1,03** si segnala e basta: non si provano altri valori.
3.  Ritorno a ST 0 e Basso: `nero-1000-ritorno`, regola 1 della sezione 2. Se non è uguale entro il 2%, **nulla di quanto fatto in Alto vale**.

**"Candidato":** Alto con ST −2 lo è se il ritorno passa, se su nero e su grigio l'errore non supera quello di Basso di oltre **2 punti**, e se su almeno uno dei due è più basso di oltre 2 punti. **Non è un verdetto:** decide l'autore dopo la prova a occhio. Su nero l'errore va da 50 a 1000 nits, su grigio da 50 a 904.

## 2e. Contrasto 43 in Alto con ST −2, solo INFO (autore, 2026-12-27)

Decisa dall'autore **dopo** le catture della sezione 2d e scritta **prima** di questa.

*   `grigio-1000-st-2-c43`: Alto, ST −2, `f2-grigio-1000-nits.mp4`, **Contrasto 43**. Cambia solo il Contrasto, menu riletto.
*   Si confronta con la stessa cattura a Contrasto 50: errore sui gradini da 50 nits in su (fino a 1000, come sempre) leggibili in tutte e due, scarto dalla PQ, luce assoluta a 10, 20, 50, 100 e 203 nits.
*   **Se a 43 l'errore è più basso di oltre 2 punti,** serve anche `nero-1000-st-2-c43`, per vedere se migliora pure lì. **Altrimenti Contrasto resta 50 e il capitolo è chiuso.**
*   **Previsione del consigliere, scritta prima:** errore più alto che a Contrasto 50 (5,6%), toni medi circa il 25% più scuri. È una simulazione.
*   Poi Contrasto 50, ST 0, Basso e il ritorno: vale anche per questa cattura.

## 3. Limiti

*   **Finestra al 10%.** Gli aloni e i dettagli piccoli nelle ombre **non si misurano così**: sono proprio le cose per cui di solito si sceglie tra Alto e Basso.
*   Il telefono vede solo la finestra al centro, non lo sfondo intorno.
*   Una cattura per caso. Il ritorno a Basso controlla solo la serie su nero.
*   **ST diverso da 0 in Basso non è misurato** (scelta dell'autore): su nero la curva a 50 nits è già giusta e scenderebbe solo. **Su grigio in Basso i toni scuri restano sopra la PQ:** +30,7% a 50 nits, +15,5% a 100 (MISURATI).
*   Colore in Alto: solo 25, solo con ST −2, una cattura (sezione 2d). Contrasto: solo 50, e 43 in una cattura (sezione 2e).
*   Picco 1000, Kodi, questa TV. Kodi non è un gioco (ADR 0050, sezione 4).
*   I rapporti sono MISURATI, i nits sono nominali.

## Alternative

*   **Posa più corta per evitare la saturazione:** respinta dall'autore (regola 5).
*   **Allontanare il telefono:** respinta dall'autore, si perderebbe il confronto con Basso.
