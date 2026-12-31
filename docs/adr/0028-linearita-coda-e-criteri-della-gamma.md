# ADR 0028 — Gamma: linearità su ogni coppia, patch nera obbligatoria, criteri B per il video 12

*   **Stato:** accettato
*   **Data:** 2026-12-19
*   **Decisione dell'autore**, dopo la revisione del passo 3 della M5b
*   **Fonte:** revisione del codice del passo 3; catture del passo 2b (`docs/validation/m5b.md`); ADR 0015, 0024, 0026, 0027

## Contesto

1.  **Linearità.** L'ADR 0024 chiede un controllo riuscito per ogni coppia di tempi vicini, in una patch qualunque della cattura. Dentro la singola patch A1 era la mediana di tutte le coppie insieme: con tre tempi validi, una coppia giusta poteva nasconderne una fuori dal 2%. Errore STIMATO: 0,02–0,03 di gamma. Nelle 16 catture vere del video 12 non è mai successo (massimo 0,80%, MISURATO).
2.  **Salto del lettore di 13 s.** Se manca esattamente un bianco e un grigio, i grigi dopo scalano di un posto: durate e ordine dei livelli tornano lo stesso. L'ADR 0027 lo accettava come limite.
3.  **Criteri.** B1, B2, B3 e B5 erano scritti per il video 4, sostituito dal 12 (ADR 0026).

## Decisione

Solo per il video della gamma:

1.  **Ogni coppia di tempi validi vicini di una patch deve stare entro il 2%** (`LINEARITY_TOL`, invariata). Se una è fuori, la patch prende `NON_LINEARE`. Vale per i grigi e per i bianchi; un bianco scartato non fa da riferimento. La regola della catena dell'ADR 0024 resta.
2.  **Senza la patch nera finale non c'è nessun numero.** Se la patch nera non è riconosciuta, tutta la cattura prende `SINCRONIA_PERSA`: né grigi, né media, né bianco. L'ultimo bianco invece può mancare: viene dopo l'ultimo grigio e la patch nera.
3.  **Criteri B1, B2, B3 e B5 riscritti per il video 12** nel design (`docs/design-m5b.md`, "Criteri"). Sono riscritti **dopo** aver visto i dati del passo 2b (ADR 0015); le soglie non cambiano:
    *   B1: al passo 2b lo scarto massimo era 0,37%, la soglia resta 2%;
    *   B3: solo con il local dimming Basso, perché lo sfondo del video 12 cambia il bianco (contro il video 4: +1,3% con Basso, +22% con Alto, MISURATI). Se non passa resta FAIL: la ripetizione con il video 4 serve solo a capire la causa;
    *   B5: con gamma 2,4 e 160 nits il grigio al 20% vale circa 3,4 nits, sotto il limite di circa 4 (STIMATI), quindi può restare senza numero.
4.  **Coda ripetuta.** Se tutte le patch sono abbinate ma dopo l'ultimo bianco arrivano ancora una patch da 8 s e una da 5 s, e quella da 5 s ha il livello dell'ultimo bianco (entro `EDGE_MIN_CHANGE`, 10%, invariata), il lettore è tornato indietro: tutta la cattura prende `SINCRONIA_PERSA`. Il livello si controlla perché un menu del lettore dopo la fine non deve far perdere una cattura buona.

## Conseguenze

*   **Verifica del punto 2** su tracce finte, con il salto in ogni decimo di secondo del video: saltando in avanti 13 o 26 s prima dell'ultimo bianco nessun grigio ha un numero. Dopo, il salto non toglie nessun grigio e i numeri sono giusti.
*   **Verifica del punto 4** su tracce finte con un rumore dello 0,2%, ogni quarto di secondo: con −13 e −26 s nessun numero sbagliato (prima della regola, con −13 s, 107 punti su 468). Con un menu del lettore dopo la fine, anche con le stesse durate di 8 e 5 s, la cattura resta buona; così se il video ricomincia.
*   **Limiti che restano sui salti.** Decisione dell'autore: niente altre regole.
    *   Se la cattura finisce prima dell'ultimo bianco ripetuto, il punto 4 non lo vede. La cattura si ferma circa 20 s dopo l'ultimo bianco: con un salto di −13 s succede se il video parte più di circa 7 s dopo la cattura, o se la persona preme Stop prima.
    *   Una schermata dopo la fine con le stesse due durate e lo stesso livello del bianco, entro il 10%, fa perdere una cattura buona.
    *   Salti diversi da quelli provati (+10, +13, +26, +60, −10, −13, −26 e −30 s) e più salti nella stessa cattura sono NON VERIFICATI.
*   Una cattura interrotta, o che perde la sincronia verso la fine, non tiene più i grigi letti prima: si rifà.
*   Un errore di linearità tra il tempo più corto e il più lungo può ancora arrivare a circa il 4%, se le due coppie sbagliano tutte e due quasi del 2% nello stesso verso.

## Alternative

*   **Lasciare il limite del salto e avvisare:** respinta, un numero sbagliato avrebbe `OK`.
*   **La regola della coppia anche per calibrazione e finestre:** non in questa decisione; l'ADR 0012 resta com'è.
