# ADR 0056 — Film SDR: che cosa cambia a Contrasto 40 e 49 rispetto a 45?

*   **Stato:** accettato (regole dell'autore, 2026-12-29), prima delle catture. **Solo INFO. Esito (2026-12-29):** a 49 dominante blu-verde; a 40 nessuna; 40 con Luminosità 30 dà la luce di 49 col bianco pulito. **Scelta dell'autore (2026-12-29): 40 / 30**
*   **Aggiorna:** ADR 0046, solo i valori di Film SDR (erano 45 / 25)
*   **Data:** 2026-12-29
*   **Fonte:** ADR 0055 (stesse regole, in Gioco SDR), ADR 0046 (valori di Film)
*   **Priorità:** prova breve prima della LG. Non blocca la release

**Domanda:** in Film SDR, quanto cambiano luce, gamma e tinta del bianco a Contrasto **40** e **49** rispetto a **45**?

## Impostazioni e ordine

**Fisse:** Film SDR, Luminosità 25, Colore 25, Dettaglio ombre 0, BT.1886 0, guadagno e offset a 0, local dimming Basso, Caldo2, funzioni automatiche spente. Video 12 HEVC, Xbox con VLC. **Cambia solo il Contrasto.** Prima di iniziare l'autore rilegge tutto il menu: ha fatto prove a mano su Contrasto e Colore. TV accesa da 30 minuti, telefono fermo dalla prima all'ultima cattura.

1.  `film-45`, il riferimento
2.  `film-40`
3.  `film-49`
4.  `film-45-fine`, il ritorno

## Regole (autore)

*   **Ritorno valido** se R/G e B/G tornano entro lo **0,5%** e la luce del bianco entro il **2%**. Se no, nessun verdetto.
*   **"Dominante":** il bianco pieno o il 90% si sposta di oltre l'**1%** in R/G o B/G rispetto a `film-45`, alla stessa posa. Si scrive anche il verso.
*   **"Bianco schiacciato":** il 90% si avvicina al bianco di oltre **2 punti**.
*   **Si riporta:** luce del bianco, gamma media e di ogni grigio, eventuali saturi, e il **bianco contro il 90% dentro ogni cattura**, per vedere se è sporco già a 45.
*   Se il 90% si confonde col bianco: **"senza numeri"**.
*   **Nessun valore cambia** senza la decisione dell'autore. Alla fine si rimette il Contrasto che sceglie lui e si rilegge il menu.

Precisazioni di Claude, scritte prima delle catture:

*   Il ritorno guarda il bianco e tutti gli otto grigi, come nell'ADR 0055.
*   Il bianco contro il 90% dentro una cattura è un numero senza limite: si riporta, non decide. Per confronto, in Gioco SDR a Contrasto 40 era R/G +0,01%, B/G +0,26% (`prove-finali/ombre0`, MISURATO).
*   Il telefono è stato rimontato: la gamma media si confronta solo tra queste quattro catture. L'inclinazione non è una regola di questa prova.

## Previsioni, STIMATE, scritte prima

**Dato di partenza,** letto dal consigliere su `out/calibrazione-sdr/gamma-film` e rifatto da Claude: a 45 il bianco contro il 90% ha R/G **−0,54%**, B/G **+0,19%**; gamma media 2,411 (MISURATO).

*   **Consigliere.** 40: luce circa −10%, gamma circa 2,41 come a 45, nessuna dominante. 49: luce circa +8%, possibile calo del rosso sul bianco pieno, fiducia bassa.
*   **Claude.** 40: lo stesso. 49: luce circa +8%, e **mi aspetto la dominante blu-verde**, rosso circa −3 / −4% sul bianco pieno, fiducia media. In Gioco il rosso è calato del 2,2% cinque passi sopra il punto pulito e del 7,2% dieci passi sopra (ADR 0055); in Film il −0,54% fa pensare che a 45 il calo sia appena iniziato.

## Una cattura in più: Contrasto 40 con Luminosità 30 (autore, 2026-12-29, scritto prima della cattura)

Chiesta dall'autore **dopo aver visto** `film-45`, `film-40` e `film-49`, prima del ritorno.

**Domanda:** in Film SDR, Contrasto 40 con Luminosità 30 dà la luce di Contrasto 49 senza la dominante?

*   **Cattura `film-40-l30`,** prima di `film-45-fine`: il ritorno vale anche per lei. Tutto il resto uguale. Al ritorno vanno rimessi **tutti e due** i valori: Contrasto 45 e Luminosità 25.
*   **Stesse regole e stessi limiti,** contro `film-45`. In più si riporta la luce contro `film-40`, che ha lo stesso Contrasto.
*   **È INFO:** nessun valore cambia senza la decisione dell'autore.
*   **Previsione di Claude, STIMATA:** luce circa +21% su `film-40`, come da 25 a 30 in Gioco (ADR 0049), quindi circa **+9%** su `film-45`; gamma media come `film-40` (2,366); nessuna dominante sul bianco pieno. Il 90% può superare di poco l'1% in R/G: a `film-40` era già a −0,99%.
*   **Limite:** Colore 25 a Luminosità 30 in Film non si misura: NON VERIFICATO.

## Esito (2026-12-29)

Numeri in `docs/validation/m5b.md`. Ritorno a 45 **PASS** (colore entro 0,12%, luce −0,1%).

*   **40:** luce −10,0%, nessuna dominante (il 90% è a −0,99% in R/G, a un soffio dal limite).
*   **49:** luce +8,4%, **dominante blu-verde:** bianco pieno R/G −3,78%, B/G +0,58%.
*   **40 con Luminosità 30:** luce +8,8%, nessuna dominante (R/G −0,09%, B/G −0,22%).
*   Gamma media uguale in tutte, entro 0,007. Bianco mai schiacciato, nessun saturo.
*   **Previsioni:** giuste quelle del consigliere e quelle di Claude; la gamma è 2,36 e non 2,41, ma non cambia tra i valori.

## Scelta dell'autore (2026-12-29)

**Film SDR: Contrasto 40, Luminosità 30, Colore 25,** il resto invariato: ombre 0, BT.1886 0, guadagno e offset a 0, Caldo2, local dimming Basso. Prende il posto di 45 / 25. La rilettura nel menu la fa l'autore: **da confermare**.

*   **Colore a 40 / 30: NON VERIFICATO.** La somma dei colori (1,012 e 1,014) e i dodici colori sono stati misurati a 45 / 25 e non si rifanno (autore).
*   Gioco SDR è stato avvicinato a Film a 45 / 25 (ADR 0046). I suoi valori non cambiano; che sia altrettanto vicino a Film a 40 / 30 è NON VERIFICATO.

## Limiti

*   Una cattura per valore. I rapporti tra colori sono quelli del telefono: dicono quanto e in che verso si sposta il bianco, non se è giusto.

Script: `tools/v0/prove_finali.py film-sdr`. Passi: `tools/v0/README.md`, sezione 21.
