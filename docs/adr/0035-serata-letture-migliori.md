# ADR 0035 — Perché la gamma cambia dentro la zona di misura: la serata "letture migliori"

*   **Stato:** regola scritta il 2026-12-22, **prima di ogni cattura**. La serata parte solo con il via dell'autore
*   **Data:** 2026-12-22
*   **Fonte:** richiesta dell'autore; seconda revisione del 2026-12-22, sezioni 2 e 4.4; `docs/validation/m5b.md`, "Quanto è solida la gamma"

## La domanda

In Gioco SDR la gamma media è 2,206 in un quadrante della zona e 2,139 in un altro (MISURATO). Perché?

**La grandezza che si guarda** è la *differenza tra le due metà*: gamma media dei due quadranti in alto meno quella dei due in basso, nel verso del sensore. Sinistra contro destra si calcola allo stesso modo, ma finora è piccola (al massimo 0,016).

## Cosa dicono già le catture che abbiamo (MISURATO)

| Confronto | Differenza tra le metà | Cosa vuol dire |
|---|---|---|
| Video 4, stesse impostazioni annotate, telefono **rimontato** | 0,049 → 0,021 (la gamma media resta 2,46) | dipende da come è messo il telefono |
| Video 12 a 13 / 38, telefono **rimontato** | 0,037 → 0,058 | come sopra |
| Video 12 due volte, telefono fermo | uguale entro 0,001 | non è rumore |
| Video 12, telefono fermo, local dimming Basso → Alto | 0,033 → 0,018 | c'entra anche la TV |
| Video 4, telefono fermo, Basso → Alto | 0,021 → 0,000 | **il telefono da solo non basta a crearla** |

**Ipotesi principale (NON VERIFICATA):** il pannello LCD cambia gamma con l'angolo da cui lo si guarda. Se il telefono è un po' storto, una metà della zona guarda lo schermo più di traverso dell'altra. Con Alto la retroilluminazione fa più lavoro e il pannello meno, quindi l'effetto cala.

**La distanza non cambia gli angoli.** La zona è una parte fissa del sensore: vede sempre gli stessi angoli, circa ±9° per ±16° (STIMATO: focale di 6,06 mm letta nei DNG, passo dei pixel non misurato). Da più lontano vede solo un pezzo di schermo più grande. Per questo la cattura da lontano distingue le due cause.

## Le catture

Video 12 da Xbox con VLC, Gioco SDR con i valori dell'ADR 0034, stanza buia. **Tra una cattura e l'altra si tocca solo il telefono.** Sei catture:

| Cartella | Telefono | A cosa serve |
|---|---|---|
| `normale-1` | come sempre, 2 cm, parallelo | partenza |
| `rimontato` | tolto e rimesso uguale | quanto cambia solo perché lo si rimonta |
| `ruotato` | girato di 180 gradi | la differenza segue il telefono o lo schermo? |
| `inclinato` | un bordo lungo 10 mm più vicino dell'altro, circa 8° (STIMATO) | l'inclinazione conta? |
| `lontano` | parallelo, a 5 cm | il punto dello schermo conta? |
| `normale-2` | di nuovo come `normale-1` | la TV è cambiata durante la serata? |

`inclinato` è l'aggiunta alla proposta dell'autore: senza, nessuna delle altre prova l'inclinazione direttamente.

## Come si decide

Lo fa `tools/v0/letture_migliori.py`, con i test.

1.  **Quando un cambio conta.** Quando supera il più grande tra 0,02 (il limite di C1, invariato) e quanto la differenza cambia tra i tre montaggi normali.
2.  **TV ferma:** le gamma medie dei tre montaggi normali stanno entro 0,02. Se no, la risposta è "non si capisce".
3.  **INCLINATO conta** se la differenza si sposta oltre quel limite, in un verso o nell'altro.
4.  **LONTANO cresce** se la differenza aumenta oltre quel limite, nello stesso verso. Se contasse il punto dello schermo dovrebbe diventare circa 2,5 volte (STIMATO, 5 cm contro 2). Se quella crescita attesa sta già sotto il limite, o se la differenza invece cala, la prova non decide.

| `inclinato` | `lontano` | Risposta |
|---|---|---|
| conta | non cresce | **INCLINAZIONE** del telefono |
| non conta | cresce | **SCHERMO**: local dimming o pannello non uniforme |
| conta | cresce | **TUTTE E DUE** |
| ogni altro caso, o TV cambiata | | **NON SI CAPISCE** |

**`ruotato` non cambia la risposta.** Dice dove sta l'inclinazione: se la differenza resta uguale nel verso del sensore viene dal telefono nella pinza, se si ribalta viene dal treppiede o dallo schermo.

**INFO, senza esito:** quanto si sposta la gamma media in ogni montaggio, nero / bianco, assestamento.

## Cosa si fa dopo

*   **INCLINAZIONE:** istruzioni per mettere il telefono parallelo, e la gamma dei quadranti mostrata nell'app come INFO.
*   **SCHERMO:** si scrive che la gamma vale per quel punto dello schermo.
*   **NON SI CAPISCE:** resta ± 0,04 e si va avanti. Niente catture in più quella sera.

In nessun caso cambiano le soglie: servirebbe un altro ADR.

## Cosa non dirà

*   **Local dimming e pannello non uniforme non si separano.** Lo spegnimento del local dimming non è tra le prove, e Basso contro Alto è già misurato.
*   **Quale quadrante è quello giusto:** serve uno strumento.
*   **Se il telefono era davvero inclinato di 10 mm:** lo dice il righello, non lo script. Si annotano le distanze dei due bordi.
*   Vale per questa TV e questo telefono.

## Alternative

*   **Solo le cinque prove proposte:** respinta, manca un'inclinazione voluta.
*   **Inclinare nei due versi:** più chiaro, ma sarebbe la settima cattura.
*   **Rifare Basso contro Alto:** già misurato con il telefono fermo.
