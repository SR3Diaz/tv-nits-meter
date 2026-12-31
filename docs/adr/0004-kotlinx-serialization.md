# ADR 0004 — kotlinx-serialization-json in `core`

*   **Stato:** accettato
*   **Data:** 2026-12-09
*   **Fonte:** `docs/design.md`, sezione 11 e file 17 (`Manifest.kt`); `CONSTRAINTS.md` (ogni dipendenza nuova ha un ADR); ADR 0007

## Contesto

`core` legge `patterns/manifest.json`, che l'app copia in fase di build: da lì vengono ID, versioni, ruoli e durate delle sequenze (sezione 7). `core` è un modulo JVM puro, quindi non ha `org.json` di Android, e la libreria standard di Kotlin e Java non contiene un parser JSON.

## Decisione

| Dipendenza | Versione | Perché serve | Fonte della versione |
|---|---|---|---|
| `org.jetbrains.kotlinx:kotlinx-serialization-json` (`implementation`) | 1.13.0 | Legge il manifest in classi Kotlin, senza riflessione e senza codice a mano | README e CHANGELOG del progetto (Context7, 2026-12-09): 1.13.0 del 2026-11-10, costruita con Kotlin 2.4.10 |
| plugin `org.jetbrains.kotlin.plugin.serialization` | 2.5.0, uguale a Kotlin | Genera i serializzatori delle classi `@Serializable` | README: il plugin ha la stessa versione del compilatore Kotlin |

**Compatibilità** (`docs/compatibility.md` del progetto, Context7): una libreria costruita con Kotlin 2.Y funziona con Kotlin 2.(Y + 1). La 1.13.0 (Kotlin 2.4) va quindi con il nostro Kotlin 2.5.0. Il plugin del compilatore resta compatibile con le versioni precedenti della libreria.

È l'unica dipendenza di runtime della v1 (design, sezione 11), ed è libera (Apache 2.0): accettabile per F-Droid.

## Alternative

*   **Parser JSON scritto a mano:** il manifest ha oggetti annidati, numeri decimali e `null`. Poche decine di righe da testare e tenere, per un formato che la libreria già copre.
*   **Formato più semplice del manifest (CSV o proprietà):** il manifest lo usano anche `gen.py` e `verify.py`, ed è l'unica fonte delle sequenze. Due formati vorrebbero dire due fonti.
*   **Gson o Moshi:** usano la riflessione o un generatore di codice in più, e non sono "Kotlin first".

## Conseguenze

*   `core/gradle.lockfile` blocca la libreria e la sua dipendenza `kotlinx-serialization-core`. osv-scanner le controlla in CI.
*   Una versione di Kotlin 2.7 o successiva richiede di aggiornare anche la libreria.
