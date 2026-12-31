# ADR 0024 — Scala lenta, gradino singolo e soglia di acceso per il video della gamma

*   **Stato:** accettato
*   **Data:** 2026-12-17
*   **Decisione dell'autore**, con l'approvazione del progetto della M5b
*   **Fonte:** `docs/design-m5b.md`, sezioni 2–4; `docs/validation/m5.md` (giorno 2: frame della patch a 203 e confronto Film/Filmmaker); ADR 0011, 0012, 0016, 0020

## Contesto

Il video della gamma SDR mostra grigi dal 90% al 20% alternati al bianco. Con un bianco di circa 200 nits il grigio al 20% vale circa 4–6 nits (gamma 2,2–2,4). La scala di misura di oggi copre circa 36–3840 nits (design, sezione 4), quindi i grigi sotto il 40–50% ne restano fuori. I suoi tempi brevi (0,1–2 ms) sono quelli che in Filmmaker hanno dato sfarfallio (CV 35% a 2,2 ms, `m5.md`). La frequenza PWM del Game mode non è nota.

Due vincoli ulteriori:
*   un gradino lungo oltre circa 143 ms rende illeggibile il preambolo: impulsi da 0,4 e 0,8 s, ritmo già sceso a 11,6 frame al secondo con 143 ms (ADR 0016);
*   la soglia di acceso di oggi, circa 10 nits, spegnerebbe i grigi scuri e farebbe perdere la sincronia.

## Decisione

Solo per il video della gamma (ID 4):

1.  **Scala lenta fissa:** tre gradini, 8,33, 33,3 e 133,3 ms (1, 4 e 16 periodi di 1/120 s), ISO minimo, non centrati su k. Costante `GAMMA_STEPS_S` in `Thresholds.kt`.
    *   Copertura sul Find X9, STIMATA dai frame del giorno 2 della M5: grigio più scuro misurabile circa 2,8 nits (133 ms al 3%), bianco più luminoso circa 1170 nits (8,33 ms all'80%).
    *   L'app la calcola con la k della sessione e la mostra prima del Play.
2.  **Gradino singolo:** una patch ha un numero con almeno 1 gradino valido (`GAMMA_MIN_VALID_STEPS` = 1, invece di `MIN_VALID_STEPS` = 2).
    *   Il rapporto grigio/bianco attraversa i gradini, da quello del bianco a quello del grigio.
    *   Ogni coppia di gradini vicini attraversata deve avere almeno un controllo di linearità OK (A1, entro il 2%) nella stessa cattura, su una patch con 2 gradini validi. Altrimenti il grigio prende `NON_LINEARE`. *(ADR 0028: in più, dentro ogni patch ogni coppia deve stare entro il 2%.)*
3.  **Soglia di acceso: 1 nit** (`GAMMA_ON_NITS`, STIMATO con la k della sessione), passata a `Segmenter.segment` come `onS`.
4.  **Tutte e tre le costanti sono provvisorie.** Si confermano con la prova del passo 2 del progetto, fatta con l'app di cattura della v0 prima del codice dell'app. Si va avanti se, con il bianco della TV vicino sia a 200 nits (gamma 2,2) sia a 160 nits (gamma 2,4):
    *   il nero tra le patch sta sotto 0,5 nits;
    *   il CV per gradino resta sotto il 3%;
    *   il grigio al 20% supera il 3% del fondo scala sul gradino da 133 ms.

    Un valore diverso dopo la prova si decide con un altro ADR.

## Conseguenze

*   I rapporti della gamma restano MISURATI: la linearità tra i gradini usati si controlla dentro ogni cattura, non si suppone. Il controllo esterno è B3 del progetto: il bianco della gamma contro la finestra al 10% del video 3, nella stessa sessione, entro il 3%.
*   I tempi multipli di 1/120 s annullano lo sfarfallio di un PWM a 120, 240, 480 o 960 Hz. Per altre frequenze lo dice il CV, misurato e mostrato come oggi.
*   Il grigio al 10% resta fuori dal video. Con un bianco sotto circa 100 nits e gamma 2,4 anche il grigio al 20% può perdersi; l'ordine dal chiaro allo scuro limita il danno a lui e all'ultimo bianco.
*   Un nero sopra 1 nit (livello del nero HDMI sbagliato) fa perdere la sincronia su tutto il video. Il "Cosa fare" di `SINCRONIA_PERSA` per la gamma nomina il livello del nero HDMI.
*   Le regole delle altre sequenze non cambiano: calibrazione e misura restano con 4 gradini ×4, 2 gradini validi e la soglia di oggi.
*   Doubt-driven-development su gamma, gradino singolo e soglia di acceso (misura e sfarfallio).

## Alternative

Nel progetto, sezione "Alternative considerate":
*   **A**, scala di misura di oggi: respinta;
*   **B**, 4 gradini fino a 533 ms con 2 gradini validi: respinta per il preambolo e le durate;
*   **C**, ISO più alto: respinta per l'ADR 0002;
*   **D**, due passaggi: respinta, il giro di regolazione deve essere uno.
