package io.github.sr3diaz.tvnitsmeter.v0capture

import android.Manifest
import android.app.Activity
import android.content.pm.PackageManager
import android.graphics.ImageFormat
import android.hardware.camera2.CameraAccessException
import android.hardware.camera2.CameraCaptureSession
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraDevice
import android.hardware.camera2.CameraManager
import android.hardware.camera2.CaptureFailure
import android.hardware.camera2.CaptureRequest
import android.hardware.camera2.CaptureResult
import android.hardware.camera2.TotalCaptureResult
import android.hardware.camera2.params.OutputConfiguration
import android.hardware.camera2.params.SessionConfiguration
import android.hardware.camera2.DngCreator
import android.media.Image
import android.media.ImageReader
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.HandlerThread
import android.util.Log
import android.view.WindowManager
import android.widget.TextView
import java.io.BufferedWriter
import java.io.File
import java.io.FileOutputStream
import java.nio.ByteOrder
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter
import java.util.concurrent.Executor
import kotlin.math.roundToLong

/**
 * Piccola app di cattura della v0 (design, file 15). Avvio:
 * adb shell am start -S -n io.github.sr3diaz.tvnitsmeter.v0capture/.CaptureActivity --es times "0.196,0.785,3.14,12.6" --ei seconds 85 --ei dng_every 30
 * Procedura completa: tools/v0/README.md. Scrive i fatti di ogni frame in un CSV; le decisioni (frame validi, patch, banding) le prende analyze_dng.py.
 */
class CaptureActivity : Activity() {

    private val cameraThread = HandlerThread("camera").apply { start() }
    private val camera = Handler(cameraThread.looper)
    private lateinit var main: Handler
    private lateinit var status: TextView

    // Toccati solo dal thread della camera.
    private var device: CameraDevice? = null
    private var session: CameraCaptureSession? = null
    private var reader: ImageReader? = null
    private var csv: BufferedWriter? = null
    private var outDir: File? = null
    private var frames = 0
    private var failures = 0
    private var orphans = 0
    private val images = HashMap<Long, Image>()
    private val results = HashMap<Long, TotalCaptureResult>()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        main = Handler(mainLooper)
        status = TextView(this).apply { textSize = 22f; setPadding(48, 96, 48, 48) }
        setContentView(status)

        val timesMs = intent.getStringExtra("times")?.split(",")?.mapNotNull { it.trim().toDoubleOrNull() }
        val seconds = intent.getIntExtra("seconds", 0)
        val cameraId = intent.getStringExtra("camera") ?: pickCamera() ?: return show("Nessuna camera posteriore con RAW e controllo manuale")
        when {
            timesMs.isNullOrEmpty() || seconds <= 0 ->
                show("Avvia con adb, per esempio:\n--es times \"0.196,0.785,3.14,12.6\" --ei seconds 85")
            checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED ->
                show("Permesso CAMERA mancante: reinstalla con adb install -r -g")
            else -> {
                val dngEvery = intent.getIntExtra("dng_every", 0)
                camera.post { open(cameraId, timesMs.map { (it * 1e6).roundToLong() }, seconds, dngEvery) }
            }
        }
    }

    override fun onDestroy() {
        camera.post { stop("chiusa") }
        cameraThread.quitSafely()
        super.onDestroy()
    }

    /** Come CompatReport.choose dell'app: posteriore con RAW, controllo manuale e mosaico Bayer, l'apertura più grande, a parità non logica. */
    private fun pickCamera(): String? {
        val manager = getSystemService(CameraManager::class.java)
        return manager.cameraIdList.map { it to manager.getCameraCharacteristics(it) }.filter { (_, c) ->
            val can = c[CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES] ?: intArrayOf()
            c[CameraCharacteristics.LENS_FACING] == CameraCharacteristics.LENS_FACING_BACK &&
                CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES_RAW in can &&
                CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES_MANUAL_SENSOR in can &&
                (c[CameraCharacteristics.SENSOR_INFO_COLOR_FILTER_ARRANGEMENT] ?: -1) in 0..3
        }.minWithOrNull(
            compareBy(
                { (_, c) -> c[CameraCharacteristics.LENS_INFO_AVAILABLE_APERTURES]?.minOrNull() ?: Float.MAX_VALUE },
                { (_, c) -> CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES_LOGICAL_MULTI_CAMERA in c[CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES]!! },
            ),
        )?.first
    }

    private fun show(text: String) {
        Log.i(TAG, text)
        main.post { status.text = text }
    }

    private fun open(id: String, timesNs: List<Long>, seconds: Int, dngEvery: Int) {
        val manager = getSystemService(CameraManager::class.java)
        val chars = manager.getCameraCharacteristics(id)
        val map = chars[CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP]
        val sizes = map?.getOutputSizes(ImageFormat.RAW_SENSOR)
        if (map == null || sizes.isNullOrEmpty()) {
            show("La camera $id non ha uscite RAW_SENSOR")
            return
        }
        val size = sizes.maxBy { it.width.toLong() * it.height }
        val cfa = CFA_NAMES.getOrNull(chars[CameraCharacteristics.SENSOR_INFO_COLOR_FILTER_ARRANGEMENT] ?: -1)
        if (cfa == null) {
            show("Mosaico non Bayer: la v0 non lo gestisce")
            return
        }
        val minFrameNs = map.getOutputMinFrameDuration(ImageFormat.RAW_SENSOR, size)
        val iso = chars[CameraCharacteristics.SENSOR_INFO_SENSITIVITY_RANGE]!!.lower
        val aperture = chars[CameraCharacteristics.LENS_INFO_AVAILABLE_APERTURES]?.minOrNull() // facoltativa in Camera2
        val focus = chars[CameraCharacteristics.LENS_INFO_MINIMUM_FOCUS_DISTANCE] ?: 0f
        val oisOff = chars[CameraCharacteristics.LENS_INFO_AVAILABLE_OPTICAL_STABILIZATION]
            ?.contains(CameraCharacteristics.LENS_OPTICAL_STABILIZATION_MODE_OFF) == true

        // Zona di misura (design, sezione 4): centrata, 20% × 50%, bordi sulla griglia 2×2 del mosaico.
        val zw = size.width / 5 / 4 * 4
        val zh = size.height / 2 / 4 * 4
        val zone = android.graphics.Rect(
            (size.width - zw) / 4 * 2, (size.height - zh) / 4 * 2,
            (size.width - zw) / 4 * 2 + zw, (size.height - zh) / 4 * 2 + zh,
        )

        val dir = File(getExternalFilesDir(null), LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss")))
        dir.mkdirs()
        outDir = dir
        csv = File(dir, "frames.csv").bufferedWriter().apply {
            write("# schemaVersion=1\n")
            write("# phone=${Build.MANUFACTURER} ${Build.MODEL}\n")
            write("# camera=$id\n# raw_size=${size.width}x${size.height}\n# cfa=$cfa\n")
            write("# iso_min=$iso\n# aperture=${aperture ?: ""}\n# focus=$focus\n")
            write("# min_frame_duration_ns=$minFrameNs\n# times_ns=${timesNs.joinToString(" ")}\n")
            write("# zone=${zone.left},${zone.top},${zone.width()},${zone.height()}\n# dng_every=$dngEvery\n")
            write(
                "timestamp_ns,exposure_ns,frame_duration_ns,iso,focus,aperture,physical_id,black_g,black_source,white," +
                    "mean_r,mean_g1,mean_g2,mean_b,quad1,quad2,quad3,quad4,max,sat_frac\n"
            )
        }

        val raw = ImageReader.newInstance(size.width, size.height, ImageFormat.RAW_SENSOR, MAX_IMAGES)
        reader = raw
        val gIdx = cfa.indices.filter { cfa[it] == 'G' }
        // Ordine delle colonne mean_r, mean_g1, mean_g2, mean_b come indici della cella 2×2.
        val channelIdx = intArrayOf(cfa.indexOf('R'), gIdx[0], gIdx[1], cfa.indexOf('B'))
        val staticBlack = chars[CameraCharacteristics.SENSOR_BLACK_LEVEL_PATTERN]!!.let { p ->
            FloatArray(4) { p.getOffsetForIndex(it % 2, it / 2).toFloat() }
        }

        // Ogni Image si abbina al suo TotalCaptureResult tramite il timestamp (design, sezione 4).
        // shortcut: un risultato senza immagine resta nella mappa fino alla fine; per catture di pochi minuti va bene.
        fun match(ts: Long) {
            val image = images[ts] ?: return
            val result = results[ts] ?: return
            images.remove(ts)
            results.remove(ts)
            val out = csv
            if (out != null) {
                val dynamic = result[CaptureResult.SENSOR_DYNAMIC_BLACK_LEVEL]
                val black = dynamic ?: staticBlack
                val white = result[CaptureResult.SENSOR_DYNAMIC_WHITE_LEVEL]
                    ?: chars[CameraCharacteristics.SENSOR_INFO_WHITE_LEVEL]!!
                val stats = zoneStats(image, zone, black, white, channelIdx)
                out.write(
                    listOf(
                        result[CaptureResult.SENSOR_TIMESTAMP],
                        result[CaptureResult.SENSOR_EXPOSURE_TIME],
                        result[CaptureResult.SENSOR_FRAME_DURATION],
                        result[CaptureResult.SENSOR_SENSITIVITY],
                        result[CaptureResult.LENS_FOCUS_DISTANCE] ?: "",
                        result[CaptureResult.LENS_APERTURE] ?: "",
                        result[CaptureResult.LOGICAL_MULTI_CAMERA_ACTIVE_PHYSICAL_ID] ?: "",
                        gIdx.map { black[it].toDouble() }.average(),
                        if (dynamic != null) "dynamic" else "static",
                        white,
                        stats,
                    ).joinToString(",", postfix = "\n")
                )
                // shortcut: il DNG si scrive sul thread della camera e può rallentare la raffica; il frame rate con i DNG si misura (attività 2).
                if (dngEvery > 0 && frames % dngEvery == 0) {
                    DngCreator(chars, result).use { dng ->
                        FileOutputStream(File(outDir, "$ts.dng")).use { dng.writeImage(it, image) }
                    }
                }
                frames++
            }
            image.close()
        }

        raw.setOnImageAvailableListener({ r ->
            // Un'immagine senza risultato occupa un posto del lettore per sempre: con MAX_IMAGES occupati la lettura
            // successiva fallisce e l'app si chiude. Si libera la più vecchia e si conta (# orphans nel CSV).
            if (images.size >= MAX_IMAGES - 1) {
                images.remove(images.keys.min())?.close()
                orphans++
            }
            r.acquireNextImage()?.let { images[it.timestamp] = it; match(it.timestamp) }
        }, camera)

        val callback = object : CameraCaptureSession.CaptureCallback() {
            override fun onCaptureCompleted(s: CameraCaptureSession, r: CaptureRequest, result: TotalCaptureResult) {
                val ts = result[CaptureResult.SENSOR_TIMESTAMP]!!
                results[ts] = result
                match(ts)
            }

            override fun onCaptureFailed(s: CameraCaptureSession, r: CaptureRequest, failure: CaptureFailure) {
                failures++
            }
        }

        try {
            manager.openCamera(id, object : CameraDevice.StateCallback() {
                override fun onOpened(cam: CameraDevice) {
                    device = cam
                    val requests = timesNs.mapIndexed { i, t ->
                        cam.createCaptureRequest(CameraDevice.TEMPLATE_MANUAL).apply {
                            addTarget(raw.surface)
                            set(CaptureRequest.CONTROL_MODE, CaptureRequest.CONTROL_MODE_OFF)
                            set(CaptureRequest.SENSOR_SENSITIVITY, iso)
                            set(CaptureRequest.SENSOR_EXPOSURE_TIME, t)
                            // Sfalsamento fino al +3%, solo verso l'alto, per non agganciarsi al PWM (design, sezione 4).
                            set(CaptureRequest.SENSOR_FRAME_DURATION, (maxOf(t, minFrameNs) * (1 + 0.01 * (i % 4))).roundToLong())
                            set(CaptureRequest.LENS_FOCUS_DISTANCE, focus)
                            if (aperture != null) set(CaptureRequest.LENS_APERTURE, aperture)
                            set(CaptureRequest.FLASH_MODE, CaptureRequest.FLASH_MODE_OFF)
                            set(CaptureRequest.BLACK_LEVEL_LOCK, true)
                            if (oisOff) set(CaptureRequest.LENS_OPTICAL_STABILIZATION_MODE, CaptureRequest.LENS_OPTICAL_STABILIZATION_MODE_OFF)
                        }.build()
                    }
                    val config = SessionConfiguration(
                        SessionConfiguration.SESSION_REGULAR,
                        listOf(OutputConfiguration(raw.surface)),
                        Executor { camera.post(it) },
                        object : CameraCaptureSession.StateCallback() {
                            override fun onConfigured(s: CameraCaptureSession) {
                                session = s
                                s.setRepeatingBurst(requests, callback, camera)
                                countdown(seconds)
                            }

                            override fun onConfigureFailed(s: CameraCaptureSession) {
                                stop("Sessione con solo il RAW rifiutata dal telefono")
                            }
                        },
                    )
                    cam.createCaptureSession(config)
                }

                override fun onDisconnected(cam: CameraDevice) {
                    device = cam
                    stop("Camera scollegata")
                }

                override fun onError(cam: CameraDevice, error: Int) {
                    device = cam
                    stop("Errore della camera: $error")
                }
            }, camera)
        } catch (e: CameraAccessException) {
            stop("Camera non disponibile: ${e.message}")
        }
    }

    private fun countdown(left: Int) {
        if (csv == null) return
        if (left <= 0) {
            stop("Finito")
            return
        }
        show("In cattura: $left s\nframe: $frames, falliti: $failures")
        camera.postDelayed({ countdown(left - 1) }, 1000)
    }

    private fun stop(reason: String) {
        val out = csv ?: return show(reason)
        csv = null
        session?.close()
        device?.close()
        reader?.close()
        session = null
        device = null
        reader = null
        images.values.forEach { it.close() }
        images.clear()
        results.clear()
        out.write("# frames=$frames\n# failures=$failures\n# orphans=$orphans\n# stop=$reason\n")
        out.close()
        show("$reason\nframe: $frames, falliti: $failures\n${outDir?.absolutePath}")
    }

    /**
     * Medie dei quattro canali, medie del verde nei quattro quadranti (in alto a sinistra, in alto a destra,
     * in basso a sinistra, in basso a destra), valore massimo e frazione di pixel sopra nero + 0,8 × (bianco − nero)
     * (design, sezione 5). Valori grezzi in DN, nero compreso: lo toglie analyze_dng.py.
     */
    private fun zoneStats(image: Image, zone: android.graphics.Rect, black: FloatArray, white: Int, channelIdx: IntArray): String {
        val plane = image.planes[0]
        val buf = plane.buffer.order(ByteOrder.LITTLE_ENDIAN).asShortBuffer()
        val rowShorts = plane.rowStride / 2
        val step = plane.pixelStride / 2
        val satLimit = FloatArray(4) { black[it] + 0.8f * (white - black[it]) }
        val sum = LongArray(4)
        val count = LongArray(4)
        val quadSum = LongArray(4)
        val quadCount = LongArray(4)
        var max = 0
        var saturated = 0L
        val midX = zone.left + zone.width() / 2
        val midY = zone.top + zone.height() / 2
        for (y in zone.top until zone.bottom) {
            val rowBase = y * rowShorts
            for (x in zone.left until zone.right) {
                val v = buf.get(rowBase + x * step).toInt() and 0xFFFF
                val c = (y % 2) * 2 + (x % 2)
                sum[c] += v
                count[c]++
                if (v > max) max = v
                if (v > satLimit[c]) saturated++
                if (c == channelIdx[1] || c == channelIdx[2]) {
                    val q = (if (y < midY) 0 else 2) + (if (x < midX) 0 else 1)
                    quadSum[q] += v
                    quadCount[q]++
                }
            }
        }
        val means = channelIdx.map { sum[it].toDouble() / count[it] }
        val quads = (0..3).map { quadSum[it].toDouble() / quadCount[it] }
        return (means + quads).joinToString(",") + ",$max,${saturated.toDouble() / count.sum()}"
    }

    private companion object {
        const val TAG = "v0capture"
        const val MAX_IMAGES = 3
        // Indici di SENSOR_INFO_COLOR_FILTER_ARRANGEMENT 0..3; la stringa è la cella 2×2 riga per riga.
        val CFA_NAMES = listOf("RGGB", "GRBG", "GBRG", "BGGR")
    }
}
