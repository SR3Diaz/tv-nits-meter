# ADR 0061 — Gioco HDR in local dimming Alto: ST.2084 −3 contro −2, e −3 con Contrasto 43

*   **Stato:** accettato (regole dell'autore, 2026-12-30), **prima di ogni cattura.** Solo INFO. **Esito (2026-12-30): NESSUN VERDETTO,** il ritorno non torna (+2,4% a 10 nits, limite 2%). Valori di riferimento invariati
*   **Data:** 2026-12-30
*   **Fonte:** ADR 0052 (Alto, ST −2, Contrasto 43), ADR 0053 (video a 5 nits, inclinazione, errore, limite del 20% su nero)
*   **Non cambia i valori di riferimento dell'autore,** qualunque sia l'esito: Basso, ST.2084 −2, Contrasto 50. La scelta di Basso (ADR 0052) non si riapre

**Domanda:** in Gioco HDR con local dimming Alto, ST.2084 −3 è più vicino alla PQ di −2? E −3 con Contrasto 43?

## 1. Condizioni e catture

**Fisse:** Gioco HDR, Kodi su Xbox a 60 Hz, 24 Hz disattivati, Game HDR acceso, Xbox 0 / 1000 / 1000, Luminosità 50, Colore 25, Dettaglio ombre 0, guadagno 0/0/0, Caldo2, Spazio colore Auto. Video già pronti: `f2-cinque-1000-nits.mp4` e `f2-nero-1000-nits.mp4`. TV accesa da almeno 30 minuti. **Telefono mai toccato dopo l'inclinazione.** Dopo aver messo Alto si aspettano **2 minuti**. L'autore rilegge il menu prima di ogni cattura.

| # | Cartella in `out/alto-st-3` | Local dimming | ST.2084 | Contrasto | Sfondo |
|---|---|---|---|---|---|
| 0 | `inclinazione` (video 12, Gioco SDR 40 / 30, limite 0,04) | Basso | — | — | — |
| 1 | `cinque-1000-st-2` | Alto | −2 | 50 | 5 nits |
| 2 | `nero-1000-st-2` | Alto | −2 | 50 | nero |
| 3 | `cinque-1000-st-3` | Alto | −3 | 50 | 5 nits |
| 4 | `nero-1000-st-3` | Alto | −3 | 50 | nero |
| 5 | `nero-1000-st-3-c43` | Alto | −3 | 43 | nero |
| 6 | `cinque-1000-st-3-c43` | Alto | −3 | 43 | 5 nits |
| 7 | `cinque-1000-st-2-ritorno` | Alto | −2 | 50 | 5 nits |

## 2. Regole (autore)

1.  **Errore di forma** dalla PQ come nell'ADR 0053, da 50 a 1000 nits. Per ogni sfondo si usano **solo i gradini leggibili in tutte le catture confrontate**, e si scrive quali. Se in una cattura il gradino a 1004 è saturo si arriva a 904. **La posa non si accorcia.**
2.  **Ritorno** (7 contro 1) entro il **2%** su tutti i gradini leggibili. Se no **nessun verdetto**.
3.  **"−3 migliore di −2"** (Contrasto 50) solo se:
    *   a) su 5 nits l'errore scende di **almeno 2 punti**;
    *   b) su nero 10 e 20 nits non sono **oltre il 20% sotto la PQ**.
4.  **"−3 con Contrasto 43 interessante"** solo se:
    *   a) su 5 nits l'errore è **entro 2 punti** da quello di −2 a Contrasto 50;
    *   b) su nero 10 e 20 nits non sono oltre il 20% sotto la PQ;
    *   c) su nero almeno **4 gradini su 5** sono distinti sopra i 1000 nits.
5.  **Si riportano anche:** su 5 nits quanti gradini sono distinti e quanti saturi; lo scarto dalla PQ di ogni gradino; luce a 203 nits e massima contro −2 a Contrasto 50.
6.  Le soglie non cambiano dopo aver visto i dati. Non si cancella niente.

Precisazioni di Claude, scritte prima delle catture:

*   **Gradini in comune:** su 5 nits le quattro catture 1, 3, 6 e 7; su nero le tre 2, 4 e 5. Anche la scala migliore si calcola su quei gradini.
*   **"Entro 2 punti"** (regola 4a) vuol dire non oltre 2 punti **più alto**. Un errore più basso non è un difetto.
*   **"Distinto"** è quello dell'ADR 0052: oltre il 2% sopra l'ultimo gradino distinto, partendo da quello a 1004.
*   **Saturo** è un gradino con troppi pixel oltre l'80% del fondo scala anche alla posa più corta. Se il più alto è saturo, la luce massima è "almeno" quella letta e il confronto della massima non si dà.
*   **Fino a 204 nits un gradino non leggibile non può essere saturazione:** quella cattura è da rifare.
*   Una cattura rovinata da un gesto si rifà **una volta**; quella vecchia va in `out/alto-st-3-scartate`. Un risultato che non piace non si rifà. Se si tocca il telefono si rifanno l'inclinazione e le catture già fatte.
*   **I numeri si leggono dopo la settima cattura.** Prima, lo script dice solo "buona" o "da rifare".
*   Si giudica il verde. I confronti si fanno senza arrotondare.
*   **Controllo in più, solo INFO** (idea dell'autore, scritto prima di ogni cattura HDR): `nero-1000-st-2` si confronta con `out/picco-fase2-alto/nero-1000-st-2` del 27 dicembre, stesse impostazioni e telefono in un'altra posizione. Non corregge niente e non tocca i verdetti: se le due sono diverse, non si sa se per il telefono o per la TV.
*   **Mira e inclinazione:** telefono rimontato, cinque letture di `mira.py` (`out/alto-st-3-mira`), scarto da 0,031 a 0,009. Video 12: **PASS, 0,032** (quadranti 2,189 / 2,191 / 2,159 / 2,159).

Script: `tools/v0/alto_st3.py`, con le funzioni di `picco_alto.py` e `st_basso.py`. Sulle catture vere del 27 e 28 dicembre ridà gli errori già pubblicati. Passi: `tools/v0/README.md`, sezione 22.

## 3. Previsioni, STIMATE, scritte prima

| | Consigliere | Claude |
|---|---|---|
| Nero, −3, Contrasto 50: errore | circa 6% | **6,1%** |
| Nero, −3, Contrasto 50: 10 e 20 nits | circa −20% e −23% | **−20% e −23%** |
| Nero, −3, Contrasto 43: errore | circa 4% | **4,1%** |
| Nero, −3, Contrasto 43: 10 e 20 nits | circa −10% e −13% | **−10% e −13%** |
| 5 nits, −2, Contrasto 50: errore | circa 5–6% | **5,6%** |
| 5 nits, −3, Contrasto 50: errore | circa 2% | **2,2%** |
| 5 nits, −3, Contrasto 43: errore | circa 6% | **6,3%** |
| Luce a 203 nits, da −2 a −3 | circa −7% | **−7%** su tutti e due gli sfondi |
| Luce a 203 nits, −3 a Contrasto 43 | — | **−35%** su nero, **−31%** su 5 nits |
| Distinti oltre 1000, −3 a Contrasto 43 | — | **5 su 5** su nero; su 5 nits 4, l'ultimo saturo |
| "−3 migliore di −2" | — | **NO**, per il nero a 20 nits |
| "−3 con Contrasto 43 interessante" | — | **SÌ**, di poco sul punto a |

*   **Come le ha fatte Claude:** per ogni gradino, il cambio da 0 a −2 misurato in Alto, diviso in due scatti uguali, più un terzo; per il Contrasto 43, il rapporto 43 / 50 misurato a −2. In Basso lo stesso calcolo, da 0 e −1 a −2, sbaglia al massimo del 2% per gradino (MISURATO).
*   **Non sono indipendenti** da quelle del consigliere: gli stessi dati e quasi lo stesso calcolo.
*   **Su 5 nits la fiducia è bassa** per tutti e due. In Alto non è mai stato misurato: si suppone uguale al grigio, come succede in Basso.
*   Su nero a −3 il gradino a 10 nits cade proprio sul limite del 20%: può andare da una parte o dall'altra.

## 4. Limiti

*   **Una cattura per caso.** Il ritorno controlla solo 5 nits a −2.
*   **Finestra al 10%.** Aloni e piccole luci **non sono misurati**: sono il motivo per cui l'autore usa Basso (ADR 0052).
*   Kodi non è un gioco.
*   **Colore a −3 non misurato.**
*   I rapporti sono MISURATI, i nits sono nominali. L'inclinazione si controlla in Gioco SDR con Basso, non in Alto.

## 5. Alla fine

L'autore rimette e rilegge **Gioco HDR:** Basso, ST.2084 −2, Contrasto 50, Dettaglio ombre 0, Colore 25. Poi si controlla **Gioco SDR:** 40 / 30 / Colore 21, BT.1886 −1.

## 6. Esito (2026-12-30)

**Nessun verdetto.** Tabelle in `docs/validation/m5b.md`.

*   **Inclinazione PASS** (0,032). Sette catture su sette buone alla prima.
*   **Ritorno FAIL:** +2,4% a 10 nits, limite 2%; gli altri gradini leggibili entro l'1,4%. Per la regola 2 la serata non vale, anche se manca poco. La soglia non si tocca e la cattura non si rifà: nessun gesto sbagliato, nessuna luce in più nella stanza.
*   **I numeri restano come INFO.** Le altre regole avrebbero detto NO a "−3 migliore di −2" (nero a −20,2% e −20,5%) e SÌ a "−3 con Contrasto 43 interessante". Non è un verdetto.
*   **Gradini usati:** su 5 nits da 50 a 904 per l'errore (1004 saturo a Contrasto 50), su nero da 50 a 1004; 10 e 20 nits per la regola del 20%.

| Previsioni e misure | Consigliere | Claude | Misurato |
|---|---|---|---|
| Nero, −3, C 50: errore | circa 6% | 6,1% | 5,51% |
| 10 e 20 nits | −20% e −23% | −20% e −23% | −20,2% e −20,5% |
| Nero, −3, C 43: errore | circa 4% | 4,1% | 3,77% |
| 10 e 20 nits | −10% e −13% | −10% e −13% | −11,0% e −11,3% |
| 5 nits, −2, C 50: errore | 5–6% | 5,6% | 5,53% (ritorno 5,96%) |
| 5 nits, −3, C 50: errore | circa 2% | 2,2% | 2,57% |
| 5 nits, −3, C 43: errore | circa 6% | 6,3% | 7,06% |
| 203 nits, da −2 a −3 | circa −7% | −7% | −6,6% su 5 nits, −7,7% su nero |
| 203 nits, −3 a C 43 | — | −31% e −35% | −31,8% su 5 nits, −34,4% su nero |

## Alternative

*   **Posa più corta contro la saturazione,** respinta dall'autore (regola 1, come nell'ADR 0052).
