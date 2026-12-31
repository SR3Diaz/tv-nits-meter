# ADR 0007 — Anche i plugin Gradle e le voci del catalogo sono dipendenze

*   **Stato:** accettato
*   **Data:** 2026-12-08
*   **Fonte:** drift report di fine M0 (punto 1); `CONSTRAINTS.md`, floor; `docs/design.md`, file 5

## Contesto

Il floor chiede un ADR per ogni dipendenza nuova, ma la regola nominava solo le righe `implementation(`/`testImplementation(` e i pacchetti Python. `floor-guard.mjs` controllava quindi solo quelle. Restavano fuori due modi di far entrare codice di terzi nella build:
*   un plugin applicato in un file Gradle: `alias(libs.plugins.…)`, `id("…")` o `kotlin("…")` nel blocco `plugins`;
*   una voce nuova in `[libraries]` o `[plugins]` di `gradle/libs.versions.toml`.

Un plugin gira dentro la build con gli stessi permessi del resto, e una voce del catalogo è il primo passo per usare una libreria. Prova fatta alla fine di M0: l'aggiunta del plugin di serializzazione previsto in M2 e della sua riga nel catalogo passava senza ADR.

## Decisione

*   La regola del floor in `CONSTRAINTS.md` nomina anche i plugin Gradle e le voci del catalogo.
*   `floor-guard.mjs` segnala `senza-adr`, se nello stesso diff non c'è un file nuovo in `docs/adr/`:
    *   una riga aggiunta in un file Gradle che applica un plugin (`alias(`, `id(`, `kotlin(` a inizio riga), salvo che la stessa riga sia stata tolta nello stesso diff (spostamento);
    *   una voce aggiunta nel catalogo che dichiara un modulo o un plugin (`module =`, `id =`, `group =`, oppure una stringa `gruppo:nome:versione`), salvo che una voce con lo stesso nome sia stata tolta nello stesso diff (modifica di una voce che c'era già).
*   Aggiornare un numero in `[versions]` non è una dipendenza nuova e non è segnalato. Resta la regola degli ADR 0005 e 0006: chi cambia una versione aggiorna l'ADR nello stesso commit.
*   Test in `scripts/floor-guard.test.mjs`: tre forme di plugin e tre di voce del catalogo che falliscono; un aggiornamento di versione, una voce cambiata e un plugin spostato che passano. Il test è stato scritto prima della regola e falliva.

## Alternative

*   Leggere il file Gradle intero per sapere se una riga sta nel blocco `plugins`: eviterebbe qualche falso allarme, ma floor-guard lavora solo sulle righe del diff. Una riga `id(…)` fuori dal blocco `plugins` è rara, e un falso allarme costa solo un ADR.
*   Segnalare ogni riga cambiata del catalogo: anche un aggiornamento di versione chiederebbe un ADR nuovo, e gli ADR si moltiplicherebbero senza motivo.

## Conseguenze

*   Il plugin di serializzazione e la sua libreria (M2) entrano con l'ADR 0004, nello stesso commit.
*   L'ADR dei controlli di Lint spenti, previsto per M3, prende il numero 0008.
