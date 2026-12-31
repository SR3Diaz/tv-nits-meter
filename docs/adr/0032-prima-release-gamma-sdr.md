# ADR 0032 — Prima release sulla gamma SDR senza calibrazione, e prova sulla LG

*   **Stato:** accettato (autore, 2026-12-20) per le decisioni della sezione 1. La regola di T4 (sezione 3) è scritta qui, prima delle catture, e vale dal via dell'autore alla prova
*   **Data:** 2026-12-20
*   **Aggiornato dall'ADR 0034 (2026-12-22):** la prima release non mostra nits, quindi la sezione 2 non si usa; l'ordine delle serate è cambiato, la LG viene più tardi. La prova della sezione 3 resta com'è
*   **Aggiornato dall'ADR 0036 (2026-12-22):** il codice della gamma senza calibrazione si scrive prima della prova sulla LG, non dopo. T0–T6 restano obbligatorie prima della release
*   **Aggiornato dall'ADR 0057 (2026-12-29):** sulla LG tutto dalla chiavetta USB con l'H.264, senza Xbox. T0–T6 e le soglie restano come qui
*   **Fonte:** `docs/proposta-piu-tv.md`, approvata con modifiche; ADR 0023 (punto 4), 0024, 0026, 0027, 0028

## 1. Decisioni dell'autore

1.  **La prima release è centrata sulla gamma SDR senza calibrazione HDR.** Senza calibrazione non esce nessun numero in nits, nemmeno STIMATO.
2.  **I nits HDR escono solo come sperimentali** (sezione 2). Se non si può fare in modo chiaro, restano fuori dalla prima release.
3.  **Regolazione guidata dopo la release,** con tre soli esiti: migliorato, peggiorato, non si distingue. L'app non dice quale comando girare.
4.  **Dopo la release anche le prove R1–R8 e la Curva PQ.** Prima restano B1, B2 e la parte di B5 sul video 12. Questo rimanda la risposta a QB3 (video 7–11 nella release), B3 e B4, e i video 5–11.
5.  **Seconda TV: una vecchia LG solo SDR,** con la stessa Xbox e VLC via HDMI. Il modello lo dà l'autore.
6.  **Ordine delle serate:** LG, ricontrollo SDR del QN90A (ADR 0033), Gioco HDR (ADR 0031).

## 2. Nits sperimentali: quando è abbastanza chiaro

Ogni numero in nits porta **accanto, nella stessa riga**, la frase "sperimentale, provato solo sul QN90A in Film".

*   **App:** in risultati, tabelle, grafici e testo copiato. Nella stessa schermata, senza scorrere: "Se la TV sfarfalla a 120 Hz il numero può essere sbagliato senza che l'app se ne accorga."
*   **CSV:** una colonna con la frase su ogni riga che ha un numero in nits, e il limite dei 120 Hz nell'intestazione.
*   **Controllo:** screenshot di ogni schermata con nits, in italiano e in inglese, visti dall'autore. Se in una sola la frase non ci sta, i nits restano fuori.

Perché il limite: il Find X9 ripete i tempi della misura ogni 31,998 periodi di 120 Hz (MISURATO), quindi ogni tempo cade sempre nello stesso punto dello sfarfallio e il CV resta basso.

## 3. Prova sulla LG

Video 12 da Xbox con VLC, app di cattura della v0, script `tools/v0/seconda_tv.py`. Passi e tempi in `tools/v0/README.md`, sezione 9. I limiti esistevano già (C1, B1, B2, ADR 0011–0013).

| ID | Cattura | Passa se |
|---|---|---|
| T0 | tutte | tutte le patch riconosciute, senza SINCRONIA_PERSA |
| T1 | `oggi-1` e `oggi-2`, niente cambiato | gamma media entro 0,02 e ogni grigio entro il 2% |
| T2 | le stesse due | CV entro il 3%, linearità entro il 2%, un numero per i grigi dal 90% al 30% |
| T3 | `comando`: un solo comando cambiato di una posizione | almeno un grigio si sposta più del doppio dello scarto massimo di T1 |
| T4 | `tempi-100` (10, 40, 120 ms) e `arbitro` | regola qui sotto |
| T5 | tutte quelle centrate | ogni bianco entro il 3% dallo schermo uniforme iniziale |
| T6 | `storta`: telefono spostato apposta, per ultima | ogni bianco **oltre** il 3% |
| T7 | non si fa | la LG non ha l'HDR |
| T8 | nessuna cattura in più | INFO, si calcola dopo sugli stessi file |

`oggi-2` si fa dopo `tempi-100` e `arbitro`: così T1 controlla anche che la TV non sia cambiata nel frattempo.

**T4, quale scala è giusta.** Che due scale siano diverse non dice quale sbaglia. Decide l'arbitro: una cattura letta **solo a 50 e 100 ms**, che coprono periodi interi sia a 100 sia a 120 Hz. "Uguali" vuol dire gamma media entro 0,02 (C1), sugli stessi grigi.

| Oggi e 10/40/120 | L'arbitro è uguale a | Esito |
|---|---|---|
| uguali | tutte e due | PASS: i tempi non contano, resta la scala di oggi |
| diverse | solo a oggi | giusta la scala di oggi: **la seconda scala non entra** |
| diverse | solo a 10/40/120 | giusta la seconda: entra prima della release |
| ogni altro caso | | NON DECISO: ci si ferma, decide l'autore |

*   **L'arbitro deve essere affidabile:** CV entro il 3% e linearità tra 50 e 100 ms entro il 2%. Se no lo sfarfallio non è a 100 o 120 Hz, e T4 resta NON DECISO.
*   **L'arbitro si cattura sempre,** non solo se le scale sono diverse: costa circa 4 minuti e dopo aver smontato il telefono non si può più fare.
*   **La cattura contiene anche 8,33 ms,** che non entrano nei conti di T4. Servono a riconoscere le patch se il bianco satura a 50 ms.
*   **Bianco a 50 ms:** lo script lo calcola dalla prima cattura, dai tempi che non saturano. Se supera l'80% del fondo scala, tutte le catture si confrontano rispetto al **grigio più chiaro leggibile in tutte**, con lo stesso limite e almeno 4 grigi. La retroilluminazione non si abbassa per questo: può cambiare lo sfarfallio. Sul QN90A il bianco arriverebbe giusto all'80% (MISURATO su una cattura del passo 2b).
*   **Se T1 non passa,** T3 e T4 non si giudicano.

**Come si legge:**

*   T0, T1, T2, T3, T5 e T6 passano e T4 è deciso: si scrive il codice della gamma senza calibrazione, con un ADR per il riferimento del riempimento.
*   T5 o T6 non passano: la gamma senza calibrazione non esce finché non c'è un controllo che funziona.
*   T0, T1, T2 o T3 non passano, o T4 è NON DECISO: ci si ferma e decide l'autore. Le soglie non si cambiano dopo aver visto i dati (ADR 0015).

## Cosa non dirà

*   **Gli OLED restano NON VERIFICATI.** La LG è un LCD: niente calo di luce a ogni aggiornamento, niente limitatore.
*   **Dice poco sulle TV a 100 Hz.** Se l'Xbox manda 60 Hz, è probabile che la LG sfarfalli a multipli di 60 (ipotesi NON VERIFICATA). Un PASS di T4 non promuove la scala per 100 Hz.
*   **Cambia solo la TV:** telefono, console e lettore sono gli stessi. Resta un telefono solo.
*   **T6 vede un errore grande,** metà zona fuori dalla finestra. Un telefono storto di poco resta NON VERIFICATO.
*   **La gamma assoluta della LG ha un'incertezza in più:** se l'Xbox esce a 8 bit, i codici del video 12 si arrotondano e la gamma di un grigio può spostarsi fino a 0,016 (STIMATO). L'errore è uguale in tutte le catture, quindi T1–T6 non cambiano.

## Alternative

*   **Far entrare la seconda scala ogni volta che le due sono diverse** (proposta iniziale): respinta. A 120 Hz quella sbagliata è proprio 10/40/120.
*   **Decidere con il CV:** non basta. Se il ritmo del telefono coincide con lo sfarfallio, il CV resta basso anche con il tempo sbagliato.
*   **Abbassare la retroilluminazione** perché il bianco non saturi: respinta dall'autore, può cambiare lo sfarfallio.
