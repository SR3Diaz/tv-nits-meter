# ADR 0040 — Nero / bianco, luce che si muove e quadranti: solo INFO

*   **Stato:** accettato (autore, 2026-12-22: "senza inventare soglie")
*   **Data:** 2026-12-22

## Decisione

L'app mostra tre numeri sotto il risultato, sempre, con una frase su cosa vogliono dire. Non danno un giudizio e non cambiano la gamma.

1.  **Nero / bianco,** STIMATO: la luce della patch nera divisa per quella del bianco (ADR 0026 e 0027).
2.  **Luce che si muove,** MISURATA: per ogni grigio, media della seconda metà della patch contro la prima, sugli stessi frame della misura. L'app mostra il grigio che cambia di più. Nel CSV ci sono tutti, colonna `settling`.
3.  **Quadranti,** MISURATI: la gamma media in ognuno dei quattro quadranti della zona.

Script e `core` danno gli stessi numeri sulle 21 catture vere.

## Soglie

Nessuna, per ora: abbiamo una TV sola. Si decidono con un altro ADR dopo la LG e la cattura storta, se i dati mostrano da dove la lettura diventa sbagliata.
