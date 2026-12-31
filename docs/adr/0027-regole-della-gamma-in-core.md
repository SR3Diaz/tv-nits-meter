# ADR 0027 — Gamma: riempimento controllato sui bianchi, frame contati nella parte utile

*   **Stato:** accettato
*   **Data:** 2026-12-19
*   **Decisione dell'autore**, prima di scrivere il codice del passo 3 della M5b
*   **Fonte:** catture del passo 2b (`docs/validation/m5b.md`); ADR 0012, 0013, 0024, 0025, 0026

## Contesto

Due regole nate per le finestre del video di misura non funzionano con il video 12.

**Riempimento (ADR 0013, 3%).** L'ADR 0026 dice che il riempimento relativo vale anche per il video 12. Nelle catture del passo 2b non è così. La tabella dà lo scarto massimo della forma dei quadranti tra ogni grigio e il primo bianco della stessa cattura (MISURATO; in quelle catture manca la calibrazione, quindi il confronto con la patch a 203 è NON VERIFICATO):

| | Grigio al 20% | Grigio al 30% | Bianchi tra loro |
|---|---|---|---|
| Gioco, local dimming Basso (12 catture) | 4,0–5,0% | 1,9–2,7% | al massimo 0,31% |
| Gioco, local dimming Alto (1 cattura) | 2,6% | 0,5% | 0,07% |
| Film, local dimming Basso (1 cattura) | 5,3% | 3,4% | 0,08% |

La finestra e il telefono sono gli stessi per bianchi e grigi. **La causa dello scarto del 4–5,3% sul grigio al 20% è NON VERIFICATA:** la luce che arriva dallo sfondo, misurata sulla patch nera, vale solo circa lo 0,7% di quel grigio. Con la regola del 3% il grigio al 20% non avrebbe mai un numero con il local dimming Basso.

**POCHI_FRAME (10 frame validi nei primi 3 s).** È nata per il picco, che nella gamma non c'è. Un grigio scuro ha un solo gradino valido su tre (ADR 0024): in Film il grigio al 30% ha 9 frame nei primi 3 s, in Gioco con Basso il grigio al 20% ne ha da 10 a 12. A impostazioni uguali il numero ci sarebbe una volta sì e una no.

## Decisione

Solo per il video della gamma (sequenze con `surround`):

1.  **Il riempimento si controlla sui bianchi**, con la soglia di oggi (`FILL_MAX`, 3%, rispetto alla patch a 203 della calibrazione). Un bianco `NON_RIEMPITA` non ha numero e non fa da riferimento ai grigi vicini. Sui grigi la forma dei quadranti non toglie il numero.
2.  **POCHI_FRAME conta i frame che entrano nella media:** almeno 10 (`GAMMA_MIN_FRAMES`) frame utilizzabili dei gradini pieni, dal secondo 1 alla fine della patch. Vale per bianchi e grigi.
3.  **Le altre sequenze non cambiano:** calibrazione, misura e curva PQ restano con il riempimento su ogni finestra e con i 10 frame nei primi 3 s.

Precisazioni all'ADR 0025 (CSV alla versione 3), che non cambiano le colonne decise:

4.  L'intestazione porta anche `gammaMean`, `whiteNitsEst` e `whiteSpread`: gamma media (MISURATA), bianco (STIMATO) e stabilità dei bianchi (MISURATA). Senza, la UI dovrebbe ricalcolarli.
5.  Nella riga della patch nera `ratio_white` è STIMATO, fuori dalla zona valida (ADR 0026), anche se il motivo è `SEGNALE_BASSO`. In quella dei bianchi è il rapporto con la media dei bianchi.

Precisazione all'ADR 0026, aggiunta dopo la revisione del codice (doubt-driven-development); toglie solo numeri, senza soglie nuove:

6.  **Livelli plausibili.** Se un bianco non è più luminoso di ogni grigio, o se i grigi non scendono con il codice, tutta la cattura prende `SINCRONIA_PERSA`. Le durate da sole non bastano: su una traccia finta un salto del lettore di 60 s dava al grigio al 90% una gamma di −3,17 con OK.

Dall'ADR 0026 segue anche che `core` calcola la gamma **solo per il video 12**. Il video 4 aveva bisogno della soglia di 1 nit, tolta: resta leggibile con `tools/v0/m5b_passo2.py`.

## Conseguenze

*   **Limite del punto 1.** Uno sfondo più luminoso che entra nella zona di misura pesa più su un grigio scuro che su un bianco: col grigio al 20% lo sfondo è circa 7 volte più luminoso della finestra. Una mira un po' storta può quindi passare il controllo sui bianchi e alzare i grigi scuri.
*   La patch nera lo mostra: misura la luce che arriva nella zona con lo stesso sfondo. Al passo 2b era lo 0,023% del bianco con Basso, cioè circa lo 0,7% del grigio al 20% (che vale il 3,5% del bianco). Resta INFO e non si sottrae (ADR 0026). Un limite oltre cui scartare si decide con un altro ADR, con dati presi apposta fuori centro.
*   L'avviso "fuori centro" durante la cattura (`Capture.offCenter`) usa la regola del 3% su ogni frame: nel passo 4 l'app non deve usarlo per la gamma.

*   **Limiti che restano dopo il punto 6**, trovati dalla revisione e accettati perché dipendono da soglie già decise:
    *   se manca o si ripete esattamente una coppia bianco e grigio (13 s), i grigi dopo scalano di un posto: durate e ordine dei livelli tornano lo stesso. **Chiuso dall'ADR 0028**, con i limiti scritti lì;
    *   un cambio di luce sotto il 10% dentro una patch non è un fronte ed entra nella media: con +9,9% per 3 s la gamma del grigio al 90% passa da 2,20 a 1,80 (traccia finta);
    *   un bianco oltre l'80% anche a 8,33 ms dà `SINCRONIA_PERSA` e non `SATURO`; sopra circa 700–900 nits il preambolo può leggersi male (`VIDEO_NON_VALIDO`). Nessun numero sbagliato in tutti e due i casi.

## Alternative

*   **3% anche sui grigi:** respinta, toglie il grigio al 20% con le impostazioni dell'autore.
*   **Soglia più larga per i grigi (per esempio 6%):** respinta, sarebbe scelta dopo aver visto i dati e senza una prova fuori centro.
*   **10 frame nei primi 3 s anche per la gamma:** respinta, vedi Contesto.
