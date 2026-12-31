# ADR 0003 — Tre video, calibrazione separata, e l'indicatore dei mezzitoni c

*   **Stato:** accettato
*   **Data:** 2026-12-08
*   **Fonte:** `docs/design.md`, sezioni 2 e 7; alternative G, H, L

## Contesto

Il motivo principale è separare due momenti. La calibrazione si fa una volta, in Filmmaker, la modalità in cui la TV segue il PQ e quindi la patch a 203,7 nits vale davvero 203,7 nits. La misura si fa poi in qualunque modalità (CUJ 2 del design), senza cambiare le impostazioni della TV a metà video: ogni video si guarda dall'inizio alla fine in una sola modalità.

Per misurare il picco della TV il video deve arrivare al codice 940 (10000 nits) con metadati coerenti, cioè dichiarare 10000 nits. Molte TV, anche in Filmmaker, comprimono i mezzitoni quando i metadati dichiarano un massimo alto, quindi la patch a 203,7 nits letta in quel video può non valere 203,7 nits. Per l'ancora servono invece metadati bassi.

## Decisione

*   **`1-calibrazione.mp4`**: metadati a 1000 nits, MaxCLL 402. Contiene il blocco 100/203/400 da cui nasce la calibrazione.
*   **`2-misura-hdr10.mp4`**: metadati a 10000 nits, finestre al codice 940. Si apre con una patch di controllo a 203,7 nits.
*   **`3-misura-sdr.mp4`**: BT.709, finestre al bianco SDR, senza patch di controllo.
*   **Indicatore c** = S_203 nel video di misura / S_203 nella calibrazione. È MISURATO, sempre mostrato e non scarta mai la misura. L'avviso `C_CAMBIATO` scatta solo se, nella stessa modalità della TV, c si sposta più del 5% dalla prima misura in quella modalità.

## Alternative

*   Un solo video con finestre a 1000 nits: sottostima le TV che superano i 1000 nits.
*   Un solo video con finestre a 10000 nits e metadati a 1000: ogni marca tratta l'incoerenza a modo suo.
*   Sequenze doppie "1000" e "4000": rinviate, perché c fa lo stesso confronto con un video in meno.

## Conseguenze

*   La prima volta con una TV servono due passaggi (calibrazione e misura); le volte successive basta il video di misura.
*   c mescola tre effetti che l'app non separa: metadati, modalità della TV, deriva tra sessioni. Lo dice il testo dell'avviso.
*   Nel video SDR c non esiste.
