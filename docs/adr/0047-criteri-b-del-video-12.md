# ADR 0047 — B1, B2 e B5 del video 12 chiusi con le catture del 23 dicembre

*   **Stato:** accettato (autore, 2026-12-23)
*   **Data:** 2026-12-23
*   **Riguarda:** ADR 0028 e 0032, `docs/design-m5b.md` ("Criteri")

## Decisione

B1, B2 e la parte di B5 sul video 12 si giudicano con catture già fatte sul QN90A in Gioco, non con la LG. **Le catture sono state scelte dopo averle viste. Le soglie non cambiano.**

| Criterio | Catture (in `out/`, fuori da git) | Esito |
|---|---|---|
| B1 | `app-qn90a/gioco-c40` e `h264/hevc` | **PASS:** 0,14%, limite 2% |
| B2 | `calibrazione-sdr/gamma-ombre0` e `gamma-bt-1` | **PASS:** 13,98%, deve superare 0,29% (il doppio di B1) |
| B5, solo video 12 | le stesse quattro | **PASS:** riconosciuto, 8 grigi su 8 |

Numeri grigio per grigio in `docs/validation/m5b.md`.

## Differenze dal criterio scritto

*   **B2 è stata catturata prima di B1**, non dopo: ai minuti 0 e 15, contro 41 e 46.
*   **B1 è a Colore 21, B2 a Colore 20.** Dentro ogni coppia il Colore è lo stesso.
*   **B1 confronta due app:** la prima cattura è dell'app vera, la seconda dell'app della v0.
*   **Tra le due catture di B2** c'è stata quella con ombre −1, poi rimesse a 0. L'ADR 0046 dice "il resto uguale": 40 / 25, R−1 V−1 B0.
*   **Le impostazioni sono dichiarate dall'autore**, senza foto dei menu.
*   **Le condizioni di B5 in nits non si verificano:** la prima release non mostra nits (ADR 0034).

## Conseguenze

Vale per una TV, una modalità e un telefono. La cattura `comando` sulla LG resta, come prova in più.
