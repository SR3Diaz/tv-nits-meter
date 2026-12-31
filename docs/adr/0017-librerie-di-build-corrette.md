# ADR 0017 — Versioni corrette delle librerie di AGP e di Lint con vulnerabilità note

*   **Stato:** accettato
*   **Data:** 2026-12-11
*   **Decisione tecnica** di Claude, dopo il primo push della M3 (CI rossa su osv-scanner, run 48669678476)
*   **Fonte:** log di osv-scanner v2.7.1 in CI; documentazione di Gradle sui vincoli di dipendenza (docs.gradle.org, "How to upgrade transitive dependencies", `constraints` con `because`)

## Contesto

Da M3 osv-scanner legge anche `buildscript-gradle.lockfile` (le librerie del plugin Android) e la configurazione `androidLintTool` di `app/gradle.lockfile` (le librerie dello strumento Lint). Ha trovato 14 vulnerabilità note in 12 librerie (3 critiche, 6 alte, 5 medie). Tutte sono **strumenti di build**: nessuna entra nell'APK, che contiene solo `core`, la libreria standard di Kotlin e kotlinx-serialization (configurazioni `*RuntimeClasspath` del lockfile).

| Libreria | Da | A | Avviso |
|---|---|---|---|
| `com.google.guava:guava` | 33.4.0-jre | 33.7.2-jre | GHSA-xxph-c9ww-hj94 |
| `org.apache.commons:commons-lang3` | 3.16.0 | 3.18.0 | GHSA-j288-q9x7-2f5v |
| `org.apache.httpcomponents:httpclient` (Lint) | 4.5.6 | 4.5.13 | GHSA-7r82-7xv7-xcpj |
| `org.bitbucket.b_c:jose4j` | 0.9.5 | 0.9.6 | GHSA-3677-xxcr-wjqv |
| `org.bouncycastle:bcpkix-jdk18on` | 1.80.2 | 1.85 | GHSA-wg6q-6289-32hp |
| `org.bouncycastle:bcprov-jdk18on` | 1.80.2 | 1.85 | GHSA-9pwp-9qqc-pr26, GHSA-qp49-qgx5-5m26 |
| `org.freemarker:freemarker` | 2.3.32 | 2.3.35 | GHSA-27j2-h3m2-8237 |
| `org.jdom:jdom2` | 2.0.6 | 2.0.6.1 | GHSA-2363-cqg2-863c |

## Decisione

Vincoli di versione (`constraints`, con `because` che cita l'avviso) che alzano queste librerie alla prima versione corretta indicata da osv-scanner:
*   nel `buildscript` della radice, per il classpath dei plugin;
*   nella configurazione `androidLintTool` di `app`.

I vincoli non aggiungono librerie nuove: valgono solo se la libreria arriva già come dipendenza di un'altra. Lockfile riscritti con `--write-locks`. Con le versioni nuove arrivano `org.jspecify:jspecify` (annotazioni di Guava) e se ne va `com.google.code.findbugs:jsr305`.

Provato sul PC: `:core:build :core:koverVerify :app:assembleDebug :app:lint` verdi, Lint eseguito di nuovo con le librerie nuove e senza avvisi.

## Alternative

*   **Ignorare gli avvisi in un file di configurazione di osv-scanner**, perché non entrano nell'APK: è un controllo silenziato, vietato da CONSTRAINTS.md.
*   **Aspettare un AGP più nuovo** con le librerie corrette: la CI resterebbe rossa fino ad allora.

## Conseguenze

*   Lint e AGP girano con versioni di Guava, Bouncy Castle e delle altre librerie diverse da quelle con cui sono stati provati da Google. Se Lint o la build si rompono dopo un aggiornamento, il primo sospetto sono questi vincoli.
*   A ogni aggiornamento di AGP si controlla se i vincoli servono ancora: se AGP porta già una versione uguale o più nuova, il vincolo si toglie.
