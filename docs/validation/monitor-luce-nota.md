# Prova 1: una luce conosciuta, sul monitor

**Stato: PASS (2026-12-30).** Regole e previsioni sono state scritte prima delle misure e non sono cambiate.

Finora nessuna prova confronta il numero dell'app con una luce conosciuta. Qui la luce si conosce senza colorimetro: le immagini hanno solo pixel spenti (0) e accesi (255), e basta contare quelli accesi. Gamma del monitor, curva NVIDIA (resta a 1,04) e correzioni di Windows non contano, perché non ci sono valori in mezzo.

**Che cosa dice:** se il rapporto tra due luci è giusto, dal bianco fino a 1/16 del bianco. **Che cosa non dice:** niente sull'angolo di visione, sulla scena, sulle TV e sui colori. Non è un'accuratezza dell'app.

## Condizioni

*   Monitor Samsung S24F350, 1920×1080, 60 Hz, acceso da almeno 30 minuti. Stanza buia.
*   Menu del monitor: Gamma **Modalità 2**, Contrasto **75**. MAGICBright su Personalizzato (niente contrasto dinamico), MAGICUpscale spento, Modalità gioco spenta, Salva vista spento. Se una voce non c'è, si annota.
*   **Nitidezza al valore di fabbrica.** Quale sia il valore neutro è NON VERIFICATO: il manuale trovato in rete non lo dice. Un valore troppo alto qui dovrebbe contare poco, perché 0 e 255 sono già gli estremi; uno troppo basso mescola i pixel vicini, e la regola 2 lo può scoprire.
*   La **Luminosità** si legge nel menu e si annota. Non si cambia durante la prova.
*   Telefono Oppo Find X9 a circa 2 cm dal centro, parallelo, fermo per tutta la prova. App di cattura della v0, tempi 8,33 / 33,3 / 133 ms, 15 secondi per immagine.

## Immagini

1920×1080, un pixel dell'immagine per ogni pixel dello schermo. In ordine:

| Immagine | Pixel accesi | Luce attesa, con nero / bianco 0,117% |
|---|---|---|
| `bianco-inizio` | tutti | 1 |
| `quarto-1` … `quarto-4` | 1 su 4, le quattro posizioni | 0,2509 |
| `meta` | 1 su 2, a scacchiera | 0,5006 |
| `meta-altra` | l'altra metà della scacchiera, solo informazione | 0,5006 |
| `sedicesimo` | 1 su 16 | 0,0636 |
| `nero` | nessuno | 0,0012 |
| `bianco-fine` | tutti | 1 |

**Atteso** = frazione accesa + (1 − frazione) × nero misurato, tutto diviso per la media dei due bianchi. Il nero si legge al tempo lungo; tutto il resto con la regola dell'app: dal secondo 1, solo i tempi con almeno il 90% dei frame validi.

**Controllo sul PC, fatto il 2026-12-30:** le dieci immagini a tutto schermo sono state rilette dallo schermo e confrontate con i file: **nessun pixel diverso**. Lo script rifà il controllo prima di ogni cattura e si ferma se trova un pixel diverso. Il controllo vede quello che manda Windows, non quello che fa il monitor.

## Regole (dal rapporto del consigliere, più quelle dell'autore)

1.  **Bianco:** se la fine cambia di oltre l'1% rispetto all'inizio, la prova non vale: **NON GIUDICABILE**.
2.  **Pixel che si disturbano:** le quattro posizioni di "1 su 4", sommate e tolto tre volte il nero, devono dare il bianco entro l'1%. Se no: **NON GIUDICABILE**.
3.  **PASS:** ognuna delle quattro "1 su 4" e "1 su 2" entro il 2% dall'atteso, "1 su 16" entro il 3%. Se no: **FAIL**.
4.  Se un'immagine non dà un numero: NON GIUDICABILE.
5.  Una cattura interrotta (frame persi o errore) si sposta tra le scartate e si rifà **tutta la serie**, perché i bianchi stanno all'inizio e alla fine. Un risultato che non piace non si rifà.
6.  **I limiti non cambiano dopo aver visto i dati.** Se è NON GIUDICABILE lo si scrive e basta.

Solo informazione, senza effetto sull'esito: le due metà sommate contro il bianco (se "1 su 2" fallisce, dice se la causa può essere il monitor) e lo scarto in ogni quadrante.

## Previsioni

*   Bianco stabile entro lo 0,5%. Nero / bianco vicino allo 0,12%, come il 28 e il 30 dicembre.
*   La regola 2 è la più incerta: su un pannello LCD un pixel acceso accanto a uno spento può non fare tutta la sua luce. **NON GIUDICABILE è possibile.**
*   Se la prova vale, mi aspetto **PASS**. "1 su 16" è la più difficile: ci sono pochi pixel accesi nella zona (uno ogni 1,1 mm) e il loro numero dipende da dove cade il bordo. La sfocatura a 2 cm dovrebbe assorbire quasi tutto.

## Comandi

1.  `python tools/v0/luce_nota.py immagini out/luce-nota/immagini`
2.  `python tools/v0/luce_nota.py schermo out/luce-nota/immagini` (solo controllo, senza telefono)
3.  `python tools/v0/luce_nota.py cattura out/luce-nota/immagini out/luce-nota/prova` (circa 5 minuti, da solo)
4.  `python tools/v0/luce_nota.py giudica out/luce-nota/prova`

## Valori della prova (scritti prima della cattura, 2026-12-30)

*   **Letti dall'autore:** Luminosità **100**, Nitidezza **60**, Contrasto **75**, curva NVIDIA **1,04**. Luminosità 100 e Nitidezza 60 sono i valori di fabbrica (confermato dall'autore dopo la prova, 2026-12-30).
*   **Dichiarati dall'autore:** monitor acceso da almeno 30 minuti, stanza buia, Gamma Modalità 2, MAGICBright Personalizzato, MAGICUpscale, Modalità gioco e Salva vista spenti. Telefono sul supporto, a circa 2 cm dal centro.
*   **`schermo`:** dieci immagini su dieci, nessun pixel diverso.
*   **Mira** (15 secondi sul bianco, `out/luce-nota/mira/1`, fuori dalla prova): quadranti 0,982 / 0,962 / 1,042 / 1,014, entro lo 0,2% da quelli della misura a Contrasto 75 della sessione prima.

## Esito

**PASS** (2026-12-30). Dieci catture su dieci buone alla prima serie, nessuna scartata o rifatta. Prima di ogni cattura lo schermo era uguale all'immagine. Tutto MISURATO, tranne l'atteso, CALCOLATO contando i pixel accesi e con il nero misurato.

| Immagine | Atteso | Misurato | Scarto | Limite | Quadranti |
|---|---|---|---|---|---|
| `quarto-1` | 0,2508 | 0,2516 | +0,28% | 2% | da +0,20% a +0,36% |
| `quarto-2` | 0,2508 | 0,2517 | +0,35% | 2% | da +0,22% a +0,47% |
| `quarto-3` | 0,2508 | 0,2514 | +0,23% | 2% | da +0,19% a +0,30% |
| `quarto-4` | 0,2508 | 0,2508 | −0,01% | 2% | da −0,25% a +0,24% |
| `meta` | 0,5006 | 0,4992 | −0,28% | 2% | da −0,40% a −0,14% |
| `meta-altra` | 0,5006 | 0,4991 | −0,30% | solo informazione | da −0,39% a −0,21% |
| `sedicesimo` | 0,0636 | 0,0633 | −0,42% | 3% | da −0,93% a +0,43% |

*   **Regola 1, bianco:** 15487,1 all'inizio e 15469,4 alla fine (DN/s), −0,11% (limite 1%).
*   **Regola 2, le quattro "1 su 4" sommate:** +0,21% contro il bianco (limite 1%).
*   **Nero / bianco:** 0,112% (nero 17,3 DN/s, letto a 133 ms).
*   **Le due metà sommate,** solo informazione: −0,29% contro il bianco.
*   **Tempi usati, in ms:** 8 e 33 per bianchi e metà; 8, 33 e 133 per le "1 su 4"; 33 e 133 per "1 su 16"; 133 per il nero.
*   **Previsioni:** tutte come previsto. La regola 2, la più incerta, è passata.
*   **Mira ripetuta** subito prima della prova (`out/luce-nota/mira/2`): quadranti uguali alla prima.
*   **Ricalcolata dal consigliere** sui dati grezzi (2026-12-30, riferito dall'autore): PASS confermato.
*   **Dati:** `out/luce-nota/prova`, una cartella per immagine; solo sul PC, fuori da git.

**Limiti:** vale per questo telefono e questo monitor, tra il bianco e 1/16 del bianco. Le catture sono dell'app della v0 e i conti dello script, con la regola dell'app: l'app vera non ha misurato queste immagini. Non dice niente su angolo, scena, TV e colori, e non è un'accuratezza dell'app.
