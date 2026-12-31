# ADR 0055 — Gioco SDR: sopra Contrasto 40 il bianco cambia colore?

*   **Stato:** accettato (regole dell'autore, 2026-12-28), prima delle catture. **Solo INFO. Esito (2026-12-28): sì, dominante blu-verde** sul bianco pieno a 45 e a 50; Contrasto resta 40
*   **Data:** 2026-12-28
*   **Fonte:** ADR 0046 (Contrasto 40; "sopra 40 altri utenti dicono che il bianco cambia: NON VERIFICATO"), ADR 0053 e 0054 (stessa sera)
*   **Priorità:** ultima prova prima di smontare il telefono. Non blocca la release

**Domanda:** sopra Contrasto 40 il bianco prende una dominante (blu, verde o rosa), e quanta luce si guadagna?

## Impostazioni e ordine

**Fisse:** Gioco SDR, Luminosità 30, Colore 21, Dettaglio ombre 0, BT.1886 −1, guadagno R−1 V−1 B0, local dimming Basso, Caldo2. Video 12, Xbox con VLC. **Cambia solo il Contrasto.** Telefono fermo.

1.  `contrasto-45`
2.  `contrasto-50`
3.  `contrasto-40`, il ritorno

Riferimento: `out/prove-finali/ombre0`, l'ultima cattura a ombre 0 della sera.

## Regole (autore)

*   **Si riporta** per ogni Contrasto: R/G e B/G di ogni grigio e del bianco al 100% rispetto a 40; luce del bianco; rapporto tra 90% e 100%; gamma di ogni grigio; eventuali saturi.
*   **"Dominante":** il bianco o il 90% si sposta di oltre l'**1%** in R/G o B/G rispetto a 40. Si dice anche il verso.
*   **"Bianco schiacciato":** il 90% si avvicina al bianco di oltre **2 punti** rispetto a 40.
*   **Il ritorno vale** se R/G e B/G tornano entro lo **0,5%** e la luce del bianco entro il **2%**. Se no, le due prove non valgono.
*   **È INFO:** Contrasto 40 non cambia senza una decisione dell'autore.

Precisazioni di Claude, scritte prima delle catture:

*   **R/G e B/G si confrontano alla stessa posa,** la più lunga leggibile in tutte e due le catture. Stasera, tra un grigio letto a una posa e uno letto a un'altra, il colore del telefono cambia del 2–3% (MISURATO): con il bianco più luminoso la posa può cambiare e sembrare una dominante.
*   Il ritorno guarda il bianco e tutti gli otto grigi. Tra le tre catture SDR di stasera, a Contrasto 40, R/G e B/G stanno entro lo 0,3% (MISURATO).
*   **Se il 90% si confonde col bianco** la cattura può perdere la sincronia: si scrive "senza numeri", ed è già un'indicazione (ADR 0046).
*   Per il verso: meno rosso con blu fermo è "blu-verde"; meno verde è "rosa".

## Previsioni, STIMATE, scritte prima

*   **Consigliere:** il rosso cala per primo, quindi il bianco va verso il **blu-verde**, soprattutto a 50. Indizio, ricontrollato da Claude: in Gioco HDR, da 1004 nits in su, R/G è del 5–7% più basso che a 203 nits e B/G resta entro lo 0,4% (MISURATO).
*   **Claude, fiducia bassa: nessuna dominante a 45; a 50 non si sa.** In HDR il rosso cala netto solo vicino alla luce massima, circa 50000 DN/s. In SDR il bianco è a circa 24200: anche con il 30% in più resterebbe lontano. Se il limite fosse invece nel segnale e non nella luce, il primo a fermarsi potrebbe essere il **blu**, l'unico senza guadagno abbassato, e il bianco andrebbe verso il giallo.

## Esito (2026-12-28): sopra 40 il bianco pieno va verso il blu-verde

Numeri in `docs/validation/m5b.md`. Ritorno a 40 **PASS** (colore entro 0,13%, luce −0,04%).

*   **45: dominante.** Bianco R/G −2,23%, B/G +0,03%, luce +10,2%. **50: dominante più forte.** R/G −7,18%, B/G +0,37%, luce +21,4%. Verso: blu-verde, meno rosso. Il 90% resta entro lo 0,5% e il bianco non è schiacciato.
*   **Aveva ragione il consigliere.** Claude a 45 si aspettava nessuna dominante: sbagliato.
*   **Il limite sembra nel segnale, non nella luce** (guardato dopo, INFO): a Luminosità 35 il bianco è più luminoso che a Contrasto 45 (28590 contro 26693 DN/s) e il rosso non cala (−0,14%).
*   Contrasto resta **40**.

## Limiti

*   Una cattura per valore. I rapporti tra colori sono quelli del telefono, non coordinate di colore: dicono quanto e in che verso si sposta, non se il bianco è giusto.
*   L'app non li usa. Finestra e sfondo sono quelli del video 12.

Script: `tools/v0/prove_finali.py contrasto`. Passi: `tools/v0/README.md`, sezione 20.
