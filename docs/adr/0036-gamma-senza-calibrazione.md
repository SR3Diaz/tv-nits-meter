# ADR 0036 — Gamma SDR senza calibrazione: contro cosa si controlla il riempimento

*   **Stato:** accettato (autore, 2026-12-22) per il codice. **La release resta bloccata** finché la prova sulla LG (ADR 0032, T5 e T6) non dice che il controllo vede un telefono storto
*   **Data:** 2026-12-22
*   **Fonte:** `docs/proposta-piu-tv.md`, sezione 2; ADR 0013, 0024, 0027, 0028, 0032, 0034

## Contesto

La prima release misura solo la gamma SDR, senza la calibrazione HDR (ADR 0032 e 0034). Finora `core` rispondeva `CALIBRAZIONE_ASSENTE`. L'ADR 0032 metteva la scrittura del codice dopo la LG; l'autore ha deciso di scriverlo prima, perché le prove si fanno tutte in un giorno solo. Le condizioni per uscire non cambiano.

## Decisione

Senza una calibrazione buona, il video 12 si misura così:

1.  **Riempimento:** ogni bianco si confronta con lo **schermo uniforme** degli 8 secondi iniziali del video, con lo stesso limite di oggi (`FILL_MAX`, 3%). Cambia il riferimento, non la soglia.
2.  **Se lo schermo uniforme non è leggibile** (saturo, troppo scuro, parametri cambiati) non esce nessun numero, con quel motivo: senza riferimento il controllo non esisterebbe.
3.  **Parametri della camera:** quelli del primo frame della stessa cattura, come fa già la calibrazione.
4.  **Soglia "acceso" del preambolo:** la stima nominale, come fa già la calibrazione.
5.  **Niente nits e niente avviso sullo spettro,** che riguarda solo i nits.

Con una calibrazione della sessione resta tutto come nell'ADR 0027: il codice c'è ancora, ma la prima release non lo usa.

## Cosa sappiamo (MISURATO, 21 catture vere del video 12, telefono centrato)

*   `core` senza calibrazione dà gli stessi numeri degli script: rapporti entro lo 0,01%, gamme entro 0,001. Per Gioco 13 / 38 la gamma media è 2,173.
*   Il bianco peggiore è tra 0,9% e **2,6%** dallo schermo uniforme. Passano tutte, ma il margine è stretto.

## Cosa NON sappiamo

*   **Se il controllo vede un telefono storto: NON VERIFICATO.** Servono la cattura `storta` sulla LG (T6) e quella in più sul QN90A, che non la sostituisce.
*   Se un'altra TV, con lo schermo meno uniforme, supera il 3% anche con il telefono messo bene: NON VERIFICATO (T5).
*   La soglia "acceso" su altri telefoni: NON VERIFICATO.

## Come si rifà il confronto

`python tools/v0/attesi_core.py out`, poi `gradlew :core:realCaptures`. Solo sul PC dell'autore: le catture non sono nel repository. Una sola, Gioco 13 / 38, è nei test (`core/src/test/resources/gamma-gioco-c13-l38`), ridotta alle colonne che servono e con il tempo che parte da zero.

## Alternative

*   **I bianchi tra loro:** non basta. Se il telefono è storto lo sono tutti allo stesso modo.
*   **Nessun controllo:** respinta, un telefono fuori dalla finestra darebbe una gamma sbagliata con `OK`.
