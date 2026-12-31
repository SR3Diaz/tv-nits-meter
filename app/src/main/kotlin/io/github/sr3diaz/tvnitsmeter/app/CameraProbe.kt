package io.github.sr3diaz.tvnitsmeter.app

import android.graphics.ImageFormat
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraManager
import android.hardware.camera2.CameraMetadata
import android.hardware.camera2.CaptureResult
import io.github.sr3diaz.tvnitsmeter.core.CompatReport

/** Legge le camere posteriori per [CompatReport] (design, file 20): solo fatti, l'idoneità la decide core. */
object CameraProbe {
    fun backCameras(manager: CameraManager): List<CompatReport.Camera> =
        manager.cameraIdList.mapNotNull { id ->
            val c = manager.getCameraCharacteristics(id)
            if (c[CameraCharacteristics.LENS_FACING] == CameraMetadata.LENS_FACING_BACK) camera(id, c) else null
        }

    private fun camera(id: String, c: CameraCharacteristics): CompatReport.Camera {
        val resultKeys = c.availableCaptureResultKeys
        val raw = c[CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP]?.getOutputSizes(ImageFormat.RAW_SENSOR)
            ?.maxByOrNull { it.width.toLong() * it.height }
        val level = c[CameraCharacteristics.INFO_SUPPORTED_HARDWARE_LEVEL]
        return CompatReport.Camera(
            id = id,
            hardwareLevel = LEVELS[level] ?: "$level",
            capabilities = c[CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES]?.map { CAPABILITIES[it] ?: "$it" }?.toSet()
                ?: emptySet(),
            cfa = c[CameraCharacteristics.SENSOR_INFO_COLOR_FILTER_ARRANGEMENT],
            exposureRangeNs = c[CameraCharacteristics.SENSOR_INFO_EXPOSURE_TIME_RANGE]?.let { it.lower..it.upper },
            isoRange = c[CameraCharacteristics.SENSOR_INFO_SENSITIVITY_RANGE]?.let { it.lower..it.upper },
            rawSize = raw?.let { "${it.width}x${it.height}" },
            apertures = c[CameraCharacteristics.LENS_INFO_AVAILABLE_APERTURES]?.toList() ?: emptyList(),
            // Chiavi annunciate: sul Find X9 il nero dinamico arriva nei risultati anche se non è annunciato (M1).
            dynamicBlack = CaptureResult.SENSOR_DYNAMIC_BLACK_LEVEL in resultKeys,
            dynamicWhite = CaptureResult.SENSOR_DYNAMIC_WHITE_LEVEL in resultKeys,
            rollingShutterSkew = CaptureResult.SENSOR_ROLLING_SHUTTER_SKEW in resultKeys,
        )
    }

    private val LEVELS = mapOf(
        CameraMetadata.INFO_SUPPORTED_HARDWARE_LEVEL_LEGACY to "LEGACY",
        CameraMetadata.INFO_SUPPORTED_HARDWARE_LEVEL_LIMITED to "LIMITED",
        CameraMetadata.INFO_SUPPORTED_HARDWARE_LEVEL_FULL to "FULL",
        CameraMetadata.INFO_SUPPORTED_HARDWARE_LEVEL_3 to "LEVEL_3",
        CameraMetadata.INFO_SUPPORTED_HARDWARE_LEVEL_EXTERNAL to "EXTERNAL",
    )

    // Solo le costanti fino all'API 29 (minSdk); le altre capacità escono come numero.
    private val CAPABILITIES = mapOf(
        CameraMetadata.REQUEST_AVAILABLE_CAPABILITIES_BACKWARD_COMPATIBLE to "BACKWARD_COMPATIBLE",
        CameraMetadata.REQUEST_AVAILABLE_CAPABILITIES_MANUAL_SENSOR to "MANUAL_SENSOR",
        CameraMetadata.REQUEST_AVAILABLE_CAPABILITIES_MANUAL_POST_PROCESSING to "MANUAL_POST_PROCESSING",
        CameraMetadata.REQUEST_AVAILABLE_CAPABILITIES_RAW to "RAW",
        CameraMetadata.REQUEST_AVAILABLE_CAPABILITIES_READ_SENSOR_SETTINGS to "READ_SENSOR_SETTINGS",
        CameraMetadata.REQUEST_AVAILABLE_CAPABILITIES_BURST_CAPTURE to "BURST_CAPTURE",
        CameraMetadata.REQUEST_AVAILABLE_CAPABILITIES_LOGICAL_MULTI_CAMERA to "LOGICAL_MULTI_CAMERA",
        CameraMetadata.REQUEST_AVAILABLE_CAPABILITIES_MONOCHROME to "MONOCHROME",
    )
}
