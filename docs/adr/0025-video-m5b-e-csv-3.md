# ADR 0025 — Video della M5b, metadati di prova e CSV alla versione 3

*   **Stato:** accettato
*   **Data:** 2026-12-17
*   **Decisione dell'autore**, con l'approvazione del progetto della M5b (risposte QB1–QB5)
*   **Fonte:** `docs/design-m5b.md`, sezioni 1, 3, 5, 6; una ricerca sui metadati HDR, non pubblicata; ADR 0019, 0020, 0023

## Contesto

La M5b aggiunge un video SDR per la gamma e una curva PQ a gradini. La ricerca sui metadati HDR chiede la stessa patch con metadati diversi, per capire quale campo usa il QN90A. I video 1–3 sono la base dei confronti della M4 e della M5: l'impronta del manifest sta nell'intestazione di ogni CSV.

## Decisione

1.  **I video 1–3 non cambiano.**
2.  **Video 4, gamma SDR** (`bt709`, senza metadati HDR):
    *   9 bianchi e 8 grigi alternati, dal 90% al 20%, finestre al 10%;
    *   bianchi da 5 s, grigi da 8 s.
3.  **Video 5–11, curva PQ a gradini:**
    *   stessi 12 segmenti per tutti (100–10000 nits, finestre al 10%, durate alternate di 8 e 10,5 s) e stessa durata, controllata da `test_manifest.py`;
    *   cambiano solo i metadati, come nella tabella del progetto: mastering 700, 1000, 4000, 10000 con MaxCLL 402 e MaxFALL 41; 1000 con 10000/10000; 10000 con 10000/10000; mastering assente con 0/0.
4.  **Metadati di prova.** Nei video 5–11 i metadati sono scelti per la prova e non ricavati dal contenuto. `test_metadati_coerenti_con_il_contenuto` resta com'è per i video 1–4. Per i video 5–11 un test controlla che i metadati siano esattamente quelli della tabella del progetto: il controllo cambia riferimento, non si toglie.
5.  **Video 11 senza SEI del mastering, con MaxCLL e MaxFALL a 0.** Se x265 non lo permette (da verificare sulla documentazione al passo 1) o se il QN90A non entra in HDR10, il video 11 esce con un altro ADR.
6.  **Release (QB3):** si pubblicano tutti e 7. Nel README i video 7–11 stanno in una sezione a parte, "prove sui metadati"; per misurare bastano il 5 e il 6.
7.  **Bianco obiettivo iniziale (QB2):** 200 nits con gamma 2,2, 160 con gamma 2,4. Poi l'ultimo usato per ciascuna gamma.
    *   160 non è il bianco di riferimento della stanza buia: per BT.2035 è 100 nits, fonte NON VERIFICATA.
    *   160 è il bianco più basso che, con gamma 2,4, tiene il grigio al 20% dentro la copertura stimata (circa 3,4 nits contro circa 2,8).
    *   Con un bianco più basso, l'avviso prima del Play dice quali grigi resterebbero senza numero.
8.  **CSV alla `schemaVersion` 3:**
    *   colonne nuove `code`, `ratio_white` e `gamma`;
    *   intestazione con `gammaTarget` e `whiteTargetNits`;
    *   **il lettore accetta le versioni 2 e 3**: le colonne mancanti di un file della versione 2 sono vuote. I file della versione 1 restano non leggibili (ADR 0019).
9.  **Dispersione e `cWarnings`** leggono solo i CSV dei video 2 e 3. La patch a 203 della curva PQ non diventa c.
10. **R7 diventa "Game HDR acceso e spento"** (QB4: il QN90A ha Game HDR, che non è un vero HGIG, e non ha "HDR Tone Mapping"). "Acceso" non vuol dire HGIG, e la regola di lettura non ne trae un comportamento HGIG.

## Conseguenze

*   Gli ID 4–11 occupano 8 dei 15 valori del preambolo; ne restano 4 (12–15).
*   I CSV della M4 e della M5 restano confrontabili tra loro e con quelli nuovi dei video 2 e 3.
*   La M6 genera e pubblica 11 video invece di 3; la generazione in CI resta solo a mano o alle release.
*   La lista di controllo Samsung del design chiede ancora "HDR Tone Mapping": si corregge più avanti (ADR 0023, punto 5), non qui.

## Alternative

*   **Patch nuove dentro il video 2:** respinta, cambierebbe l'impronta del manifest e il confronto con la M4 e la M5 (alternativa G del progetto).
*   **Una curva PQ diversa per ogni domanda:** respinta. Con la stessa curva per tutti i metadati le differenze si leggono patch per patch, e la cattura conosce la durata prima di leggere l'ID.
*   **`schemaVersion` 3 senza leggere la 2:** respinta, perderebbe la storia della dispersione (G4).
