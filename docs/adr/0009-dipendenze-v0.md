# ADR 0009 — Dipendenze della prova senza app (v0): Android Gradle Plugin e rawpy

*   **Stato:** accettato
*   **Data:** 2026-12-08
*   **Fonte:** `docs/design.md`, file 15 e 16; `CONSTRAINTS.md` (ogni dipendenza nuova ha un ADR); ADR 0005, 0006 e 0007

## Contesto

M1 crea la piccola app di cattura in `tools/v0/capture/` e lo script `tools/v0/analyze_dng.py`. L'app è un progetto Gradle separato: non entra nel `settings.gradle.kts` principale, non conta nella copertura e la CI non la compila (design, file 15). Lo script legge i DNG salvati dall'app.

## Decisione

| Dipendenza | Versione | Perché serve | Fonte della versione |
|---|---|---|---|
| Android Gradle Plugin (`com.android.application`), con il Kotlin integrato | 9.5.3 | Compila un APK. Gradle e il plugin Kotlin JVM da soli non sanno farlo | Google Maven, ultima stabile il 2026-12-08 (dopo ci sono solo le 9.6.0-alpha) |
| rawpy | 0.28.0 | Legge i pixel grezzi dei DNG (LibRaw). Python e numpy non leggono il formato DNG | PyPI; c'è il pacchetto per Python 3.14 su Windows (provato) |

**Compatibilità, dalla documentazione ufficiale di Android (developer.android.com/build/releases/about-agp):** AGP 9.5 chiede almeno Gradle 9.6.0 (usiamo il wrapper della radice, 9.8.1) e almeno il JDK 17 (abbiamo il 21). Da AGP 9.0 il Kotlin è integrato e usa il plugin Kotlin 2.2.10, che AGP porta con sé: niente plugin Kotlin da dichiarare. È un Kotlin diverso dal 2.5.0 di `core`, accettabile per un'app usa e getta.

**Non entra:** exifread, previsto dal design (file 16). Tempo di esposizione, ISO, nero e bianco di ogni frame stanno già nel CSV dell'app, quindi i tag EXIF dei DNG non servono.

## Alternative

*   **Java senza Kotlin:** niente Kotlin integrato, ma l'app di M3 sarà in Kotlin e la v0 serve anche a provare le stesse chiamate Camera2.
*   **tifffile invece di rawpy:** i DNG di `DngCreator` sono TIFF non compressi e tifffile li leggerebbe. rawpy legge anche disposizione del mosaico, nero e bianco dal file, che servono a controllare il CSV dell'app contro il DNG (attività 2).
*   **Un secondo wrapper Gradle in `tools/v0/capture/`:** file in più da tenere allineati. Il wrapper della radice basta: `.\gradlew -p tools/v0/capture assembleDebug`.

## Conseguenze

*   Il progetto di cattura non ha lockfile né controlli di copertura e di Lint: è usa e getta, e valgono solo le regole del floor.
*   rawpy sta in `tools/v0/requirements.txt` e la CI lo installa per i test di `tools/`.
*   L'ADR dei controlli di Lint (M3) resta lo 0008.
