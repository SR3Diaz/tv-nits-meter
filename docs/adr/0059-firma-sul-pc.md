# ADR 0059 — L'APK di release si firma sul PC dell'autore

*   **Stato:** **accettato** (autore, 2026-12-30), con una prova generale prima dell'app vera. **Chiave vera creata e APK firmato il 2026-12-31** (sezione "Esito con la chiave vera"). **APK definitivo dal commit pubblico firmato, installato e provato il 2027-01-01** (sezione "APK definitivo e prova sul telefono"): è il file della release `v0.9.0-beta`
*   **Data:** 2026-12-30
*   **Aggiorna:** `docs/design.md`, file 27 (`release.yml` con la chiave nei secret di GitHub) e file 19 (firma da variabili d'ambiente)
*   **Fonti:** [apksigner](https://developer.android.com/tools/apksigner) e il suo `--help` (build-tools 36.1.0), [firma dell'app](https://developer.android.com/studio/publish/app-signing), [schema di firma v3](https://source.android.com/docs/security/features/apksigning/v3), [verifica degli sviluppatori](https://developer.android.com/developer-verification)

## Decisione

1.  **La chiave sta fuori dal repository e mai su GitHub.** Dove stanno la chiave e le copie non si scrive in nessun file pubblico. Se si perde, gli aggiornamenti non si installano più sopra la versione vecchia: servono copie di riserva.
2.  **Gradle non sa niente della firma.** Compila `app-release-unsigned.apk`; poi l'autore firma con `apksigner`, che chiede la password nella sua finestra. Nessuna password in file, variabili, chat o CI.
3.  **`release.yml` non serve più** e non si crea. Dei suoi compiti:

    | Compito | Dove va |
    |---|---|
    | Firma | sul PC, a mano |
    | Generare e verificare i video | c'è già: lavoro `video` di `ci.yml`, a mano o alla release |
    | Permessi con `apkanalyzer` e `fdroid scanner` | due passi in più in `ci.yml`, sull'APK non firmato. Restano in CI, come chiede `CONSTRAINTS.md`. Aggiunti il 2026-12-30 |
    | Pubblicare | a mano, con il sì dell'autore (CANCELLO 4): APK firmato, video provati alla TV e impronte SHA-256 |

4.  **L'impronta del certificato si scrive nel README,** così chi scarica può controllare. Nel certificato c'è solo il nome del progetto, nessun dato personale.

## Come si crea la chiave e si firma (dopo la LG, li lancia l'autore)

In una finestra **PowerShell normale**, non nella chat. La password si scrive lì e non si vede.

**1. Preparare la finestra.** Queste righe servono in ogni finestra nuova:

```powershell
$jdk = "<cartella del JDK 21>"
$env:JAVA_HOME = $jdk
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
$firma = "$env:ANDROID_HOME\build-tools\36.1.0\apksigner.bat"
$chiave = "<cartella della chiave, fuori dal repository>\<nome del file>"
$prova = "$env:USERPROFILE\.android\debug.keystore"
cd "<cartella del progetto>"
```

**2. Creare la chiave, una volta sola.** La cartella sta fuori dal repository e ci resta:

```powershell
mkdir (Split-Path $chiave) -Force
Copy-Item $prova (Split-Path $chiave)
& "$jdk\bin\keytool.exe" -genkeypair -keystore $chiave -alias <alias> -keyalg RSA -keysize 4096 -validity 10000 -dname "CN=tv-nits-meter"
```

`keytool` sta per ultimo: incollando tutto insieme, una riga dopo di lui finirebbe nella richiesta della password (ordine corretto il 2026-12-31). La seconda riga copia anche la **chiave di prova** (`debug.keystore`): senza, il passaggio qui sotto non si può fare e le misure sul telefono si perdono.

**3. Copie di riserva, e la prova che si aprono.** Per ogni copia, al posto di `<copia>` il percorso del file:

```powershell
& "$jdk\bin\keytool.exe" -list -keystore $chiave
& "$jdk\bin\keytool.exe" -list -keystore <copia>
```

Chiede la password. L'impronta SHA-256 deve essere **la stessa** ogni volta.

**4. Compilare e firmare:**

```powershell
git status --short        # non deve scrivere niente: se scrive qualcosa ci si ferma
.\gradlew :app:assembleRelease
mkdir out\release -Force
& $firma sign --ks $chiave --out out\release\tv-gamma-check-0.9.0-beta.apk app\build\outputs\apk\release\app-release-unsigned.apk
& $firma verify --verbose --print-certs out\release\tv-gamma-check-0.9.0-beta.apk
Get-FileHash out\release\tv-gamma-check-0.9.0-beta.apk
```

L'impronta del certificato e quella dell'APK vanno nel README, sezione "Install".

**5. Copia di passaggio, solo per il telefono dell'autore** (spiegata sotto). La password di `debug.keystore` è `android`, uguale per tutti:

```powershell
& $firma rotate --out out\release\linea --old-signer --ks $prova --new-signer --ks $chiave
& $firma sign --ks $prova --next-signer --ks $chiave --lineage out\release\linea --out out\release\passaggio-NON-PUBBLICARE.apk app\build\outputs\apk\release\app-release-unsigned.apk
```

**Provati in PowerShell il 2026-12-30 con chiavi finte:** `keytool`, `rotate`, le due firme e la verifica. Lì la password la passava uno script; **scritta a mano è provata dal 2026-12-31**, con `keytool` e con `apksigner sign`; dal 2027-01-01 anche con `rotate` (punto 5). Correzioni dalla terza revisione: prima mancavano la compilazione e la cartella `out\release`, e senza la cartella `apksigner` si fermava.

## Provare l'APK firmato sul telefono senza perdere le misure

**Il problema:** l'app sul telefono è firmata con la chiave di prova del PC. Android rifiuta un aggiornamento con un'altra firma, e disinstallare cancella le misure.

**Una copia di passaggio, mai pubblicata.** Lo schema di firma v3 permette di cambiare chiave se la vecchia garantisce per la nuova. La chiave di prova ce l'abbiamo (`~/.android/debug.keystore`).

1.  Copia di tutti i file dell'app sul PC, con le impronte.
2.  `apksigner rotate` crea il passaggio "chiave di prova → chiave vera". L'autore scrive la password.
3.  Lo stesso APK si firma con tutte e due le chiavi e quel passaggio: è la **copia di passaggio**. `adb install -r`: se Android la rifiuta, l'app vecchia e le misure restano dove sono, e ci si ferma.
4.  Sopra si installa l'**APK vero**, firmato solo con la chiave nuova: è il file che si pubblica.
5.  Controllo: le TV e le misure di prima ci sono ancora, poi una misura.

**Provato con una copia finta** (sezione "Prova generale"): il telefono accetta i passi 3 e 4 e i dati restano. Sull'app vera è riuscito il 2027-01-01 (sezione "APK definitivo e prova sul telefono").

**Conseguenze sul telefono dell'autore:**

*   **Claude non può più leggere i file dell'app con `adb`:** l'APK di release non lo permette. Le misure si esportano dall'app. Per questo **la LG si misura prima**, con l'app di oggi.
*   Le build di prova non si installano più sopra. Da quel momento prendono un identificativo a parte (`.debug`) e diventano una seconda app, con misure separate.

**Alternative scartate:** disinstallare (si perdono le misure nell'app, e non c'è un modo di rimetterle); un secondo utente del telefono (stesso identificativo, stessa firma richiesta: NON VERIFICATO); un emulatore (non ha una fotocamera RAW, non misura).

## Prova generale, prima dell'app vera (autore, 2026-12-30)

Sul Find X9, con una **copia finta** dell'app: identificativo `io.github.sr3diaz.tvnitsmeter.provafirma`, dati finti, chiave di prova usa e getta creata nella cartella temporanea. L'app vera non si tocca. Regole scritte prima:

1.  Copia finta firmata con la chiave di prova del PC, con dati finti dentro.
2.  Sopra, la copia di passaggio (chiave di prova → chiave usa e getta).
3.  Sopra, l'APK firmato solo con la chiave usa e getta.
4.  **PASS** se Android accetta i passi 2 e 3 e i dati finti sono ancora lì, identici, alla fine. **Se un passo fallisce ci si ferma.** I file dell'app vera devono restare identici, prima e dopo.
5.  Controprova: l'APK con la sola chiave nuova, messo direttamente sopra il passo 1, deve essere **rifiutato**. Se no la prova non dimostra che il passaggio serve.
6.  La copia finta si toglie solo con l'ok dell'autore.
7.  Dopo il passo 3 i file non si leggono con `adb`: i dati finti si guardano prima nell'app. Poi, sopra, va una build leggibile firmata con la stessa chiave nuova, solo per confrontare le impronte.

Preparata sul PC il 2026-12-30: APK firmati e verificati con `apksigner`, niente installato. La copia finta si compila con uno script a parte, senza toccare il progetto.

**Esito (2026-12-30, Oppo Find X9, Android 17): PASS.**

| Prova | Esito |
|---|---|
| Copia finta con la chiave di prova del PC, una TV e tre misure finte | installata |
| Controprova: sola chiave nuova, direttamente sopra | **rifiutata** (`INSTALL_FAILED_UPDATE_INCOMPATIBLE`), dati finti intatti |
| Copia di passaggio sopra | accettata, la TV finta c'è ancora |
| APK con la sola chiave nuova sopra | accettato, la TV finta e il permesso della fotocamera ci sono ancora |
| Build leggibile con la chiave nuova sopra, per le impronte | 4 file finti su 4 identici |
| File dell'app vera, prima e dopo | 49 su 49 identici |

*   Il passaggio usa `apksigner rotate`, poi `apksigner sign` con la chiave vecchia, `--next-signer` con quella nuova e `--lineage`, con le altre opzioni predefinite. Tutto con build-tools 36.1.0.
*   Dopo l'ultimo passo il telefono riconosce solo la chiave nuova e non tiene traccia della vecchia.
*   Lo stesso passaggio sull'app vera e con la chiave vera: **fatto il 2027-01-01**, riuscito. Le password qui le passava uno script; con la chiave vera le scrive l'autore (creazione e firma: fatto il 2026-12-31).
*   La copia finta è stata tolta dal telefono con l'ok dell'autore. La chiave usa e getta non serve più.

## Esito con la chiave vera (2026-12-31)

Punti 1–4 fatti quel giorno. Il punto 5 e il telefono sono stati fatti il 2027-01-01, con l'APK definitivo (sezione sotto).

**APK superato, mai pubblicato (2026-12-31):** la quarta revisione ha cambiato un testo dell'app, e il repository pubblico parte da un commit nuovo. L'APK si ricompila da lì e si rifirma con la stessa chiave. La tabella resta come prova della firma; l'impronta dell'APK da usare è quella del README.

| Controllo | Esito |
|---|---|
| Chiave | RSA a 4096 bit, nel certificato solo `CN=tv-nits-meter` |
| Copie di riserva | controllate: stesso SHA-256 del file e stessa impronta del certificato con `keytool -list` |
| Commit di partenza | `a5b7b74`, git pulito prima e dopo la compilazione |
| `apksigner verify` | valido, un solo firmatario, schema v3 (con minSdk 29 basta) |
| Impronta SHA-256 del certificato | `3618abc539100d9adcf9f8d8de5fbe4cd1ad6f0c5e4ae7152445d3f081c2fd3b`, la stessa della chiave |
| SHA-256 di `tv-gamma-check-0.9.0-beta.apk` | `fdab35238d77f9d70a92740213ccd349dc71542d0331052360f517d131f5c16b` (3.356.571 byte) |
| Contenuto | uguale all'APK non firmato, più i tre file della firma |
| Versione e identificativo | `0.9.0-beta`, `versionCode` 2, `io.github.sr3diaz.tvnitsmeter` |
| Permessi | solo CAMERA e VIBRATE; non è debuggable |

*   **Se il codice dell'app cambia, l'APK va ricompilato e rifirmato con la stessa chiave,** e nel README va aggiornata l'impronta dell'APK. Quella del certificato non cambia.
*   `apksigner` crea anche un file `.idsig`: non si pubblica.
*   Questo APK non è mai stato installato: al suo posto c'è quello definitivo.

## APK definitivo e prova sul telefono (fase 2B)

**Regole scritte il 2027-01-01, prima della firma, dell'installazione e della misura.**

**APK non firmato, compilato dal commit pubblico `f747650`** (git pulito prima e dopo, commit uguale a GitHub): SHA-256 `7f81acfa8a72ac5104b6990501602ddbce81ca88ea4266e474bd2b91d3df1b54`, 3.344.232 byte. Dentro c'è l'id `f747650`; versione `0.9.0-beta`, `versionCode` 2; permessi solo CAMERA e VIBRATE; non è debuggable, backup vietato; nessun percorso o dato personale trovato. L'APK firmato vecchio, da `a5b7b74`, ora si chiama `SUPERATO-...` e non si usa.

**Prima della misura, tutto PASS o ci si ferma:**

*   APK vero: un solo firmatario, certificato `3618abc5…81c2fd3b`, contenuto uguale al non firmato più i file della firma.
*   File dell'app copiati sul PC, tutti, con le impronte uguali una per una. Poi il passaggio.
*   Dopo la copia di passaggio e dopo l'APK vero: le TV e le misure di prima ci sono ancora, guardate dall'autore nell'app. Sul telefono c'è l'APK vero: stesso SHA-256.

**Misura di controllo.** Monitor S24F350: Gamma Modalità 2, Contrasto 75, Luminosità 100, Nitidezza 60, acceso da almeno 30 minuti; stanza buia; NVIDIA senza correzioni (gamma 1,00); 1920×1080 a 60 Hz, HDR e luce notturna spenti, nessuna notifica. Stesso video (SHA-256 `bb4b8739…25818ed69`) e stessi passi della misura da 2,295 (`docs/validation/monitor-2026-12-30-app.md`): "Prova i tempi" sul primo bianco fermo, poi la misura intera.

*   **PASS** solo se valgono tutte e tre:
    1.  misura intera: esito OK, 8 grigi su 8;
    2.  gamma media entro 0,05 da 2,295, cioè tra 2,245 e 2,345. È un limite solo per questa prova, non una soglia dell'app né un'accuratezza;
    3.  app uguale allo script sul CSV esportato dall'app: media, e per ogni grigio rapporto, gamma e assestamento (25 numeri). Limiti dell'ADR 0036: rapporti entro lo 0,01%, gamme entro 0,001.
*   **FAIL** in ogni altro caso: ci si ferma e si cerca la causa. Nessuna soglia cambia.
*   I tempi attesi sono 8,33 / 33,3 / 133 ms. Se l'app sceglie 10/40/120 si scrive e si continua.
*   "Prova i tempi" fallita: si ripete una volta. Una misura disturbata (notifica, video non partito, telefono toccato) si rifà, si scrive perché e non si cancella. Una misura non disturbata non si rifà per avere un numero migliore.

**Che cosa si può confrontare con l'APK di release.** `adb` non legge più i file dell'app: il CSV lo esporta l'autore dall'app, ed è il file intero, con ogni fotogramma. Lo script rifà quindi tutto il calcolo dai fotogrammi. **Non si può controllare** il passo prima, dal RAW alla media di ogni fotogramma: l'app non salva i RAW. Era così anche per la misura da 2,295. Il telefono può essere in un'altra posizione: la prova dice se il risultato torna, non quanto è ripetibile. Il CSV non scrive da quale APK viene: lo dicono lo SHA-256 dell'APK sul telefono e l'ora della misura.

**Da guardare, senza numeri:** la frase sotto "Segnala questo telefono su GitHub", in italiano e in inglese, con testo normale e grande: si legge tutta, non è tagliata. La pagina di GitHub non si apre.

### Esito (2027-01-01): PASS

**APK da pubblicare:** `tv-gamma-check-0.9.0-beta.apk`, 3.360.667 byte, SHA-256 `7acc525112db548500824d2a45e1e9df8c96eaf52bc5e37aece977e65a52d9b4`.

| Passo | Esito |
|---|---|
| Firma dell'APK vero, password scritta dall'autore | un solo firmatario, certificato `3618abc5…81c2fd3b`; 24 file su 24 uguali al non firmato, più i tre della firma |
| `rotate` e copia di passaggio | valide, dalla chiave di prova a quella vera; 24 file su 24 uguali |
| Copia dei file dell'app sul PC, prima di installare | 60 file su 60 identici |
| Copia di passaggio con `adb install -r` | accettata, niente disinstallato; permesso della fotocamera, quattro TV e misura più recente del monitor ancora lì, guardati dall'autore |
| APK vero, aperto dall'autore dal gestore file | installato come aggiornamento; sul telefono c'è lo stesso SHA-256 e solo la chiave vera |
| Dati dopo l'APK vero | quattro TV, guardate dall'autore; dopo la misura l'app elenca le tre misure riuscite del monitor |
| **Misura di controllo** | **PASS:** gamma media **2,297** (2,295 il 2026-12-30), 8 grigi su 8, tempi 8,33 / 33,3 / 133 ms, sfarfallio 0,0%, nessun avviso |
| App e script, dal CSV esportato dall'app | 25 numeri su 25 uguali |
| Frase sotto "Segnala" | si legge tutta in italiano e in inglese, a testo normale (1,0) e grande (2,0), con il telefono in orizzontale |

Gamma, rapporti e sfarfallio sono MISURATI. Impostazioni del monitor, gamma NVIDIA a 1,00 e 30 minuti di accensione sono dichiarati dall'autore; risoluzione, 60 Hz e luce notturna spenta sono letti da Windows. I pulsanti della misura e dell'esportazione li ha premuti Claude con `adb`, per non toccare il telefono. "Non disturbare" risultava spento: nessuna notifica vista.

**Un tentativo a vuoto, che non conta.** Alla prima misura il video non è partito: nel comando di Claude il percorso del file era nel formato sbagliato. L'app ha inquadrato il desktop, la cattura è stata fermata a mano e l'app ha risposto SINCRONIA_PERSA, senza numeri. Controllato che il video partisse, sono state rifatte la prova dei tempi e la misura. Il file della prova a vuoto è rimasto nell'app.

**Avvisi di Android installando dal gestore file** (Oppo Find X9, Android 17, in italiano), nell'ordine:

1.  "Apri con": App Market, "Installazione …", "Programma …" (nomi tagliati sullo schermo).
2.  "Autorizzazione necessaria": il telefono non è autorizzato a installare app sconosciute da questa origine. Pulsanti: Annulla, Impostazioni.
3.  "Installa app sconosciute", interruttore "Consenti da questa origine".
4.  "Aggiornare l'app?". Pulsanti: Annulla, Aggiorna.
5.  Google Play Protect, "Analisi dell'app consigliata": non ha mai visto questa app e propone di mandarla a Google. Pulsanti: Analizza l'app, Non installare l'app; più la voce "Altri dettagli", non aperta.
6.  Dopo l'analisi: "Questa app sembra sicura". Pulsanti: Installa, Non installare. Poi "App aggiornata".

Nessun blocco e nessun avviso sullo sviluppatore non verificato. L'APK è quindi già stato mandato a Google per l'analisi.

**NON VERIFICATO:** una prima installazione, su un telefono senza l'app; altri telefoni e altre versioni di Android; il download dal browser; che cosa c'è in "Altri dettagli" di Play Protect; la frase sotto "Segnala" in verticale; il passaggio dai RAW alle medie dei fotogrammi, che non si può ricontrollare.

## Controlli in CI (2026-12-30)

*   **Permessi:** l'elenco deve essere esattamente CAMERA e VIBRATE. È più severo di `CONSTRAINTS.md`, che chiede solo INTERNET assente.
*   **F-Droid:** fdroidserver 2.4.6 da PyPI, controllato con lo sha256, installato con `pipx`. Serve perché nessuno strumento già presente riconosce le librerie non libere. Lo scanner usa `dexdump` dell'SDK e, se non lo trova, si ferma con un errore (letto nel codice della 2.4.6).
*   Tutti e due leggono l'APK **non firmato**, lo stesso che poi si firma sul PC.
*   **Girati in CI il 2026-12-31, tutti e due verdi,** sull'APK compilato dal commit `f747650` (esecuzione 53047701814). Le classi dell'APK, guardate a mano con `dexdump`, sono solo dell'app, di Kotlin, di kotlinx.serialization e delle annotazioni di JetBrains.

## Da sapere: verifica degli sviluppatori di Google

Android sta introducendo l'obbligo di registrare le app con uno sviluppatore verificato, sui telefoni certificati. È partito il 30 settembre 2026 in Brasile, Indonesia, Singapore e Thailandia; nel resto del mondo arriva nel 2027 (le pagine di Google non danno tutte le stesse date). Senza registrazione l'app si installerebbe solo con `adb` o con una procedura avanzata. La registrazione usa la chiave di firma e, per la distribuzione completa, chiede l'identità dell'autore. **Per la beta non si fa niente; per dopo decide l'autore.**

## Limiti

*   La build non è riproducibile in modo dimostrato: chi scarica l'APK si fida di chi firma. F-Droid viene dopo (ADR 0020).
*   Se il PC è compromesso mentre si firma, lo è anche la chiave.
