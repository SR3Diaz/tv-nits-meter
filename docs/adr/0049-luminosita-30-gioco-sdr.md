# ADR 0049 — Gioco SDR: Luminosità 30 al posto di 25?

*   **Stato:** accettato (regola dell'autore, 2026-12-26), scritto prima delle catture
*   **Data:** 2026-12-26
*   **Riguarda:** ADR 0046. L'autore ha scelto **30** (2026-12-26)

## Prova

Dopo la fase 1 dell'ADR 0048, con il telefono ancora fermo. Prima si rimettono Game HDR acceso e l'Xbox a 0 / 1000 / 1000.

Gioco SDR, Xbox con VLC, `12-gamma-sdr-apl.mp4` (HEVC). Contrasto 40, Colore 21, ombre 0, BT.1886 −1, guadagno R−1 V−1 B0, offset 0/0/0, local dimming Basso, Caldo2: controllati nel menu con l'autore.

1.  **Luminosità 25** (`l25`): riferimento della serata.
2.  **Luminosità 30** (`l30`): cambia solo quella.

## Regola

*   **Prima, il riferimento:** se la gamma media a 25 è diversa di oltre 0,02 da quella del 23 dicembre (2,202), ci si ferma e decide l'autore.
*   **30 va bene se,** tutte insieme:
    *   tutti gli 8 grigi sono entro 0,10 da 2,2, compreso il 90%;
    *   la gamma media è entro 0,02 da quella a 25;
    *   il grigio al 90% resta distinto dal bianco: al massimo lo 0,90 della sua luce (ADR 0046).
*   Si riporta quanto cambia la luce del bianco. Non decide.
*   **Se passa,** sceglie l'autore tra 25 e 30. **Se non passa,** resta 25 e non si toccano altri comandi.
*   Una cattura satura, o con un grigio senza numero, si rifà.

## Limiti

*   **Colore e bianco a Luminosità 30 restano NON VERIFICATI:** in questa sessione non si rimisurano.
*   Una cattura per valore. Il 2,202 è dell'app, qui misura l'app di cattura della v0: il 23 dicembre davano 2,202 e 2,203 (`docs/validation/m5b.md`), con Colore 21 e 20.
*   Script: `tools/v0/calibrazione_sdr.py luminosita`.

## Esito (2026-12-26): Luminosità 30 PASS, scelta dall'autore

Numeri in `docs/validation/m5b.md`. Grigio più lontano da 2,2: 0,049. Media +0,004 da 25. Bianco +21,2%.

*   **Il riferimento a 25 è passato al terzo tentativo** (−0,033, −0,022, −0,012 dal 2,202). Le prime due volte ci si è fermati e l'autore ha raddrizzato il telefono; il limite non è cambiato. La gamma è tornata man mano che i quadranti si avvicinavano (differenza 0,100, 0,084, 0,035): la causa probabile è l'inclinazione, NON VERIFICATA.
*   **Per la prossima volta, da decidere prima:** il confronto con un altro giorno misura anche la posizione del telefono. Si può tenere solo come avviso.
*   **Scelta dell'autore (2026-12-26), confermata come definitiva: Luminosità 30.** Gioco SDR definitivo: Contrasto 40, Luminosità **30**, Colore 21, ombre 0, BT.1886 −1, guadagno R−1 V−1 B0, offset 0/0/0, local dimming Basso, Caldo2, Spazio colore Auto. Film resta a 25. L'SDR è chiuso.
*   **Bianco ricontrollato sui RAW delle due catture.** Dal consigliere dell'autore: da 25 a 30 cambia al massimo dello 0,25% sui grigi e dello 0,6% sul bianco pieno. Rifatto da Claude: 0,28% sui grigi, 0,63% sul bianco pieno (R/G e B/G, MISURATO).
*   **Il Colore a 30 resta NON VERIFICATO.** Superato il 2026-12-27: vedi l'esito in fondo.

## Colore 21 a Luminosità 30: regola (autore, 2026-12-27, scritta prima delle catture)

**Domanda:** il Colore 21, scelto a Luminosità 25, vale anche a 30?

Gioco SDR, Xbox con VLC, `0-saturazione-sdr.mp4`. **Tre catture, cambia solo Luminosità: 30 (`l30-a`), 25 (`l25`), di nuovo 30 (`l30-b`).** Fissi: Contrasto 40, Colore 21, ombre 0, BT.1886 −1, guadagno R−1 V−1 B0, offset 0, local dimming Basso, Caldo2, Spazio colore Auto. Menu riletto prima di ogni cattura. Telefono mai toccato.

*   **E** tra due catture: metodo dell'ADR 0029, ogni colore diviso per il bianco della stessa cattura. È la distanza diretta, come in S2: nessuna correzione della gamma.
*   **Prova valida** se le due catture a 30 hanno E entro **0,010**, il limite di ripetibilità già usato.
*   **"Colore 21 vale anche a 30"** se E tra 25 e **ognuna** delle due a 30 è entro **0,010**, e il bianco R/G e B/G è entro l'**1%**.
*   **Se la prova è valida ma supera un limite,** non si cambia niente e non si provano altri valori: si riportano i dodici colori e decide l'autore se rifare la serie contro Film.
*   INFO: somma di rosso, verde e blu pieni divisa per il bianco nelle tre catture; quanto sale il bianco a 30; patch peggiore.
*   **Limite:** dice che il colore non cambia tra 25 e 30, quindi vale la scelta del 23 dicembre, "vicino a Film". Non dice che è il colore giusto in assoluto.
*   Alla fine Luminosità resta 30. Script: `tools/v0/calibrazione_sdr.py colore-30 out/colore-luminosita-30`.

### Esito (2026-12-27): **Colore 21 vale anche a Luminosità 30**, con uno scostamento dalla regola

Confronto tra `l30-a` (questa sera, Luminosità 30) e `gioco-21` del 2026-12-23 (Luminosità 25, il resto uguale). Tutto MISURATO; i numeri li ha trovati il consigliere dell'autore e Claude li ha rifatti dalle catture.

| | Valore | Limite |
| --- | --- | --- |
| E sui dodici colori | 0,0061 | 0,010 |
| Patch peggiore (INFO) | giallo 50%, 0,0093 | — |
| Bianco R/G | −0,13% | 1% |
| Bianco B/G | +0,38% | 1% |

INFO, somma di rosso, verde e blu pieni divisa per il bianco (canali R / G / B): 1,024 / 1,016 / 1,074 a 30, 1,017 / 1,010 / 1,069 a 25.

**Scostamento dalla regola scritta sopra (scelta dell'autore, dopo la prima cattura):**

*   **una cattura invece di tre:** `l25` e `l30-b` non sono state fatte;
*   **confronto con un'altra sera:** dentro E ci sono anche il telefono rimontato e la TV di un altro giorno;
*   **ripetibilità di questa sera non misurata:** la condizione "prova valida" non è stata controllata.

Quanto sale il bianco a 30 non si legge da qui, perché il telefono è stato rimontato: vale il +21,2% del 2026-12-26. Resta il limite di prima: dice che il colore non è cambiato oltre il limite rispetto a 25, quindi vale "vicino a Film"; non dice "colore giusto". Nessun valore cambia: Luminosità 30, Colore 21.

## Luminosità 35, solo INFO: regola (autore, 2026-12-28, scritta prima della cattura)

**Domanda:** in Gioco SDR, Luminosità **35** dà più luce di 30 senza cambiare gamma e colore del bianco?

*   **Una cattura,** `luminosita-35`, subito dopo il ritorno a Contrasto 40 dell'ADR 0055, telefono fermo. Video 12, Xbox con VLC. Contrasto 40, Colore 21, ombre 0, BT.1886 −1, guadagno R−1 V−1 B0, Basso, Caldo2. Cambia solo la Luminosità.
*   **Si riporta** rispetto a 30: gamma di ogni grigio, R/G e B/G del bianco, luce del bianco, nero / bianco.
*   **35 va bene se,** tutte insieme: la media della gamma cambia al massimo di **0,02**; il colore del bianco dell'**1%** (R/G e B/G); **nessun grigio è saturo.**
*   **È INFO:** decide l'autore a occhio. Fino ad allora resta 30.

Precisazioni di Claude, scritte prima della cattura:

*   Il riferimento a 30 è `contrasto-40`, la cattura di pochi minuti prima, non `ombre0`: stasera la gamma si è spostata fino a 0,048 in due ore. Se `contrasto-40` non è completa, nessun verdetto.
*   La media è quella degli otto grigi, come nelle regole sopra. Il colore si confronta alla stessa posa (ADR 0055).
*   "Saturo" riguarda il telefono: tutti gli otto grigi hanno un numero e la posa più breve resta sotto l'80% del fondo scala.

**Previsioni, STIMATE, scritte prima:**

*   **Consigliere:** luce circa **+20%**, resto invariato.
*   **Claude:** resto invariato anche per me, luce un po' meno, circa **+17%**: da 25 a 30 era +21,2% per un passo di 1/5, qui il passo è 1/6.
*   **Che cosa dice in più:** a Contrasto 45 il bianco ha già perso il 2,2% di rosso con meno luce di quella attesa qui. Se a 35 il rosso non cala, il limite è nel segnale (Contrasto) e non nella luce.

**Esito (2026-12-28): 35 va bene secondo la regola, INFO. Scelta dell'autore (2026-12-28): il riferimento resta 30;** 35 è un valore per il giorno. Media della gamma da 2,173 a 2,172; bianco R/G −0,14%, B/G −0,06%; nessun saturo, otto grigi su otto; luce del bianco **+18,1%**; nero / bianco 0,022% in tutte e due, quindi anche il nero sale di circa il 18%. Numeri in `docs/validation/m5b.md`.

**Limiti:** una cattura, nessun ritorno a 30 dopo. Il Colore 21 a Luminosità 35 non si misura: NON VERIFICATO.

Script: `tools/v0/prove_finali.py luminosita`. Passi: `tools/v0/README.md`, sezione 20.
