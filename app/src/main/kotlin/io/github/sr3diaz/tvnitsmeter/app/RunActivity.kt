package io.github.sr3diaz.tvnitsmeter.app

import android.app.Activity
import android.content.Intent
import android.content.pm.ActivityInfo
import android.content.res.Configuration
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.ImageFormat
import android.graphics.Paint
import android.hardware.camera2.CameraAccessException
import android.hardware.camera2.CameraCaptureSession
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraDevice
import android.hardware.camera2.CameraManager
import android.hardware.camera2.params.OutputConfiguration
import android.hardware.camera2.params.SessionConfiguration
import android.hardware.display.DisplayManager
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.HandlerThread
import android.os.VibrationEffect
import android.os.Vibrator
import android.util.Size
import android.view.Display
import android.view.Gravity
import android.view.SurfaceHolder
import android.view.SurfaceView
import android.view.View
import android.view.WindowManager
import android.widget.Button
import android.widget.CheckBox
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.ScrollView
import android.widget.TextView
import io.github.sr3diaz.tvnitsmeter.core.BeforeAfter
import io.github.sr3diaz.tvnitsmeter.core.Calibration
import io.github.sr3diaz.tvnitsmeter.core.Capture
import io.github.sr3diaz.tvnitsmeter.core.Csv
import io.github.sr3diaz.tvnitsmeter.core.ExposureLadder
import io.github.sr3diaz.tvnitsmeter.core.Frame
import io.github.sr3diaz.tvnitsmeter.core.Gamma
import io.github.sr3diaz.tvnitsmeter.core.GammaScale
import io.github.sr3diaz.tvnitsmeter.core.Manifest
import io.github.sr3diaz.tvnitsmeter.core.Reason
import io.github.sr3diaz.tvnitsmeter.core.ScaleProbe
import io.github.sr3diaz.tvnitsmeter.core.Segmenter
import io.github.sr3diaz.tvnitsmeter.core.Session
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter
import java.util.concurrent.Executor

/**
 * Cattura (design, file 24): Calibra, Misura o Controllo con schermo di riferimento, scelti in [MainActivity]. Prima
 * l'anteprima della camera con il rettangolo della zona di misura (sezione 4), la lista di controllo della marca,
 * l'avviso di fotosensibilità e la durata; durante la cattura barra del segnale e avvisi; alla fine core decide
 * tutto ([Capture]) e qui si salva il CSV, si aggiorna la sessione e si vibra se la cattura non è riuscita. Nella gamma
 * la prima cattura è la prova breve che sceglie i tempi (ADR 0058), se non si usano quelli di una misura di prima.
 */
class RunActivity : Activity(), SurfaceHolder.Callback {
    private val cameraThread = HandlerThread("camera").apply { start() }
    private val camera = Handler(cameraThread.looper)

    private lateinit var manager: CameraManager
    private lateinit var chars: CameraCharacteristics
    private lateinit var manifest: Manifest
    private lateinit var origin: Csv.Origin
    private lateinit var store: Store
    private lateinit var start: Button
    private lateinit var stop: Button
    private lateinit var confirm: CheckBox
    private lateinit var sameScale: CheckBox
    private lateinit var signal: ProgressBar
    private lateinit var hint: TextView
    private lateinit var cameraId: String
    private lateinit var previewSize: Size
    private lateinit var surface: SurfaceView
    private lateinit var overlay: View
    private lateinit var cover: TextView
    private lateinit var status: TextView
    private lateinit var texts: ScrollView

    private lateinit var mode: String
    private lateinit var tvId: String
    private var pictureMode = ""
    private var sequence: Manifest.Sequence? = null
    /** Video della gamma SDR: niente calibrazione e scala di tempi sua (ADR 0024 e 0036). */
    private val gamma get() = sequence?.id == Gamma.VIDEO_ID
    private var referenceNits = 0.0
    private var provenance = ""

    /** Esito dell'ultima cattura, solo thread principale: passa alla schermata ricreata quando il telefono è girato. */
    private var lastOutcome: String? = null

    /** Quello che passa alla schermata ricreata. [sameScale]: la casella, null se non c'era. */
    private class Kept(val outcome: String?, val scale: GammaScale?, val sameScale: Boolean?)

    // Toccati solo dal thread della camera.
    private var device: CameraDevice? = null
    private var opening = false
    private var capture: RawCapture? = null

    // Scritti dal thread principale, letti anche da quello della camera.
    @Volatile private var resumed = false
    @Volatile private var surfaceReady = false

    /** Tempi della prossima misura della gamma; null: prima serve la prova breve (ADR 0058). */
    @Volatile private var scale: GammaScale? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        manager = getSystemService(CameraManager::class.java)
        store = Store(filesDir)
        cameraId = intent.getStringExtra(EXTRA_CAMERA) ?: return finish()
        tvId = intent.getStringExtra(EXTRA_TV) ?: return finish()
        mode = intent.getStringExtra(EXTRA_MODE)?.takeIf { it in setOf(MODE_CALIBRATION, MODE_MEASUREMENT, MODE_CROSS_CHECK) } ?: return finish()
        chars = manager.getCameraCharacteristics(cameraId)
        val manifestText = assets.open("manifest.json").bufferedReader().use { it.readText() }
        manifest = Manifest.parse(manifestText)
        // niente caratteri di controllo (core li rifiuta): Build.MODEL e gli altri arrivano dal produttore
        val clean = { s: String -> s.filterNot { it.isISOControl() } }
        origin = Csv.Origin(
            clean(Build.MANUFACTURER), clean(Build.MODEL), clean("${Build.VERSION.RELEASE} (API ${Build.VERSION.SDK_INT})"),
            clean(cameraId), Manifest.sha256(manifestText),
        )
        when (mode) {
            MODE_CALIBRATION -> sequence = manifest.sequence(VIDEO_CALIBRATION)
            MODE_MEASUREMENT -> {
                pictureMode = intent.getStringExtra(EXTRA_PICTURE_MODE)?.takeIf { it.isNotBlank() } ?: return finish()
                sequence = manifest.sequence(intent.getIntExtra(EXTRA_VIDEO, 0).takeIf { it in setOf(VIDEO_HDR10, VIDEO_SDR, Gamma.VIDEO_ID) } ?: return finish())
            }
            else -> {
                referenceNits = intent.getDoubleExtra(EXTRA_REFERENCE_NITS, 0.0).takeIf { it > 0 && it.isFinite() } ?: return finish()
                provenance = intent.getStringExtra(EXTRA_PROVENANCE) ?: return finish()
            }
        }
        val map = chars[CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP] ?: return finish()
        val raw = map.getOutputSizes(ImageFormat.RAW_SENSOR).maxBy { it.width.toLong() * it.height }
        // shortcut: la zona si disegna sull'anteprima elaborata, che può differire dal RAW per il ritaglio della
        // correzione ottica di pochi pixel; per mirare basta, se serve più precisione si usa SENSOR_INFO_PRE_CORRECTION_ACTIVE_ARRAY_SIZE.
        // Senza un'anteprima con la forma del RAW si prende la più grande: il rettangolo è solo indicativo (non sul Find X9).
        val sizes = map.getOutputSizes(SurfaceHolder::class.java).filter { it.width <= MAX_PREVIEW && it.height <= MAX_PREVIEW }
        previewSize = sizes.filter { it.width.toLong() * raw.height == it.height.toLong() * raw.width }
            .maxByOrNull { it.width.toLong() * it.height } ?: sizes.maxBy { it.width.toLong() * it.height }

        // SurfaceView ruota da sola l'immagine; se la rotazione relativa è di 90°, i lati del sensore si scambiano sullo schermo.
        val rotation = getSystemService(DisplayManager::class.java).getDisplay(Display.DEFAULT_DISPLAY).rotation * 90
        val swap = ((chars[CameraCharacteristics.SENSOR_ORIENTATION] ?: 0) + rotation) % 180 != 0
        val zone = Frame.zone(raw.width, raw.height)
        val zx = zone.width.toFloat() / raw.width
        val zy = zone.height.toFloat() / raw.height
        val aspect = if (swap) previewSize.height.toFloat() / previewSize.width else previewSize.width.toFloat() / previewSize.height

        surface = SurfaceView(this)
        surface.holder.setFixedSize(previewSize.width, previewSize.height)
        surface.holder.addCallback(this)
        overlay = ZoneOverlay(this, if (swap) zy else zx, if (swap) zx else zy)
        val calibration = Session.calibrationFor(tvId)
        val needsCalibration = mode != MODE_CALIBRATION && !gamma && calibration == null
        val dp = resources.displayMetrics.density
        // niente regione che TalkBack legge da sola: il contatore dei frame cambia circa 11 volte al secondo;
        // si legge solo l'esito finale (endCapture)
        status = text(if (needsCalibration) missingCalibration() else "").apply { if (text.isEmpty()) visibility = View.GONE }
        hint = text("").apply {
            visibility = View.GONE
            setTextColor(getColor(R.color.warning))
            accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_POLITE
        }
        signal = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply {
            max = 100
            contentDescription = getString(R.string.signal_description)
        }
        confirm = CheckBox(this).apply {
            setText(R.string.checklist_confirm)
            setTextAppearance(android.R.style.TextAppearance_DeviceDefault_Medium)
            minimumHeight = (48 * dp).toInt()
            visibility = if (mode == MODE_CALIBRATION) View.VISIBLE else View.GONE
            setOnCheckedChangeListener { _, checked -> start.isEnabled = checked }
        }
        sameScale = CheckBox(this).apply {
            setTextAppearance(android.R.style.TextAppearance_DeviceDefault_Medium)
            minimumHeight = (48 * dp).toInt()
            visibility = View.GONE
        }
        start = Button(this).apply {
            setText(R.string.start_capture)
            // nella gamma si accende dopo aver cercato una misura di prima
            isEnabled = !needsCalibration && mode != MODE_CALIBRATION && !gamma
            setOnClickListener {
                isEnabled = false
                confirm.isEnabled = false
                sameScale.isEnabled = false
                // girare il telefono ricrea la schermata e interrompe la cattura: fino alla fine resta com'è adesso
                requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_LOCKED
                // vale se la schermata viene ricreata lo stesso; a fine cattura arriva l'esito vero
                lastOutcome = listOfNotNull(outcomeText(Reason.INTERROTTA), reasonAction(Reason.INTERROTTA)).joinToString("\n")
                camera.post(::startCapture)
            }
        }
        stop = Button(this).apply {
            setText(R.string.stop_capture)
            isEnabled = false
            setOnClickListener { camera.post { capture?.stop(null) } }
        }
        val title = TextView(this).apply {
            setTextAppearance(R.style.TextAppearance_TvNitsMeter_Heading)
            isAccessibilityHeading = true
            text = when (mode) {
                MODE_CALIBRATION -> getString(R.string.run_calibration)
                MODE_MEASUREMENT -> if (gamma) getString(R.string.gamma_title, pictureMode)
                else getString(R.string.run_measurement, if (sequence?.id == VIDEO_SDR) "SDR" else "HDR10", pictureMode)
                else -> getString(R.string.run_cross_check)
            }
        }
        val info = text(instructions())
        val pad = (16 * dp).toInt()
        fun column(vararg views: View) = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(pad, pad / 2, pad, pad / 2)
            for (v in views) addView(v, LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT).apply {
                topMargin = pad / 2
            })
        }
        // Avvia e Ferma restano sempre sullo schermo; il testo sopra scorre, con lo stato per primo
        val buttons = LinearLayout(this).apply {
            for (b in listOf(start, stop)) addView(b, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.MATCH_PARENT, 1f))
        }
        texts = ScrollView(this).apply {
            addView(column(title, hint, status, sameScale, info, confirm))
            isScrollbarFadingEnabled = false // si vede che il testo continua
        }
        val preview = FrameLayout(this).apply { contentDescription = getString(R.string.preview_description) }
        preview.addView(surface)
        preview.addView(overlay)
        // durante la cattura la camera manda solo il RAW e l'anteprima resta sull'ultima immagine: lo si dice sopra
        cover = text(getString(R.string.preview_frozen)).apply {
            gravity = Gravity.CENTER
            setPadding(pad, pad, pad, pad)
            setBackgroundColor(getColor(R.color.preview_cover))
            accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_POLITE
            visibility = View.GONE
        }
        preview.addView(cover, FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT))
        // L'anteprima e il rettangolo hanno le proporzioni del sensore, il più grandi possibile.
        preview.addOnLayoutChangeListener { v, _, _, _, _, _, _, _, _ ->
            val w = minOf(v.width, (v.height * aspect).toInt())
            val h = (w / aspect).toInt()
            for (child in listOf(surface, overlay)) {
                val p = child.layoutParams as FrameLayout.LayoutParams
                if (p.width != w || p.height != h) child.layoutParams = FrameLayout.LayoutParams(w, h, Gravity.CENTER)
            }
        }
        // in orizzontale il testo sta di fianco e prende tutta l'altezza: sotto l'anteprima gli resterebbero due righe
        val wide = resources.configuration.orientation == Configuration.ORIENTATION_LANDSCAPE
        fun LinearLayout.share(view: View) = addView(
            view,
            if (orientation == LinearLayout.HORIZONTAL) LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.MATCH_PARENT, 1f)
            else LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f),
        )
        val main = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            share(preview)
            if (!wide) share(texts)
            addView(column(signal, buttons), LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT))
        }
        val root = LinearLayout(this).apply {
            setBackgroundColor(Color.BLACK)
            share(main)
            if (wide) share(texts)
        }
        setContentView(root)
        applySystemBarInsets(root)
        val kept = lastNonConfigurationInstance as? Kept
        lastOutcome = kept?.outcome
        lastOutcome?.let(::say)
        if (gamma) Thread {
            val next = ScaleProbe.next(store.gammaCsv(), tvId, pictureMode)
            runOnUiThread { if (!isDestroyed) prepareGamma(next, kept) }
        }.start()
    }

    /**
     * Tempi della prossima misura (ADR 0058), decisi da core: quelli scelti dallo sfarfallio dell'ultima; se no, per una
     * misura "dopo", la casella con quelli di una di prima.
     */
    private fun prepareGamma(next: ScaleProbe.Next, kept: Kept?) {
        val (retry, earlier, sameTimes) = next
        scale = retry ?: kept?.scale
        if (earlier != null && retry == null) {
            sameScale.text = getString(R.string.same_scale, shownDate(earlier.date), earlier.pictureMode, scaleText(earlier.scale))
            sameScale.isChecked = kept?.sameScale ?: (scale == null && sameTimes)
            sameScale.visibility = View.VISIBLE
            if (sameScale.isChecked) scale = earlier.scale
            sameScale.setOnCheckedChangeListener { _, checked ->
                scale = earlier.scale.takeIf { checked }
                lastOutcome = null
                showScale()
            }
        }
        val why = retry?.let { listOfNotNull(getString(R.string.scale_retry), compareLost(earlier, it)).joinToString("\n\n") }
        if (lastOutcome == null) showScale(why) else labelStart()
        start.isEnabled = true
    }

    private fun labelStart() = start.setText(if (gamma && scale == null) R.string.start_probe else R.string.start_capture)

    /** Cosa fare adesso, per primo: la prova breve, o la misura con i tempi già scelti. Sotto, [why]: perché quei tempi. */
    private fun showScale(why: String? = null) {
        labelStart()
        val todo = scale?.let { getString(R.string.scale_ready, scaleText(it)) } ?: getString(R.string.probe_first, ScaleProbe.CAPTURE_S.toInt())
        say(listOfNotNull(todo, why).joinToString("\n\n"))
    }

    override fun onRetainNonConfigurationInstance(): Any =
        Kept(lastOutcome, scale, sameScale.isChecked.takeIf { sameScale.visibility == View.VISIBLE })

    /** La cattura non è partita: si torna a com'era prima di Avvia. */
    private fun notStarted() {
        lastOutcome = null
        requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED
    }

    private fun missingCalibration() =
        listOfNotNull(reasonText(Reason.CALIBRAZIONE_ASSENTE), reasonAction(Reason.CALIBRAZIONE_ASSENTE)).joinToString("\n")

    private fun text(value: String) = TextView(this).apply {
        setTextAppearance(android.R.style.TextAppearance_DeviceDefault_Medium)
        text = value
    }

    /** Lista di controllo della marca (solo in calibrazione), fotosensibilità, durata e inquadratura (design, file 24). */
    private fun instructions(): String {
        val parts = when (mode) {
            MODE_CALIBRATION -> listOf(
                getString(if (intent.getStringExtra(EXTRA_BRAND) == "Samsung") R.string.checklist_samsung else R.string.checklist_generic),
                getString(R.string.photosensitivity),
                getString(R.string.video_duration, limitS().toInt()),
                getString(R.string.aim_hint),
            )
            MODE_MEASUREMENT -> listOf(
                getString(if (gamma) R.string.gamma_aim else R.string.no_move),
                getString(R.string.photosensitivity),
                // nella gamma cosa fare col video lo dice lo stato in cima: prima la prova in pausa, poi la misura
                getString(if (gamma) R.string.gamma_duration else R.string.video_duration, limitS().toInt()),
                getString(R.string.aim_hint),
            )
            else -> listOf(getString(R.string.cross_hint, Capture.CROSS_CHECK_S.toInt()))
        }
        return parts.joinToString("\n\n")
    }

    /** Secondi dopo cui la cattura si ferma da sola: durata del video più 15 s, o i 5 s del controllo incrociato. */
    private fun limitS(): Double = sequence?.let { Segmenter.captureLimitS(manifest, it) } ?: Capture.CROSS_CHECK_S

    override fun onResume() {
        super.onResume()
        resumed = true
        openIfReady()
    }

    override fun onPause() {
        resumed = false
        camera.post(::close)
        super.onPause()
    }

    override fun onDestroy() {
        cameraThread.quitSafely()
        super.onDestroy()
    }

    override fun surfaceCreated(holder: SurfaceHolder) {
        surfaceReady = true
        openIfReady()
    }

    override fun surfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) = Unit

    override fun surfaceDestroyed(holder: SurfaceHolder) {
        surfaceReady = false
        camera.post(::close)
    }

    private fun openIfReady() {
        if (resumed && surfaceReady) camera.post(::open)
    }

    private fun open() {
        if (device != null || opening) return
        opening = true
        try {
            manager.openCamera(cameraId, object : CameraDevice.StateCallback() {
                override fun onOpened(cam: CameraDevice) {
                    opening = false
                    // l'app è andata in pausa mentre la camera si apriva
                    if (!resumed || !surfaceReady) return cam.close()
                    device = cam
                    startPreview(cam)
                }

                // prima si toglie la camera morta, poi si chiude la cattura: endCapture non deve riaprirci l'anteprima
                override fun onDisconnected(cam: CameraDevice) {
                    opening = false
                    if (device == cam) device = null
                    cam.close()
                    // con una cattura in corso l'esito lo scrive endCapture
                    capture?.stop(Reason.CAMERA_ERRORE, "disconnected") ?: cameraLost("disconnected")
                }

                override fun onError(cam: CameraDevice, error: Int) {
                    opening = false
                    if (device == cam) device = null
                    cam.close()
                    capture?.stop(Reason.CAMERA_ERRORE, "$error") ?: cameraLost("$error")
                }
            }, camera)
        } catch (e: CameraAccessException) {
            opening = false
            cameraLost(e.message ?: "${e.reason}")
        } catch (e: SecurityException) {
            // permesso tolto mentre l'app era aperta
            opening = false
            show(getString(R.string.camera_error, e.message ?: ""))
        }
    }

    /** Dice che la camera non c'è più. In pausa è normale (l'abbiamo chiusa noi o è di un'altra app) e non si dice niente. */
    private fun cameraLost(detail: String) {
        if (resumed && surfaceReady) show(getString(R.string.camera_error, detail))
    }

    private fun startPreview(cam: CameraDevice) = cameraCall(::cameraLost) {
        val target = surface.holder.surface
        val request = cam.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW).apply { addTarget(target) }.build()
        cam.createCaptureSession(
            SessionConfiguration(
                SessionConfiguration.SESSION_REGULAR,
                listOf(OutputConfiguration(target)),
                Executor { camera.post(it) },
                object : CameraCaptureSession.StateCallback() {
                    override fun onConfigured(s: CameraCaptureSession) {
                        // se intanto è partita la cattura, questa sessione è già stata sostituita
                        if (device == cam && capture == null) cameraCall(::cameraLost) { s.setRepeatingRequest(request, null, camera) }
                    }

                    override fun onConfigureFailed(s: CameraCaptureSession) {
                        // fallisce anche quando la camera è stata chiusa per una pausa: allora non è un errore
                        if (device == cam && capture == null) cameraLost("preview")
                    }
                },
            ),
        )
    }

    /** Chiudere il dispositivo chiude anche la sessione; una cattura in corso finisce come interrotta. */
    private fun close() {
        capture?.stop(Reason.INTERROTTA)
        device?.close()
        device = null
    }

    private fun show(text: String) = runOnUiThread { say(text) }

    private fun say(text: String) {
        status.text = text
        status.visibility = View.VISIBLE
    }

    /**
     * Sul thread della camera. Scala da core: in calibrazione con la stima nominale (k non c'è ancora), in misura e nel
     * controllo incrociato con la k della sessione (sezione 4, CUJ 4), nella gamma con i tempi scelti; se non ci sono
     * ancora parte la prova breve, che gira sui tempi di prima scelta.
     */
    private fun startCapture() {
        val cam = device ?: return runOnUiThread {
            start.isEnabled = true
            sameScale.isEnabled = true
            notStarted()
        }
        val cap = RawCapture(chars, camera)
        val calibration = Session.calibrationFor(tvId)
        val chosen = scale
        val probe = gamma && chosen == null
        val ladder = if (mode == MODE_CALIBRATION) {
            ExposureLadder.forCalibration(cap.fullScale, cap.aperture.toDouble(), cap.iso, null, cap.exposureRange, cap.minFrameNs)
        } else if (gamma) {
            ExposureLadder.forGamma(cap.exposureRange, cap.minFrameNs, chosen ?: GammaScale.HZ_120)
        } else {
            val k = calibration?.k ?: return runOnUiThread {
                say(missingCalibration())
                confirm.isEnabled = true
                notStarted()
            }
            ExposureLadder.forMeasurement(cap.fullScale, k, cap.exposureRange, cap.minFrameNs)
        }
        capture = cap
        runOnUiThread {
            stop.isEnabled = true
            cover.visibility = View.VISIBLE
            texts.scrollTo(0, 0) // lo stato è in cima
            status.accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_NONE // si riattiva per l'esito
        }
        val running = when {
            probe -> R.string.probe_running
            mode == MODE_CROSS_CHECK -> R.string.cross_running
            else -> R.string.capture_running
        }
        show(getString(running, 0))
        cap.start(
            cam, ladder,
            onFrame = { n -> showFrame(cap, ladder, calibration, getString(running, n)) },
            onEnd = { reason, detail -> if (probe) endProbe(cap, reason, detail) else endCapture(cap, calibration, reason, detail) },
        )
        camera.postDelayed({ cap.stop(null) }, ((if (probe) ScaleProbe.CAPTURE_S else limitS()) * 1000).toLong())
    }

    /** Barra del segnale e avvisi durante la cattura: solo indicazioni, i numeri li decide core alla fine. */
    private fun showFrame(cap: RawCapture, ladder: ExposureLadder.Ladder, calibration: Calibration?, text: String) {
        val f = cap.trace.last()
        val shortest = f.meta.exposureNs == ladder.exposureNs.min()
        val warnings = listOfNotNull(
            getString(R.string.hint_saturating).takeIf { Capture.saturating(f, ladder) },
            getString(R.string.hint_off_center).takeIf { mode == MODE_MEASUREMENT && !gamma && Capture.offCenter(f, calibration) },
        )
        runOnUiThread {
            status.text = text
            // la barra segue il gradino più corto: piena vuol dire vicino alla saturazione
            if (shortest) signal.progress = (f.fraction * 100).toInt().coerceIn(0, 100)
            // si riscrive solo quando cambia, così TalkBack legge l'avviso una volta
            val warning = warnings.joinToString("\n")
            if ((shortest || warnings.isNotEmpty()) && hint.text.toString() != warning) {
                hint.text = warning
                hint.visibility = if (warning.isEmpty()) View.GONE else View.VISIBLE
            }
        }
    }

    /** Fine della prova breve, sul thread della camera: la scala la sceglie core ([ScaleProbe]), niente CSV. */
    private fun endProbe(cap: RawCapture, stopReason: Reason?, detail: String?) {
        capture = null
        val r = ScaleProbe.choose(cap.trace.toList(), stopReason, cap.iso)
        if (r.scale == null) vibrate()
        val picked = r.scale
        val flicker = r.flicker
        val text = when {
            picked != null && flicker != null -> getString(R.string.probe_done, shownPercent(flicker, signed = false)) + "\n\n" + getString(R.string.scale_ready, scaleText(picked))
            r.reason == Reason.SINCRONIA_PERSA -> getString(R.string.probe_moving)
            else -> listOfNotNull(outcomeText(r.reason), detail, gammaAction(r.reason), getString(R.string.probe_again)).joinToString("\n")
        }
        runOnUiThread {
            scale = picked
            ended(text)
        }
        device?.let { if (resumed) startPreview(it) }
    }

    /** Cattura finita e si resta qui, sul thread principale: esito in cima e di nuovo pronti a partire. */
    private fun ended(text: String) {
        stop.isEnabled = false
        cover.visibility = View.GONE
        status.accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_POLITE
        lastOutcome = text
        say(text)
        texts.scrollTo(0, 0)
        labelStart()
        start.isEnabled = mode != MODE_CALIBRATION || confirm.isChecked
        confirm.isEnabled = true
        sameScale.isEnabled = true
        requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED // se il telefono è girato ricrea la schermata
    }

    /** Sul thread della camera: l'esito lo decide core ([Capture]), anche per una cattura vuota; qui si salva il CSV. */
    private fun endCapture(cap: RawCapture, calibration: Calibration?, stopReason: Reason?, detail: String?) {
        capture = null
        val trace = cap.trace.toList()
        val now = LocalDateTime.now()
        val kNominal = ExposureLadder.nominalK(cap.fullScale, cap.aperture.toDouble(), cap.iso)
        val label = if (mode == MODE_CALIBRATION) now.format(DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")) else Session.label
        val info = Csv.Info(now.toString(), tvId, pictureMode, null, label, cap.failures, cap.orphans,
            // la lista di controllo c'è solo in calibrazione, e Avvia si accende solo con la casella spuntata
            origin = origin, checklistConfirmed = confirm.isChecked.takeIf { mode == MODE_CALIBRATION },
        )
        val outcome = when (mode) {
            // anche una calibrazione interrotta toglie quella di prima: chi ricalibra può aver spostato il telefono
            MODE_CALIBRATION -> Capture.calibration(trace, stopReason, manifest, cap.iso, kNominal, info).also {
                Session.calibrated(tvId, it.calibration, it.reason, label)
            }
            // i file di prima servono solo a C_CAMBIATO, che nella gamma non c'è: leggerli tutti ritarderebbe il salvataggio
            MODE_MEASUREMENT -> Capture.measurement(trace, stopReason, manifest, sequence!!, calibration, cap.iso, kNominal, info,
                history = if (gamma) emptyList() else store.allCsv())
            else -> Capture.crossCheck(trace, stopReason, calibration, referenceNits, provenance, cap.iso, info).also {
                Session.crossChecked()
            }
        }
        val prefix = when (mode) {
            MODE_CALIBRATION -> "calibrazione"
            MODE_MEASUREMENT -> if (gamma) Store.GAMMA_PREFIX else "misura"
            else -> "controllo"
        }
        val name = "$prefix-${now.format(DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss"))}.csv"
        val saved = store.saveCsv(name, outcome.csv)
        if (outcome.reason != Reason.OK) vibrate()
        val ended = listOfNotNull(outcomeText(outcome.reason), detail).joinToString(" ")
        val next = if (gamma) Csv.report(outcome.csv)?.let(ScaleProbe::retry) else null
        runOnUiThread {
            if (saved && resumed) {
                startActivity(Intent(this, ResultsActivity::class.java).putExtra(ResultsActivity.EXTRA_FILE, name))
                finish()
            } else {
                // in pausa (INTERROTTA) o senza file: il motivo resta qui; il CSV, se salvato, resta nella cartella privata
                val result = if (saved) "$ended\n$name" else getString(R.string.capture_not_saved, ended)
                if (next != null) {
                    scale = next
                    sameScale.visibility = View.GONE
                } else if (gamma && outcome.reason == Reason.BANDING) {
                    // rifiutata anche con gli altri tempi: si torna alla prova breve (ADR 0058, regola 11)
                    sameScale.isChecked = false
                    scale = null
                }
                ended(listOfNotNull(result, if (gamma) gammaAction(outcome.reason, next) else reasonAction(outcome.reason)).joinToString("\n"))
            }
        }
        device?.let { if (resumed) startPreview(it) }
    }

    /** Vibrazione sugli errori (design, file 24): solo a fine cattura, quando va comunque rifatta. */
    private fun vibrate() {
        getSystemService(Vibrator::class.java)?.vibrate(VibrationEffect.createOneShot(VIBRATION_MS, VibrationEffect.DEFAULT_AMPLITUDE))
    }

    /** Rettangolo della zona di misura, centrato, con i lati in frazione dell'anteprima. */
    private class ZoneOverlay(activity: Activity, private val fx: Float, private val fy: Float) : View(activity) {
        private val paint = Paint().apply {
            style = Paint.Style.STROKE
            strokeWidth = 6f
            color = Color.YELLOW
        }

        override fun onDraw(canvas: Canvas) {
            val w = width * fx
            val h = height * fy
            canvas.drawRect((width - w) / 2, (height - h) / 2, (width + w) / 2, (height + h) / 2, paint)
        }
    }

    companion object {
        const val EXTRA_CAMERA = "camera"
        const val EXTRA_MODE = "mode"
        const val EXTRA_TV = "tv"
        const val EXTRA_BRAND = "brand"
        const val EXTRA_PICTURE_MODE = "pictureMode"
        const val EXTRA_VIDEO = "video"
        const val EXTRA_REFERENCE_NITS = "referenceNits"
        const val EXTRA_PROVENANCE = "provenance"
        const val MODE_CALIBRATION = "calibration"
        const val MODE_MEASUREMENT = "measurement"
        const val MODE_CROSS_CHECK = "crossCheck"

        // ID delle sequenze nel manifest (sezione 7)
        private const val VIDEO_CALIBRATION = 1
        const val VIDEO_HDR10 = 2
        const val VIDEO_SDR = 3
        private const val MAX_PREVIEW = 1920
        private const val VIBRATION_MS = 300L
    }
}
