# TV Gamma Check (tv-nits-meter)

An open-source Android app that checks the **SDR gamma** of a TV with the phone's rear camera, without a colorimeter.

[Italiano, in breve](#italiano-in-breve)

**Status: first beta, 0.9.0-beta** ([download](https://github.com/SR3Diaz/tv-nits-meter/releases/tag/v0.9.0-beta)). It has been tried with **one phone only** (Oppo Find X9) and on the few screens [listed below](#screens-tried). In this file, NOT VERIFIED means exactly that: nobody has checked it.

## What it does

A test video shows eight greys, from 90% to 20%, each between two whites. The app measures how much light each grey gives compared with white, and compares it with a curve you choose: **2.2**, **2.4** or **sRGB**.

Grey by grey, it says whether the screen is lighter than the reference, darker, or whether the difference **cannot be told apart from the reference**. Next to it you always see the range read in the four quarters of the measured area: if it is wide, the reading is uncertain.

It can also compare two measurements of the same TV, before and after you change a setting. It shows what changed, not whether it is better.

When a check fails (saturated pixels, weak signal, flicker, phone out of place, video not recognised), you get the reason and what to do, never a number. If only some greys fail, the app says "Partial reading" and how many it could read.

## What it does not do

- **It does not check colours.** It measures only how much light, never the tint. A TV can have the right curve and the wrong colours.
- **It does not give nits.** Without an instrument they would only be an estimate (ADR 0034).
- **It does not say how wrong it can be.** No instrument has checked the results. The test data are in [`docs/validation/`](docs/validation/), in Italian.
- **It does not calibrate the TV** and does not choose settings for you.
- **It does not measure HDR** in this version.
- **It does not measure the darkest shadows.** Below 20% the gamma is not measured: a good result does not guarantee the darkest shadows.

## What you need

- A phone with Android 10 or later. The rear camera must give RAW images, manual control and exposures up to 133 ms: the app checks this at start.
- A tripod or a steady stand, and a dark room.
- The test video, played the way you normally watch: the result is about player and TV together.
  - `12-gamma-sdr-apl.mp4`: HEVC, 4K, 10 bit. **Use this one.**
  - `12-gamma-sdr-h264.mp4`: H.264, Full HD, 8 bit, only if the TV cannot open the first. On the QN90A the 90% grey reads about 0.07 of gamma away from the HEVC video. About 0.02 of that comes from the exposure times; the rest has no known cause (`docs/validation/m5b.md`, A4; `docs/validation/limiti-del-metodo.md`).

**Warning: the videos contain flashes, at most 1.25 per second. If you have photosensitive epilepsy, do not look at the screen while they play.**

The app has no Internet permission, no Google services and no account. It asks only for the camera and for vibration.

## Install

The [release page](https://github.com/SR3Diaz/tv-nits-meter/releases/tag/v0.9.0-beta) holds five files: the APK, the two videos, [`LICENSE`](LICENSE) and [`THIRD-PARTY.md`](THIRD-PARTY.md).

1. **Download the app:** `tv-gamma-check-0.9.0-beta.apk`, from the [release page](https://github.com/SR3Diaz/tv-nits-meter/releases/tag/v0.9.0-beta). It is not on Google Play.
2. **Download the video** you need, from the same page. Copy it to a USB stick, or to the player you normally use.
3. **Check the files** (optional, but a good habit). In Windows PowerShell: `Get-FileHash <file>`. The result must match this table:

   | File | SHA-256 |
   |---|---|
   | `tv-gamma-check-0.9.0-beta.apk` | `7acc525112db548500824d2a45e1e9df8c96eaf52bc5e37aece977e65a52d9b4` |
   | `12-gamma-sdr-apl.mp4` | `bb4b8739abf695c620dde148819a978ba7af43458e60ebe1a72f76e25818ed69` |
   | `12-gamma-sdr-h264.mp4` | `717da200ee675221bdcc15e2b96196ae75d6dbf02c47c86be3b104cc989872db` |

   SHA-256 of the signing certificate, for `apksigner verify --print-certs`: `3618abc539100d9adcf9f8d8de5fbe4cd1ad6f0c5e4ae7152445d3f081c2fd3b`. The APK is built from commit `f747650`.
4. **Open the APK on the phone.** On the Oppo Find X9 (Android 17), from the file manager, this is what came up, in order:
   - Android asked to allow installs from the file manager. Allow it, and turn the permission off again at the end.
   - It asked to confirm.
   - Google Play Protect said it had never seen this app and offered to **send it to Google for a security scan**. We accepted, and it answered that the app looks safe.

   **That was an update** of a copy already on the phone. A first installation, and a download from the browser: NOT VERIFIED. Names and steps change from phone to phone.
5. **Updates** go on top of the old version. Do not uninstall first: you would lose your measurements.

**If Android blocks the installation.** Google is introducing a check on who develops an app, and this app is **not registered** with it. According to Google's pages, it started on 30 September 2026 in Brazil, Indonesia, Singapore and Thailand and reaches the rest of the world in 2027. Those pages do not agree on whether it already covers apps downloaded outside the stores that take part. For apps that are not registered they describe two ways: a one-time "advanced flow" in the developer options, with a 24-hour wait, or `adb`. Sources, read on 2026-12-31: [guide](https://developer.android.com/developer-verification/guides), [Android blog](https://android-developers.googleblog.com/2026/06/android-developer-verification.html), [Android Help](https://support.google.com/android/answer/17065026), [advanced flow](https://support.google.com/android/answer/17588095). On the Find X9 this check did not show up (2027-01-01). The two ways: NOT VERIFIED on a phone.

## How to use it

1. Leave the TV on for 30 minutes and make the room dark.
2. On the TV choose the picture mode to check. Turn off energy saving, the ambient light sensor and dynamic contrast. Write down your settings.
3. In the app add your TV and write the name of the picture mode.
4. Pause the video on the **first white rectangle**, after about 33 seconds. Put the phone on the stand, parallel to the screen, with the lens about 2 cm from the centre of the rectangle. Nothing may touch the screen.
5. Press **Measure the gamma**, then **Test the times**, with the video still paused. In about 6 seconds the app chooses the exposure times suited to the TV.
6. Go back to the start of the video, press **Start the capture**, then Play on the TV. It takes about 3 minutes. Do not touch the phone.
7. Read the result. **Export the CSV before you leave the result screen:** the app has no list of old measurements, so you cannot open it again later.

For a before / after, change one setting and measure again without moving the phone. Use the same video and leave "Use the same times" ticked.

**What the exported CSV contains:** date and time, brand and model of the phone, Android version, camera ID, a random code for the TV, the picture mode **as you typed it**, which video, the exposure times and light values of every frame, and the results. The name you gave the TV is not in it. Read it before you share it.

**"Report this phone on GitHub":** opening the page already sends brand, model, Android version and camera data to GitHub, before you submit. You can read them first in the app, under "Show camera details".

**Measurements live only inside the app: uninstalling it deletes them.** The app asks Android not to back them up or move them to another phone. According to the Android documentation, some phones may ignore this for direct phone-to-phone transfers: NOT VERIFIED.

## Screens tried

One phone for all of them: Oppo Find X9. The gamma depends on the settings of that evening: it says nothing about other TVs of the same model.

| Screen | Read by | What happened | Data |
|---|---|---|---|
| Samsung QN90A (TV) | **the app**, and the script | Full measurement, same numbers as the script | `docs/validation/m5b.md`, A3 |
| LG 42LA620S (TV, 2013) | **the app**, and the script | It flickers: with the backlight at 80 the app picked the second set of exposures by itself. Full measurement, same numbers as the script. Changing the TV's gamma setting from 2.4 to 2.2 moved the average from 2.44 to 2.28 | `docs/validation/m5b.md`, LG |
| Samsung S24F350 (PC monitor, 60 Hz) | **the app**, and the script | At Contrast 75: full measurement, same numbers as the script. At Contrast 100: the app rejected it. It had also rejected it on an earlier evening: Gamma Mode 1 with Contrast 100 gives the same result, but the settings of that evening were not written down | `docs/validation/monitor-2026-12-22.md`, `docs/validation/monitor-2026-12-30-app.md` |

"The script" is the project's Python analysis, run on the PC on images from the same phone.

## Limits

- **One phone.** On other phones nothing has been tried: NOT VERIFIED.
- **Slow flicker is an open problem.** The app has two sets of exposures: 8.33 / 33.3 / 133 ms, for flicker at 120 Hz and its multiples, and 10 / 40 / 120 ms, for 100 Hz ([ADR 0058](docs/adr/0058-scala-scelta-con-prova-breve.md)). Strong flicker is rejected. At other rates, flicker in step with the exposures can go unnoticed and the number can be wrong.
- **Phone out of place:** on one TV the app rejected the measurement when a thin strip of the measured area was off the white rectangle, and with the edge just outside the area the average moved by 0.005 (`docs/validation/m5b.md`, LG). Smaller errors can still lower the gamma without being rejected: up to about 0.08, in a simulation (`docs/validation/limiti-del-metodo.md`). That range on a real TV: NOT VERIFIED.
- **Small differences mean little.** The brackets show only the differences inside the measured area, not everything that can go wrong. Do not take seriously differences below 2% of light (`docs/validation/limiti-del-metodo.md`).
- **The 90% grey is the least certain.** In a before / after, a change below 1% of light there can come from the camera (`docs/validation/limiti-del-metodo.md`).
- **VA panels:** dark greys can read lighter than they look from the front (`docs/validation/limiti-del-metodo.md`).
- **LCDs with a high black level:** a gamma below 2.4 can be normal (`docs/validation/limiti-del-metodo.md`).
- **One kind of scene.** The result is about a scene of medium brightness. With very dark or very bright scenes the TV can behave differently.
- **The average alone can mislead.** On our eight greys sRGB averages about 2.16, close to 2.2. Look at the greys one by one.
- **TalkBack:** NOT VERIFIED.

## PC monitors

We have tried **one monitor only**, so we cannot promise anything about others. The method is the same, but on a PC more things can distort the result without the app noticing.

**First, check that Contrast does not crush the light tones.** If white and the 90% grey look the same, lower the monitor's Contrast until you can tell them apart, then measure. If they give almost the same light, the app cannot recognise the video and rejects the measurement. On ours, at Contrast 100 the 90% grey gave 94% of the light of white and the app rejected it; at 75 it gave 79% and the app accepted it (`docs/validation/monitor-2026-12-30-app.md`). The right value on your monitor may be different.

| What | Why it matters | What to do |
|---|---|---|
| Full or limited range | If graphics card and monitor disagree, dark greys are crushed or black turns grey | Same choice in the driver and in the monitor. The player must convert the levels correctly too |
| Colour management | An ICC profile or a calibration loaded in the graphics card changes the curve. Some players apply it, others do not | Write down profile and player. Turn off night light, driver filters and adaptive contrast |
| Windows HDR | With HDR on, Windows shows SDR content with a curve of its own | Measure with HDR off |
| 60, 144 or 165 Hz | If the light changes during a frame, the shortest exposure can read more or less than it should | Start from 120 or 240 Hz if you have them. Turn off variable refresh rate |
| PWM flicker | Some monitors dim by switching the light on and off | Measure at high brightness. Repeat and compare |
| Local dimming, overdrive, blur reduction | They change the light while the grey is on screen | Turn them off, or write them down |
| Small screen | The rectangle is smaller, so it is easier to miss the centre | Lens well centred, video full screen |

## How it works

The camera does not know how much light it sees in absolute terms. At a fixed exposure, though, the value of the RAW pixels grows in proportion to the light. The app uses it only for **ratios** between a grey and the two whites next to it, so no calibration is needed.

Details, in Italian: [`docs/design-m5b.md`](docs/design-m5b.md), the decisions in [`docs/adr/`](docs/adr/) and the project rules in [`CONSTRAINTS.md`](CONSTRAINTS.md).

## Build it yourself

**The app.** You need JDK 21 and the Android SDK with platform 37, with `ANDROID_HOME` set. Gradle downloads the rest.

```
./gradlew :core:build :app:assembleDebug
```

On Windows: `.\gradlew`. The APK is `app/build/outputs/apk/debug/app-debug.apk`. It has a different signature from the released one, so neither can update the other.

**One video.** You need Python 3.14 and an ffmpeg with `libx265` (`libx264` for the H.264 video) on the PATH. Tried with ffmpeg 9.

```
pip install -r patterns/requirements-dev.txt
python patterns/gen.py --manifest patterns/manifest.json --out out/ --only 12-gamma-sdr-apl.mp4
python patterns/verify.py --manifest patterns/manifest.json --only 12-gamma-sdr-apl.mp4 out/
```

Without `--only` it makes all twelve videos, which takes hours. With another ffmpeg version the file can have a different SHA-256 and still pass the check.

## Written with AI

Code and documents are written with AI (Claude). The author does not program: they set the goals, try the app on their own phone and screens, and approve every step.

## Licence

App, scripts and documents: GPLv3. See [`LICENSE`](LICENSE). Software by others inside the app: [`THIRD-PARTY.md`](THIRD-PARTY.md).

The test videos on the release page: [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) (CC BY 4.0). You can copy, change and share them, also in other projects, if you credit "TV Gamma Check, SR3Diaz" and link this repository.

---

## Italiano, in breve

App Android open source che controlla la **gamma SDR** di una TV con la fotocamera posteriore del telefono, senza colorimetro. Un video mostra otto grigi, ognuno tra due bianchi: l'app misura quanta luce fa ogni grigio rispetto al bianco e la confronta con 2,2, 2,4 o sRGB, grigio per grigio.

**Non controlla i colori, non dà i nits, non misura l'HDR e non regola la TV.** **Sotto il 20% la gamma non viene misurata:** un buon risultato non garantisce le ombre più scure. Nessuno strumento ha controllato i risultati. I dati delle prove sono in [`docs/validation/`](docs/validation/).

**Stato: prima beta, 0.9.0-beta.** APK e video sono nella [pagina della release](https://github.com/SR3Diaz/tv-nits-meter/releases/tag/v0.9.0-beta); le impronte SHA-256 per controllarli sono nella tabella in "Install", qui sopra.

**Installazione:** apri l'APK sul telefono. Sul Find X9, dal gestore file, Android ha chiesto di permettere le installazioni da quell'app (alla fine togli il permesso) e poi la conferma. Google Play Protect non aveva mai visto l'app e ha proposto di **mandarla a Google per l'analisi**: abbiamo accettato, e ha risposto che sembra sicura. Era un **aggiornamento**: la prima installazione e il download dal browser sono NON VERIFICATI. Gli aggiornamenti si installano sopra: non disinstallare prima, perderesti le misure.

**Come si usa:** TV accesa da 30 minuti e stanza buia; telefono fermo su un supporto, a circa 2 cm dal primo rettangolo bianco, con il video in pausa; **Prova i tempi**; video all'inizio, **Avvia la cattura**, poi Play. Le istruzioni complete sono nell'app, in italiano. **Esporta il CSV prima di uscire dal risultato:** l'app non ha un elenco delle misure vecchie, quindi dopo non puoi riaprirlo. Se disinstalli l'app le misure si perdono.

**Il CSV esportato contiene** data e ora, marca e modello del telefono, versione di Android e il nome della modalità come l'hai scritto: leggilo prima di condividerlo. **Se premi "Segnala questo telefono su GitHub",** marca, modello, versione di Android e dati della fotocamera vengono mandati a GitHub già aprendo la pagina.

**Provata con un solo telefono,** l'Oppo Find X9. Schermi: Samsung QN90A e LG 42LA620S con l'app; un solo monitor, Samsung S24F350, con l'app: misura riuscita a Contrasto 75, rifiutata a 100 (`docs/validation/monitor-2026-12-30-app.md`). Sugli altri schermi e telefoni non promettiamo niente. Sui monitor controlla prima che il Contrasto non renda uguali il bianco e i grigi chiari.

**Attenzione: i video contengono lampi, al massimo 1,25 al secondo.** Se soffri di epilessia fotosensibile non guardare lo schermo mentre scorrono.

**Non fidarti degli scarti piccoli:** sotto il 2% di luce non vanno presi sul serio, perché le parentesi mostrano solo le differenze dentro la zona misurata. Il grigio al 90% è il meno sicuro: nel prima / dopo, lì un cambio sotto l'1% può venire dalla fotocamera. Un telefono poco fuori posto può abbassare la gamma senza essere rifiutato (simulazione, fino a circa 0,08). Sui pannelli VA i grigi scuri possono risultare più chiari di come si vedono di fronte. Su una LCD con il nero alto una gamma sotto 2,4 può essere normale. Dati in `docs/validation/limiti-del-metodo.md`.

Lo sfarfallio lento della TV è un problema aperto: con ritmi diversi da 100 e 120 Hz il numero può essere sbagliato senza che l'app se ne accorga. Codice e documenti sono scritti con l'IA; l'autore non programma. App e documenti sono GPLv3, i video CC BY 4.0.
