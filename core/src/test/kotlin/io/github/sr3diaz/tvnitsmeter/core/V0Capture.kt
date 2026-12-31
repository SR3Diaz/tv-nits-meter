package io.github.sr3diaz.tvnitsmeter.core

import java.io.File

/** Legge il frames.csv dell'app di cattura della v0 (tools/v0/capture): le colonne che mancano valgono null, 0 o "". */
object V0Capture {
    fun read(file: File): List<FrameSummary> {
        val lines = file.readLines().filter { it.isNotEmpty() && !it.startsWith("#") }
        val names = lines[0].split(",")
        return lines.drop(1).map { line ->
            val row = names.zip(line.split(",")).toMap()
            val v = { key: String -> row[key]?.toDoubleOrNull() }
            val black = v("black_g")!!
            FrameSummary(
                FrameMeta(
                    timestampNs = row.getValue("timestamp_ns").toLong(), exposureNs = row.getValue("exposure_ns").toLong(), frameDurationNs = 0,
                    iso = row.getValue("iso").toInt(), focus = row["focus"]?.toFloatOrNull() ?: Float.NaN, aperture = row["aperture"]?.toFloatOrNull() ?: Float.NaN,
                    physicalId = row["physical_id"]?.ifEmpty { null }, controlModeOff = true, black = List(4) { black }, dynamicBlack = true,
                    white = row.getValue("white").toInt(),
                ),
                meanR = v("mean_r") ?: 0.0, meanG1 = v("mean_g1")!!, meanG2 = v("mean_g2")!!, meanB = v("mean_b") ?: 0.0,
                blackR = black, blackG = black, blackB = black,
                quads = List(4) { v("quad${it + 1}")!! }, max = v("max")?.toInt() ?: 0, satFrac = v("sat_frac")!!, banding = null,
            )
        }
    }

    /** Percorso intero senza calibrazione, come nell'app: dai frame al CSV. */
    fun outcome(trace: List<FrameSummary>, aperture: Double = 1.6): Capture.Outcome {
        val m = FakeTrace.manifest
        val kNominal = ExposureLadder.nominalK(trace[0].meta.white - trace[0].blackG, aperture, 100)
        val info = Csv.Info("", "tv", "prova", null, "", origin = FakeTrace.origin)
        return Capture.measurement(trace, null, m, m.sequence(Gamma.VIDEO_ID)!!, null, 100, kNominal, info, emptyList())
    }
}
