# ADR 0006 — Build JVM: JDK, Gradle, Kotlin, Kover e JUnit

*   **Stato:** accettato
*   **Data:** 2026-12-08
*   **Fonte:** `docs/design.md`, file 9; `CONSTRAINTS.md` (ogni dipendenza nuova ha un ADR; zero avvisi; copertura di `core` ≥ 90%); ADR 0005 per le dipendenze Python

## Contesto

L'attività 11 di M0 crea il progetto Gradle con il solo modulo `core` e `Pq.kt`. Il design chiede versioni fissate alla stabile più recente del giorno, verificate sulla documentazione ufficiale. Nessuna di queste dipendenze entra nell'APK: JUnit e Kover servono solo ai test, Kotlin e Gradle alla compilazione.

## Decisione

| Strumento | Versione | Perché serve | Fonte della versione |
|---|---|---|---|
| JDK | Eclipse Temurin 21.0.13.1 (LTS) | Compila ed esegue Gradle e i test JVM. Temurin è una build OpenJDK aperta, scelta dall'autore al posto di Oracle | winget `EclipseAdoptium.Temurin.21.JDK` |
| Gradle (wrapper) | 9.8.1 | Build del progetto, con il wrapper nel repository | services.gradle.org; sha256 della distribuzione in `gradle-wrapper.properties` |
| Kotlin (plugin `org.jetbrains.kotlin.jvm`) | 2.5.0 | Linguaggio di `core` e `app` | Maven Central |
| Kover (plugin `org.jetbrains.kotlinx.kover`) | 0.9.11 | Copertura delle righe di `core` e regola ≥ 90% (`koverVerify`). JUnit non misura la copertura | Maven Central |
| JUnit (BOM, Jupiter, launcher) | 6.1.3 | Test JVM di `core`. Kotlin e Java non hanno un esecutore di test nella libreria standard | Maven Central |

**Perché non le ultime in assoluto:**

*   **Gradle 9.8.1 e non 9.9.3.** La documentazione di Kotlin 2.5.0 dice che è pienamente compatibile con Gradle da 8.14 a 9.8.1. Con versioni più nuove avverte di possibili deprecazioni e funzioni che non vanno (https://kotlinlang.org/docs/gradle-configure-project.html). Esiste una 9.8.2, ma non è nella tabella.
*   **JUnit 6.1.3 e non 6.2.0-M1.** La 6.2.0-M1 è una milestone, non una versione stabile.

**Impostazioni che vengono da qui:**

*   `jvmToolchain(21)` e `allWarningsAsErrors = true` in `core/build.gradle.kts`.
*   `dependencyLocking { lockAllConfigurations() }`; il lockfile si rigenera con `gradlew :core:dependencies --write-locks`. Il task `dependencies` senza modulo gira solo sul progetto principale e non scrive il lockfile di `core` (provato).
*   Il jar del wrapper ha la stessa impronta sha256 pubblicata da Gradle per la 9.8.1.
*   `settings-gradle.lockfile` lo genera Gradle per il catalogo delle versioni e sta nel repository.

## Avviso noto

Kover 0.9.11 chiama `Configuration.setVisible`, che Gradle 9.8 segna come deprecato e toglierà in Gradle 11. Per questo Gradle stampa "Deprecated Gradle features were used in this build, making it incompatible with Gradle 10". La frase è un riassunto generico: con `--warning-mode all` l'unica deprecazione è questa, prevista per Gradle 11. Non è un avviso del compilatore Kotlin, che resta a zero. Non si può spegnere senza togliere Kover. Quindi `org.gradle.warning.mode=fail` non è attivo. Si ricontrolla a ogni nuova versione di Kover e prima di passare a Gradle 11.

**Condizione per riattivarlo:** appena una versione stabile di Kover non usa più il metodo deprecato. Per verificarlo, `gradlew :core:build --warning-mode all` non deve stampare nessuna deprecazione. In quel caso, nello stesso commit:
*   si aggiorna Kover in `gradle/libs.versions.toml` e in questo ADR;
*   si rimette `org.gradle.warning.mode=fail` in `gradle.properties`;
*   si rigenera il lockfile.

## Alternative

*   **JaCoCo al posto di Kover:** è nativo in Gradle, ma `CONSTRAINTS.md` e il design fissano Kover (`koverVerify`) come controllo della copertura. Cambiarlo vorrebbe dire cambiare il floor.
*   **Gradle 9.9.3, l'ultimo:** è fuori dalla compatibilità piena di Kotlin 2.5.0.
*   **JDK di Oracle:** ha una licenza diversa; l'autore ha scelto Temurin.

## Conseguenze

*   Aggiornare una di queste versioni vuol dire aggiornare questo ADR e i lockfile nello stesso commit, e ricontrollare la tabella di compatibilità di Kotlin.
*   L'Android Gradle Plugin (M3) deve stare nella tabella di Kotlin 2.5.0: da 8.8.2 a 9.4.1.
