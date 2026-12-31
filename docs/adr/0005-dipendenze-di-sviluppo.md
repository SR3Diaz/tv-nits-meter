# ADR 0005 — Dipendenze di sviluppo e CI, e versioni degli strumenti

*   **Stato:** accettato; si estende nelle attività e milestone che aggiungono strumenti
*   **Data:** 2026-12-08
*   **Fonte:** `docs/design.md`, file 7, 10 e 14; `CONSTRAINTS.md` (ogni dipendenza nuova ha un ADR)

## Contesto

Il floor chiede un ADR per ogni dipendenza nuova, con il motivo per cui la libreria standard non basta. Le versioni sono fissate, così il PC e la CI usano le stesse librerie. Questo non basta per avere numeri identici fino all'ultima cifra: Windows e Linux usano librerie matematiche e istruzioni del processore diverse, e l'ultima cifra dei calcoli in virgola mobile può cambiare. Per questo il test di `pq_golden.csv` confronta i nits con una tolleranza relativa di 1e-12. Nessuna di queste dipendenze entra nell'APK.

## Decisione

**Python (`patterns/requirements-dev.txt`), dall'attività 7 di M0:**

| Pacchetto | Versione | Perché serve |
|---|---|---|
| numpy | 2.5.5 | I frame dei video sono matrici di codici a 10 bit. La libreria standard non ha array numerici. |
| colour-science | 0.4.7 | Implementazione di SMPTE ST 2084 (`colour.models.eotf_ST2084`), indipendente da `Pq.kt`: la tabella dorata `pq_golden.csv` viene da qui, così un errore nella formula non si ripete identico nel test. |
| pytest | 9.2.0 | Test di `patterns/` e `scripts/`, con l'opzione `--write-golden`. |
| ruff | 0.17.6 | Controllo dello stile e degli errori del codice Python (CONSTRAINTS.md). |

colour-science 0.4.7 importa SciPy e Matplotlib solo se ci sono. Senza, all'import stampa due avvisi `ColourUsageWarning`. La funzione ST 2084 non li usa, quindi non vengono installati.

**Strumenti sul PC (M0):**

| Strumento | Versione | Uso |
|---|---|---|
| Python | 3.14.6 | `patterns/`, `scripts/` |
| Node.js | 24.19.0 | `scripts/floor-guard.mjs` e i suoi test (`node --test`) |
| ffmpeg | 9.0.2, build "essentials" di Gyan | codifica dei video con libx265 |
| x265 | 4.3+45-116b875, dentro ffmpeg | HEVC Main10, `yuv420p10le`, lossless e metadati HDR10 |

**CI (`.github/workflows/ci.yml`), dall'attività 12 di M0.** Le azioni di GitHub sono fissate allo SHA del commit, non al numero di versione: un tag si può spostare, uno SHA no. Gli strumenti scaricati si controllano con lo sha256 pubblicato dal progetto. Versioni e SHA verificati il 2026-12-08 con `git ls-remote`, `gh api` e `gh release` sui repository ufficiali.

| Cosa | Versione | SHA del commit o sha256 del file | Note |
|---|---|---|---|
| Runner | `ubuntu-24.04` | — | Nome fisso, non `ubuntu-latest`. |
| `actions/checkout` | v7.0.1 | `3d3c42e5aac5ba805825da76410c181273ba90b1` | `fetch-depth: 0` per floor-guard; `persist-credentials: false`: il token non resta in `.git/config` e gitleaks non lo vede. |
| `actions/setup-python` | v7.1.0 | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` | Python 3.14.6, come sul PC. |
| `actions/setup-node` | v7.2.0 | `8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce` | Node 24.19.0, come sul PC (la 24.23.0 è più nuova, ma il PC ha la 24.19.0). |
| `actions/setup-java` | v6.3.0 | `d1374f8ac74474200d16ef8ecee22c7ae7a51880` | Temurin `21.0.13.1+2`, la stessa build del PC (ADR 0006). |
| gitleaks | 8.30.1 | `551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb` | `gitleaks_8.30.1_linux_x64.tar.gz`. |
| osv-scanner | 2.7.1 | `fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8` | `osv-scanner_linux_amd64`. |
| ffmpeg | n9.1-7-gb19b76de55, build statica GPL di BtbN | `1baa4ab43583a6c9882e7c7e61ed3bf16f8f09254c9a4265d616c30fe1fdf173` | Release `autobuild-2026-11-30-12-45`. BtbN tiene per due anni l'ultima build di ogni mese, le giornaliere solo 14 giorni. Diversa dal PC (Gyan 9.0.2 esiste solo per Windows): i video sono lossless e `verify.py` controlla il risultato, non la versione. x265 dentro la build: 4.3+115-217c4f9b (sul PC 4.3+45-116b875), letto nel log del passo che codifica un frame con libx265 (esecuzione 48109966691). |

**Quando gira cosa** (decisione dell'autore, 2026-12-08, con il repository privato):
*   a ogni push su un ramo e a ogni pull request: gitleaks, osv-scanner, floor-guard, honesty-check, ruff, pytest, `node --test` e `gradlew :core:build :core:koverVerify`;
*   solo a mano (`workflow_dispatch`) o quando si pubblica una release: `gen.py` e `verify.py`. La generazione dura più di 10 minuti e il repository privato ha minuti di CI limitati.

**Primo avvio manuale del lavoro `video`** (2026-12-08, esecuzione 48109966691, `gh workflow run ci.yml --ref main`): verde. sha256 di ffmpeg corretto; `gen.py` ha generato i tre video con lo stesso numero di frame del PC (1652, 4424, 4121); `verify.py` dice OK su tutti e tre. Su Linux la generazione e la verifica sono quindi verificate. Il lavoro è durato 44 min 35 s (sul PC circa 11 minuti): ogni avvio manuale consuma circa 45 minuti di CI. Il lavoro ha `timeout-minutes: 90`: se si blocca, GitHub lo ferma dopo 90 minuti invece dei 360 predefiniti.

Provati in locale il 2026-12-08: tutti i comandi; gitleaks e osv-scanner su una copia pulita del repository (`git clone`, dove `key.pem` non c'è), compresa una prova con un token finto che gitleaks trova (uscita 1).

**Limiti noti della CI:**
*   dopo un push forzato il commit `before` non c'è più nella storia: floor-guard esce con 2 e la CI diventa rossa. Si rilancia il controllo a mano con una base giusta;
*   al primo push `before` era fatto di zeri e floor-guard ha confrontato con l'albero vuoto, uscendo con 0 (verificato il 2026-12-08, esecuzione 48108799505). Per il push di un ramo nuovo resta NON VERIFICATO; floor-guard gestisce gli zeri allo stesso modo;
*   osv-scanner esce con errore per qualsiasi vulnerabilità, non solo alta o critica: è più severo di CONSTRAINTS.md;
*   osv-scanner legge `core/gradle.lockfile` e `requirements-dev.txt`. I plugin di build (Kotlin, Kover) non sono in nessun lockfile, quindi non li controlla; non entrano nell'APK e le loro versioni sono fissate in `libs.versions.toml`;
*   actionlint, il controllo della sintassi dei workflow, non è stato eseguito. GitHub ha accettato il file alla prima esecuzione (esecuzione 48108799505) e il lavoro dei controlli è verde; il lavoro `video` è verde al primo avvio manuale (esecuzione 48109966691).

**Da fissare quando entrano:**
*   JDK 21, Gradle, Kotlin, Kover e JUnit: fissati nell'ADR 0006 (attività 11 di M0);
*   rawpy ed exifread: M1, in `tools/v0/requirements.txt`;
*   fdroidserver: M6, 2.4.6 (ADR 0059).

## Alternative

*   Formula PQ scritta a mano anche nei test Python: un errore di trascrizione delle costanti finirebbe uguale nel codice e nel test.
*   Versioni non fissate: un aggiornamento di colour-science o numpy potrebbe cambiare la tabella dorata senza che nessuno abbia toccato il codice.
*   Confronto esatto della tabella dorata, carattere per carattere: fallirebbe in CI per una differenza nell'ultima cifra tra Windows e Linux, che per la misura non conta.
*   Azioni fissate con il numero di versione (`@v7`): chi controlla il repository dell'azione può spostare il tag su un altro codice.
*   ffmpeg di Ubuntu (`apt`): versione più vecchia e decisa dall'immagine del runner, non da noi.
*   Generare i video a ogni push che tocca `patterns/`, come diceva prima il design: scartato dall'autore per i minuti di CI del repository privato.

## Conseguenze

*   Aggiornare una di queste versioni vuol dire aggiornare questo ADR nello stesso commit.
*   La CI installa `patterns/requirements-dev.txt` in un ambiente pulito.
*   Aggiornare un'azione o uno strumento della CI vuol dire cambiare insieme `ci.yml` e la tabella qui sopra: SHA, versione e sha256.
*   Un cambiamento in `patterns/` non viene verificato con ffmpeg a ogni push: prima di una release, o dopo un cambiamento al generatore, si lancia la CI a mano.
