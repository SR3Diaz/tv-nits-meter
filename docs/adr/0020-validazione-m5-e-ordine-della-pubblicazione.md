# ADR 0020 — Validazione della M5 senza RTINGS, gamma SDR prima della release, ordine della pubblicazione

*   **Stato:** accettato
*   **Data:** 2026-12-15
*   **Decisione dell'autore**, alla preparazione del piano della M5
*   **Fonte:** design, tabella delle milestone e "Verification Plan"; `docs/brief.md`, "Validazione sul QN90A" e "Idee future"

## Contesto

Il design chiedeva alla M5 un confronto con RTINGS: rapporto misurato × la luminanza che RTINGS ha letto sulla patch a 203 nits, contro il picco di RTINGS. RTINGS misura un altro esemplare, al lancio, spesso di un'altra taglia e con un altro firmware. Una differenza tra noi e loro non dice se sbaglia l'app o se le TV sono diverse, quindi non vale come riferimento per la TV dell'autore. L'unico riferimento in casa è un monitor con 250 nits dal report di fabbrica; in M4 il controllo con quel monitor ha dato −18/−19%, con lo spettro molto diverso da quello della TV (`docs/validation/m4.md`).

La gamma SDR e la regolazione del Game mode erano "Idee future" dopo la v1. L'autore le vuole nella prima release pubblica. La pubblicazione era tutta nella M6: README, release, IzzyOnDroid e F-Droid.

## Decisione

1.  **Validazione della M5 senza RTINGS.** La M5 valida l'app con quello che si può controllare in casa:
    *   ripetibilità tra 2–3 giorni diversi, stesso telefono e stessa TV (G4);
    *   forma PQ dei rapporti della calibrazione (203/100 e 400/203);
    *   coerenza tra le finestre.

    Il confronto assoluto si fa solo se l'autore trova un colorimetro in prestito. Il monitor da 250 nits (report di fabbrica) vale solo come riferimento STIMATO: lo scarto con il monitor si riporta, ma non è un errore misurato dell'app.
2.  **Nella M5 entrano anche le prove rimaste dalla M4:** calibrazione cancellata dopo il controllo col monitor sull'app vera (ADR 0019), preambolo con la soglia dell'ADR 0018, bianco al 100% in HDR10 a TV fredda e dopo 30 minuti, riga dei file in formato vecchio, intestazione nuova del CSV.
3.  **Gamma SDR prima della release pubblica**, in una milestone nuova dopo la M5 (**M5b**). Game mode in SDR: trovare la gamma vera e regolare Luminosità e Contrasto verso una gamma obiettivo, con un bianco obiettivo in nits. Prima si scrive il progetto e l'autore lo approva; poi video nuovo (grigi alternati al bianco), calcoli in `core`, schermata, prova alla TV. La saturazione resta dopo la release.
4.  **Ordine della pubblicazione:** M5, poi M5b (gamma SDR), poi una **M6 ridotta**:
    *   `/ponytail-audit` e correzioni;
    *   README in inglese, onesto (regole O1–O4);
    *   APK firmato, con il backup della chiave fuori dal repository;
    *   repository pubblico solo con il sì dell'autore (CANCELLO 4);
    *   release beta `v0.9.0-beta` su GitHub.

    Dopo la M6, il post su AVS Forum. IzzyOnDroid e F-Droid vengono dopo.

## Conseguenze

*   La M5 non produce un numero di accuratezza assoluta. README e app non possono citare un margine d'errore sui nits (regola O3); possono citare la ripetibilità misurata, con il file di `docs/validation/` nella stessa riga.
*   La domanda Q6 del design (taglia del QN90A provato da RTINGS) non serve più. La Q5 (monitor) è chiusa: 250 nits dal report di fabbrica, riferimento STIMATO.
*   "Gamma SDR" esce dai non-obiettivi della v1. Colore, gamut e saturazione restano fuori.
*   Le righe "da M6" di `CONSTRAINTS.md` (`fdroid scanner`, controllo dei permessi con `apkanalyzer`) restano nella M6 ridotta: la release beta è un APK pubblico, e la regola non si indebolisce.
*   I metadati per gli store (`fastlane/`) passano con IzzyOnDroid e F-Droid, dopo la M6.

## Alternative

*   **Confronto con RTINGS** come nel design: respinto dall'autore per i motivi del contesto.
*   **Monitor come riferimento assoluto:** respinto. Il valore è di fabbrica, non misurato dall'autore, e lo spettro è diverso da quello della TV.
*   **Gamma SDR dopo la release**, come nelle "Idee future": respinto dall'autore.
