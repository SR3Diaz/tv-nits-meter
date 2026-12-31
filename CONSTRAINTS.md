# Constraints

Last reviewed: 2026-12-08 by SR3Diaz (scritto da Claude, approvato dall'autore; tempi allineati al piano nel giro 2 di revisione)

Leggere prima di scrivere codice. Questo file non si indebolisce per far passare una modifica:
una soglia si allenta solo con un ADR in `docs/adr/` che porta i dati del perché.

Stato: M0 completata il 2026-12-08, quindi le righe "da M0" sono attive. Ogni riga con "da Mx" diventa attiva nella milestone indicata
(M0 ha creato repository, Gradle con il solo modulo `core` e CI; il modulo `app` nasce in M3); da quel momento ogni comando va provato contro una violazione voluta
e un caso pulito prima di dichiararlo attivo.

## Floor (sempre, nessuna eccezione)

- Nessun avviso silenziato: niente `@Suppress`, `@SuppressLint`, `tools:ignore`, `lint-baseline.xml`, `# noqa`, `# type: ignore`.
- Nessun test saltato: niente `@Ignore`, `@Disabled`, `assumeTrue`/`assumeFalse`, `exclude` nei task di test Gradle, `-x test`, `pytest.mark.skip`, `xfail`.
- Nessun test cancellato e nessuna asserzione tolta senza il motivo nel messaggio di commit.
- Nessun lavoro lasciato a metà: niente `TODO()`, `NotImplementedError`, `catch` vuoti, `pass  # stub`.
- Nessun segreto nel repository: `*.pem`, `*.jks`, `*.keystore`, `local.properties`, `key.pem`, `cert.pem` stanno in `.gitignore` prima del primo commit.
- Nessuna dipendenza proprietaria: niente `com.google.android.gms`, `com.google.firebase`, `com.google.mlkit`, analytics o crash reporting (requisito F-Droid).
- Nessun permesso INTERNET nel manifest finale dell'APK.
- Nessuna logica di misura fuori dal modulo `core`: il modulo `app` raccoglie frame e mostra risultati, non decide nulla sui numeri.
- Ogni nuova dipendenza (riga `implementation(`/`testImplementation(`, plugin Gradle applicato, voce nuova in `[libraries]` o `[plugins]` di `gradle/libs.versions.toml`, o nuovo pacchetto Python) ha un ADR nuovo, nello stesso commit, che dice perché la libreria standard o la piattaforma non bastano. Plugin e catalogo: ADR 0007.
- Le soglie di misura (linearità, rapporto PQ, saturazione, banding, dispersione di k) stanno in un solo file, `core/.../Thresholds.kt`, letto dai test; si cambiano solo con un ADR nello stesso commit.

## Onestà dei numeri (requisito dell'autore)

- O1: ogni numero mostrato all'utente passa per un tipo che porta `kind` (MISURATO o STIMATO) e la fonte della calibrazione; la UI non ha altro modo di stampare un valore in nits. Perché: un numero senza etichetta finisce in uno screenshot senza il suo limite.
- O2: i nits sono sempre STIMATI ("rapporto × 203,7, se la TV mostra 203,7 nits correttamente in Film (Movie)", ADR 0022); solo i rapporti rispetto alla patch a 203 nits della stessa TV sono MISURATI.
- O3: nessuna accuratezza (`±`, "accurato", "precisione", una percentuale d'errore) in `strings.xml`, README, store listing o release notes, a meno che la stessa riga citi un file in `docs/validation/` con dati grezzi, data, telefono e TV. Le stime della ricerca (±10–20%) non compaiono mai come accuratezza dell'app.
- O4: il README dichiara che il codice è scritto con l'IA e che l'autore non programma.

## Enforced with numbers

| Dimensione | Regola | Checked by | Runs at | Stato |
|---|---|---|---|---|
| Compilazione Kotlin | zero avvisi (`allWarningsAsErrors = true` in tutti i moduli) | `gradlew :core:build` (da M0), `gradlew assembleDebug` (da M3) | ogni modifica | da M0 |
| Android Lint | zero avvisi e zero errori, nessun baseline (`warningsAsErrors`, `abortOnError`). Solo i controlli che dipendono dalla rete (nuove versioni disponibili) sono spenti con `disable` nel blocco `lint`, elencati in un ADR (decisione A5); ogni altro `disable` richiede un ADR suo | `gradlew lint` | fine task, CI | da M3 |
| Test matematica | tutti i test del modulo `core` passano | `gradlew :core:test` | ogni modifica | da M0 |
| Copertura `core` | ≥ 90% delle righe del modulo `core` | Kover `gradlew :core:koverVerify` | fine task, CI | da M0 |
| Valori PQ | tabella codici ↔ nits identica entro 0,01% a un'implementazione indipendente (colour-science, `eotf_ST2084`) | `pytest patterns/` | fine task, CI | da M0 |
| Pattern generati | ogni video decodificato ha i codici Y esatti (64, 509, 573, 636, …), Cb = Cr = 512, e metadati BT.2020/PQ, mastering e MaxCLL come nel manifest | `pytest patterns/` + `ffprobe` | CI | da M0 |
| Python | zero errori ruff | `ruff check patterns scripts tools` (`tools` da M1) | fine task, CI | da M0 |
| Floor | zero violazioni nel diff rispetto alla base | `node scripts/floor-guard.mjs` | fine task, CI | da M0 |
| Onestà O3 | nessuna riga con accuratezza senza riferimento a `docs/validation/` | `python scripts/honesty-check.py` | fine task, CI | da M0 |
| Segreti | nessun segreto nel repository | `gitleaks dir . --redact --no-banner` (solo in CI: sul PC troverebbe `key.pem`, che è ignorato da git) | CI | da M0 |
| Dipendenze | nessuna vulnerabilità alta o critica (con lockfile Gradle) | `osv-scanner scan source -r .` | CI | da M0 |
| F-Droid | nessuna libreria non libera trovata | `fdroid scanner` sull'APK | CI | da M6 |
| Permessi | INTERNET assente | `apkanalyzer manifest permissions app-release.apk` | CI | da M6 |

Le righe "esterne", cioè non giudicate dai nostri test, sono: colour-science (valori PQ), ffprobe
(pattern), Android Lint, gitleaks, osv-scanner, `fdroid scanner`, apkanalyzer.

## Regole sui test della matematica di misura

Ogni funzione di `core` che produce o filtra un numero ha test JVM che girano senza telefono:
codifica e decodifica PQ, normalizzazione (RAW − nero) / t, confronto di linearità tra gradini vicini,
saturazione per pixel, rilevamento del banding e della stabilità, segmentazione delle patch dalla
traccia, chiave di validità della calibrazione ed export CSV.

- I valori attesi vengono da una fonte indipendente dal codice testato (formula di riferimento, tabella dorata, sensore finto con valori noti), mai dall'output del codice stesso.
- Ogni regola di rifiuto (non lineare, saturo, banding, ISO o camera cambiati, sincronia persa, versione sbagliata, spettro spostato) ha almeno un test che la fa scattare e uno appena sotto la soglia che non la fa scattare.
- Il sensore finto copre: livello del nero, rumore, clipping, offset δ sul tempo (deve far scattare il confronto tra gradini), banding PWM, frame persi.

## Measured, not yet enforced

| Metrica | Oggi | Direzione |
|---|---|---|
| Numero di test (`core` + `patterns`) | 107: 86 `core` + 21 `patterns` (M3, 2026-12-10) | non deve scendere |
| Dimensione APK release | 3.093.016 byte, non firmato (M3, 2026-12-10) | non deve crescere più del 10% senza un motivo nel commit |
| Copertura modulo `app` | 0%: nessun test nel modulo `app`, la logica sta in `core` (M3, 2026-12-10) | non deve scendere |

## Fasi

| Fase | Cosa gira | Limite di tempo |
|---|---|---|
| Ogni modifica | compilazione, `:core:test` | ≤ 90 s |
| Fine task / prima del commit | tutto il "fine task" sopra, più `/ponytail-review` o `/code-review` medium | minuti |
| CI | tutto | nessuno |

## Codice minimo (stile ponytail)

- Prima di scrivere: serve davvero? C'è già nella piattaforma, in Kotlin stdlib, in Python stdlib o in numpy?
- Nessuna astrazione, opzione o configurazione "per dopo". Nessuna libreria per poche righe.
- Ogni scorciatoia con un limite noto ha il commento `shortcut: <limite>, <quando sistemarla>`; `/ponytail-debt` le elenca a fine milestone.

## Exceptions

| ID | Regola | Path | Motivo | Owner | Expires |
|----|--------|------|--------|-------|---------|
