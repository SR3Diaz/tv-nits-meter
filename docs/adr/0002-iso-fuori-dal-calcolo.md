# ADR 0002 — L'ISO nominale non entra nel calcolo dei nits

*   **Stato:** accettato
*   **Data:** 2026-12-08
*   **Fonte:** `docs/design.md`, sezioni 2, 4 e 6; alternativa A

## Contesto

Il segnale di un frame RAW dipende dalla luce, dal tempo di esposizione e dal guadagno del sensore (ISO). L'ISO dichiarato da un telefono differisce da quello reale di 0,3–0,5 EV. Se il guadagno entrasse nella formula, il suo errore entrerebbe nei nits.

## Decisione

*   L'ISO resta fisso al valore minimo di `SENSOR_INFO_SENSITIVITY_RANGE` per tutta la sessione (sul Find X9: 100).
*   Ogni frame con un `SENSOR_SENSITIVITY` riportato diverso viene scartato.
*   La formula è S = media((RAW_G − nero_G) / t), con t il tempo **riportato** in `SENSOR_EXPOSURE_TIME`. Il guadagno non compare.
*   L'equazione di esposizione nominale (ISO 2720, K = 12,5) si usa solo per scegliere i tempi della prima calibrazione (D1), mai per i nits.

## Alternative

*   Normalizzare anche per l'ISO e lasciarlo variare: più margine sulle luci deboli, ma l'errore dell'ISO nominale entrerebbe in ogni rapporto tra frame con ISO diversi.

## Conseguenze

*   Tutta la dinamica si ottiene variando solo il tempo di esposizione (scala di 4 gradini ×4).
*   Un telefono che cambia l'ISO da solo, anche con il controllo manuale, produce frame scartati e `PARAMETRI_CAMBIATI`.
