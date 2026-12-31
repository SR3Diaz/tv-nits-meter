# ADR 0043 — Video di prova con i grigi al 10% e al 5%: solo laboratorio

*   **Stato:** accettato (autore, 2026-12-22)
*   **Data:** 2026-12-22

## Contesto

Con la posa più lunga dell'app (133 ms) il grigio al 10% arriva allo 0,8–1,6% del fondo scala: sotto la zona valida del 3%, quindi illeggibile. Con 0,53 s arriva al 3,3–6,4% (STIMATO dalle catture vere): leggibile, in Film di poco. Il 5% arriva allo 0,6–1,4%: resta illeggibile.

## Decisione

1.  **Fuori dall'app.** Video `0-grigi-scuri-sdr.mp4`, ID 0, manifest `tools/v0/grigi-scuri.json`, letto solo da `tools/v0/grigi_scuri.py`. Grigi 40%, 20%, 10%, 5% e nero, 16 s l'uno, tra bianchi da 10 s, con lo stesso sfondo del video 12.
2.  **Quattro pose:** 8,3 / 33 / 133 / 533 ms. Il 40% e il 20% ci sono per collegare le pose vicine e controllare la linearità.
3.  **Un solo impulso d'inizio**, lungo 5 s: con pose da 533 ms gli impulsi del preambolo non si leggono. Il video si riconosce dalle durate.
4.  **Tutto INFO.** Il 10% ha una gamma se arriva alla zona valida. Il 5% ha solo il rapporto, STIMATO, **mai una gamma**.
5.  Accanto a ogni grigio c'è quanta della sua luce si vede anche con lo schermo nero. Non si sottrae (ADR 0026).
6.  Nessuna soglia nuova. La scala dell'app non cambia: se i dati mostrano che serve il 10%, si decide con un altro ADR.

Prova sul PC con una TV finta: con un nero allo 0,05% del bianco, il 10% sembra più chiaro del 7,8% e il 5% del 36% anche se la TV segue 2,2 esatto. È il motivo per cui il 5% non può avere un giudizio.

## Se manca il tempo

È la prima cosa che si salta nella giornata alla TV.
