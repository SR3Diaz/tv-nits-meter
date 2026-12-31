# ADR 0008 — App Android: plugin Android nel progetto principale, API 37 e controlli di Lint spenti

*   **Stato:** accettato
*   **Data:** 2026-12-10
*   **Fonte:** `docs/design.md`, sezione 11 e file 19; `CONSTRAINTS.md` (Android Lint, dipendenze nuove); ADR 0007 e 0009

## Contesto

In M3 nasce il modulo `app`. Per compilare un APK serve l'Android Gradle Plugin (AGP), già scelto per la piccola app della v0 (ADR 0009), che però era un progetto separato. Il design chiede Lint con zero avvisi, senza baseline, con spenti solo i controlli che dipendono dalla rete, elencati qui (A5).

## Decisione

**Plugin.** `com.android.application` 9.5.3, la stessa versione della v0, entra nel catalogo (`gradle/libs.versions.toml`) e nel `plugins` della radice con `apply false`. Il Kotlin è quello integrato in AGP. Dalla documentazione ufficiale (developer.android.com/build/migrate-to-built-in-kotlin): da AGP 9.0 a 9.5 il Kotlin 2.2.10 è il minimo, e se la build dichiara un Kotlin più nuovo si usa quello. Il lockfile di `app` lo conferma: l'app compila con il Kotlin 2.5.0 di `core`, e il 2.2.10 resta solo dentro lo strumento di Lint. Il repository `google()` serve solo ai gruppi `com.android.*`, `com.google.*` e `androidx.*`.

**API 37.** compileSdk e targetSdk passano da 36 (design, sezione 11) a 37, decisione dell'autore del 2026-12-10. Motivo: il Lint di AGP 9.5.3 sa che esiste l'API 37 e segnala `OldTargetApi` come errore. Questo controllo non usa la rete, quindi spegnerlo avrebbe richiesto un ADR suo, e il problema sarebbe tornato a ogni nuova versione di Android. Il Find X9 ha già l'API 37. Cambiamenti per le app con targetSdk 37 (developer.android.com/about/versions/17/behavior-changes-17):
*   sugli schermi larghi almeno 600 dp l'orientamento e il ridimensionamento non si possono più fissare. Non riguarda un telefono;
*   alcune modifiche di configurazione non ricreano più l'activity (`android:recreateOnConfigChanges`). `MainActivity` non tiene stato da salvare. `RunActivity` ha un solo stato, la cattura in corso: se la schermata viene ricreata o va in pausa, la cattura finisce come interrotta (drift report M3). In M4 lo stato della misura va gestito sapendolo.

**Controlli di Lint spenti** (blocco `lint { disable += … }` in `app/build.gradle.kts`). Sono i soli che confrontano le versioni con i repository in rete. Il loro esito cambierebbe da un giorno all'altro senza modifiche al codice, e la CI diventerebbe rossa da sola:
*   `GradleDependency`: versioni più nuove di librerie e SDK disponibili (in M3 segnalava compileSdk 37, prima del passaggio);
*   `AndroidGradlePluginVersion`: AGP diverso dall'ultima stabile.

`NewerVersionAvailable` è già spento per impostazione predefinita e non si tocca. Fonte delle descrizioni: googlesamples/android-custom-lint-rules, `docs/checks/`.

## Alternative

*   **Restare all'API 36 e spegnere `OldTargetApi`:** è un allentamento della regola su Lint, e il controllo sarebbe tornato con l'API 38.
*   **Tenere l'app in un progetto separato come la v0:** due wrapper e due cataloghi da tenere allineati. Inoltre `app` deve dipendere da `:core`.
*   **Applicare anche il plugin Kotlin Android:** da AGP 9.0 non serve, il Kotlin è integrato.

## Conseguenze

*   La piattaforma Android 37 è installata sul PC (`platforms;android-37.0`). In CI c'è già nell'immagine del runner `ubuntu-latest`: la build con compileSdk 37 passa senza scaricare la piattaforma (run 48671093121, 2026-12-11).
*   Lockfile in `app/gradle.lockfile`, come per `core`. Da M3 anche le librerie dei plugin hanno il loro (`buildscript-gradle.lockfile`, attivato nel `build.gradle.kts` della radice): prima osv-scanner non vedeva le librerie che AGP e il plugin Kotlin portano nella build.
*   L'icona adattiva sta in `res/mipmap-anydpi/`, non in `-v26` come scritto nel design: con minSdk 29 il suffisso `-v26` è inutile.
