package io.github.sr3diaz.tvnitsmeter.app

import android.graphics.ImageFormat
import android.hardware.camera2.CameraAccessException
import android.hardware.camera2.CameraCaptureSession
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraDevice
import android.hardware.camera2.CaptureFailure
import android.hardware.camera2.CaptureRequest
import android.hardware.camera2.CaptureResult
import android.hardware.camera2.TotalCaptureResult
import android.hardware.camera2.params.OutputConfiguration
import android.hardware.camera2.params.SessionConfiguration
import android.media.Image
import android.media.ImageReader
import android.os.Handler
import io.github.sr3diaz.tvnitsmeter.core.Cfa
import io.github.sr3diaz.tvnitsmeter.core.ExposureLadder
import io.github.sr3diaz.tvnitsmeter.core.Frame
import io.github.sr3diaz.tvnitsmeter.core.FrameMeta
import io.github.sr3diaz.tvnitsmeter.core.FrameSummary
import io.github.sr3diaz.tvnitsmeter.core.Reason
import java.nio.ByteOrder
import java.util.concurrent.Executor

/**
 * Cattura RAW (design, sezione 4 e file 21): raffica ripetuta con la scala di core, ogni Image abbinata al suo
 * TotalCaptureResult tramite il timestamp, copiata la sola zona di misura e ridotta da core. Raccoglie solo fatti:
 * scelte e numeri li fa core. Tutto gira sul thread della camera [handler].
 */
class RawCapture(private val chars: CameraCharacteristics, private val handler: Handler) {
    private val map = chars[CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP]!!
    val rawSize = map.getOutputSizes(ImageFormat.RAW_SENSOR).maxBy { it.width.toLong() * it.height }
    val minFrameNs = map.getOutputMinFrameDuration(ImageFormat.RAW_SENSOR, rawSize)
    val iso = chars[CameraCharacteristics.SENSOR_INFO_SENSITIVITY_RANGE]!!.lower
    private val declaredAperture = chars[CameraCharacteristics.LENS_INFO_AVAILABLE_APERTURES]?.minOrNull() // facoltativa (ADR 0038)
    val aperture = declaredAperture ?: ExposureLadder.UNKNOWN_APERTURE
    val exposureRange: LongRange = chars[CameraCharacteristics.SENSOR_INFO_EXPOSURE_TIME_RANGE]!!.let { it.lower..it.upper }
    private val cfa = Cfa.entries[chars[CameraCharacteristics.SENSOR_INFO_COLOR_FILTER_ARRANGEMENT]!!]
    private val zone = Frame.zone(rawSize.width, rawSize.height)
    private val staticWhite = chars[CameraCharacteristics.SENSOR_INFO_WHITE_LEVEL]!!
    private val staticBlack = chars[CameraCharacteristics.SENSOR_BLACK_LEVEL_PATTERN]!!.let { p ->
        List(4) { p.getOffsetForIndex(it % 2, it / 2).toDouble() } // indice della cella 2×2: (y % 2) * 2 + x % 2
    }

    /** Fondo scala del verde (bianco − nero statici), per la scala di core. */
    val fullScale = Frame.fullScale(staticBlack, staticWhite, cfa)

    // Fuoco fisso come nella v0: la distanza minima. Sulla finestra uniforme la sfocatura non toglie nulla.
    private val focus = chars[CameraCharacteristics.LENS_INFO_MINIMUM_FOCUS_DISTANCE] ?: 0f
    private val oisOff = chars[CameraCharacteristics.LENS_INFO_AVAILABLE_OPTICAL_STABILIZATION]
        ?.contains(CameraCharacteristics.LENS_OPTICAL_STABILIZATION_MODE_OFF) == true

    val trace = mutableListOf<FrameSummary>()
    var failures = 0
        private set
    var orphans = 0
        private set

    private var reader: ImageReader? = null
    private var session: CameraCaptureSession? = null
    private var onEnd: ((Reason?, String?) -> Unit)? = null
    private val images = HashMap<Long, Image>()
    private val results = HashMap<Long, TotalCaptureResult>()

    /**
     * Avvia la raffica; [onEnd] arriva una volta sola: motivo null se la cattura è finita bene, sennò INTERROTTA o
     * CAMERA_ERRORE, più un dettaglio da mostrare.
     */
    fun start(device: CameraDevice, ladder: ExposureLadder.Ladder, onFrame: (Int) -> Unit, onEnd: (Reason?, String?) -> Unit) {
        this.onEnd = onEnd
        val raw = ImageReader.newInstance(rawSize.width, rawSize.height, ImageFormat.RAW_SENSOR, MAX_IMAGES)
        reader = raw
        raw.setOnImageAvailableListener({ r ->
            // un'immagine senza risultato occupa un posto del lettore: con tutti i posti occupati la cattura si blocca
            if (images.size >= MAX_IMAGES - 1) {
                images.remove(images.keys.min())?.close()
                orphans++
            }
            r.acquireNextImage()?.let {
                images[it.timestamp] = it
                if (match(it.timestamp)) onFrame(trace.size)
            }
        }, handler)

        val callback = object : CameraCaptureSession.CaptureCallback() {
            override fun onCaptureCompleted(s: CameraCaptureSession, r: CaptureRequest, result: TotalCaptureResult) {
                val ts = result[CaptureResult.SENSOR_TIMESTAMP] ?: return
                results[ts] = result
                if (match(ts)) onFrame(trace.size)
            }

            override fun onCaptureFailed(s: CameraCaptureSession, r: CaptureRequest, failure: CaptureFailure) {
                failures++
            }
        }
        val lost = { detail: String -> stop(Reason.CAMERA_ERRORE, detail) }
        cameraCall(lost) {
            device.createCaptureSession(session(raw, requests(device, ladder, raw), callback, lost))
        }
    }

    private fun requests(device: CameraDevice, ladder: ExposureLadder.Ladder, raw: ImageReader): List<CaptureRequest> =
        ladder.exposureNs.indices.map { i ->
            device.createCaptureRequest(CameraDevice.TEMPLATE_MANUAL).apply {
                addTarget(raw.surface)
                set(CaptureRequest.CONTROL_MODE, CaptureRequest.CONTROL_MODE_OFF)
                set(CaptureRequest.SENSOR_SENSITIVITY, iso)
                set(CaptureRequest.SENSOR_EXPOSURE_TIME, ladder.exposureNs[i])
                set(CaptureRequest.SENSOR_FRAME_DURATION, ladder.frameDurationNs[i])
                set(CaptureRequest.LENS_FOCUS_DISTANCE, focus)
                declaredAperture?.let { set(CaptureRequest.LENS_APERTURE, it) }
                set(CaptureRequest.FLASH_MODE, CaptureRequest.FLASH_MODE_OFF)
                set(CaptureRequest.BLACK_LEVEL_LOCK, true)
                if (oisOff) set(CaptureRequest.LENS_OPTICAL_STABILIZATION_MODE, CaptureRequest.LENS_OPTICAL_STABILIZATION_MODE_OFF)
            }.build()
        }

    private fun session(raw: ImageReader, requests: List<CaptureRequest>, callback: CameraCaptureSession.CaptureCallback, lost: (String) -> Unit) =
        SessionConfiguration(
            SessionConfiguration.SESSION_REGULAR,
            listOf(OutputConfiguration(raw.surface)),
            Executor { handler.post(it) },
            object : CameraCaptureSession.StateCallback() {
                override fun onConfigured(s: CameraCaptureSession) {
                    if (onEnd == null) return s.close() // fermata mentre la sessione si apriva
                    session = s
                    cameraCall(lost) { s.setRepeatingBurst(requests, callback, handler) }
                }

                override fun onConfigureFailed(s: CameraCaptureSession) = stop(Reason.CAMERA_ERRORE, "RAW session")
            },
        )

    /** Ferma la raffica e libera le immagini; [reason] null vuol dire fine regolare. Le chiamate dopo la prima non fanno nulla. */
    fun stop(reason: Reason?, detail: String? = null) {
        val end = onEnd ?: return
        onEnd = null
        session?.close()
        reader?.close()
        session = null
        reader = null
        images.values.forEach { it.close() }
        images.clear()
        results.clear()
        end(reason, detail)
    }

    private fun match(ts: Long): Boolean {
        val image = images[ts] ?: return false
        val result = results[ts] ?: return false
        images.remove(ts)
        // i risultati più vecchi non avranno più la loro immagine: sono di frame persi
        results.keys.removeAll { it <= ts }
        try {
            trace += Frame.reduce(copyZone(image), zone.width, zone.height, cfa, meta(result))
        } finally {
            image.close()
        }
        return true
    }

    private fun meta(r: TotalCaptureResult): FrameMeta {
        val dynamicBlack = r[CaptureResult.SENSOR_DYNAMIC_BLACK_LEVEL]
        return FrameMeta(
            timestampNs = r[CaptureResult.SENSOR_TIMESTAMP]!!,
            exposureNs = r[CaptureResult.SENSOR_EXPOSURE_TIME]!!,
            frameDurationNs = r[CaptureResult.SENSOR_FRAME_DURATION] ?: 0L,
            iso = r[CaptureResult.SENSOR_SENSITIVITY] ?: 0,
            focus = r[CaptureResult.LENS_FOCUS_DISTANCE] ?: Float.NaN,
            aperture = r[CaptureResult.LENS_APERTURE] ?: Float.NaN,
            physicalId = r[CaptureResult.LOGICAL_MULTI_CAMERA_ACTIVE_PHYSICAL_ID],
            controlModeOff = r[CaptureResult.CONTROL_MODE] == CaptureResult.CONTROL_MODE_OFF,
            black = dynamicBlack?.map { it.toDouble() } ?: staticBlack,
            dynamicBlack = dynamicBlack != null,
            white = r[CaptureResult.SENSOR_DYNAMIC_WHITE_LEVEL] ?: staticWhite,
        )
    }

    /** Copia la zona riga per riga, rispettando rowStride e pixelStride (sezione 4). */
    private fun copyZone(image: Image): ShortArray {
        val plane = image.planes[0]
        // 16 bit per campione (ImageFormat.RAW_SENSOR); l'ordine dei byte non è documentato: little-endian come nella
        // v0, dove il CSV coincideva con i DNG sul Find X9 (M1)
        val buf = plane.buffer.order(ByteOrder.LITTLE_ENDIAN).asShortBuffer()
        val rowShorts = plane.rowStride / 2
        val step = plane.pixelStride / 2
        val out = ShortArray(zone.width * zone.height)
        for (y in 0 until zone.height) {
            val base = (zone.top + y) * rowShorts + zone.left * step
            if (step == 1) {
                buf.position(base)
                buf.get(out, y * zone.width, zone.width)
            } else {
                for (x in 0 until zone.width) out[y * zone.width + x] = buf.get(base + x * step)
            }
        }
        return out
    }

    private companion object {
        const val MAX_IMAGES = 3
    }
}

/**
 * Chiamata alla camera, che può sparire in ogni momento: persa o presa da un'altra app (CameraAccessException), già
 * chiusa (IllegalStateException), oppure superficie non più valida o combinazione rifiutata (IllegalArgumentException).
 * Invece di chiudere l'app si passa il dettaglio a [onLost].
 */
inline fun cameraCall(onLost: (String) -> Unit, block: () -> Unit) = try {
    block()
} catch (e: CameraAccessException) {
    onLost("${e.reason}")
} catch (e: IllegalStateException) {
    onLost(e.message ?: "closed")
} catch (e: IllegalArgumentException) {
    onLost(e.message ?: "rejected")
}
