package io.github.sr3diaz.tvnitsmeter.core

import java.io.File
import kotlin.math.roundToLong

/**
 * Traccia finta di una cattura: un frame ogni 66,7 ms (15 RAW al secondo, come il Find X9) davanti al video.
 * Il calendario del video è costruito come in patterns/gen.py (timeline): ogni tratto arrotondato al frame a 24 fps.
 */
object FakeTrace {
    val manifest = Manifest.parse(File("../patterns/manifest.json").readText())

    /** Telefono e video di una cattura finta, per l'intestazione dei CSV. */
    val origin = Csv.Origin("OPPO", "CPH2797", "16 (API 36)", "2", "0".repeat(64))
    const val K = 203.7 / 10_700 // nits per (DN/s), dalla v0
    const val PERIOD_NS = 66_666_667L
    private const val PULSE_NITS = 99.913 // codice 509
    private const val SDR_WHITE_NITS = 300.0

    /** Un tratto del video: durata in secondi e luce in nits (0 = nero). */
    data class Run(val label: String, val seconds: Double, val nits: Double)

    fun runs(seq: Manifest.Sequence, m: Manifest = manifest): MutableList<Run> {
        val p = m.preamble
        val out = mutableListOf(Run("lead", m.leadS, 0.0), Run("start", p.startS, PULSE_NITS), Run("pause", p.pauseS, 0.0))
        val value = (seq.id shl p.versionBits) or seq.version
        for (i in p.idBits + p.versionBits - 1 downTo 0) {
            val bit = (value shr i) and 1
            out += Run("bit$bit", if (bit == 1) p.bit1S else p.bit0S, PULSE_NITS)
            out += Run("pause", p.pauseS, 0.0)
        }
        out += Run("gap", m.gapS, 0.0)
        for ((i, s) in seq.segments.withIndex()) {
            out += Run("segment$i", s.durationS, s.nits ?: SDR_WHITE_NITS)
            out += Run("gap", m.gapS, 0.0)
        }
        return out.map { it.copy(seconds = Math.round(it.seconds * m.fps).toDouble() / m.fps) }.toMutableList()
    }

    /** Esposizioni della scala lenta e intervalli tra i suoi frame sul Find X9 (catture del passo 2b, 2026-12-19). */
    val GAMMA_EXPOSURES_NS = listOf(8_333_333L, 33_333_333L, 133_333_333L)
    val GAMMA_STEPS_NS = listOf(41_662_000L, 33_554_000L, 191_662_000L)

    /**
     * Video con lo sfondo (ADR 0026): nessun nero tra i segmenti, solo prima e dopo. La TV mostra [white] nits sul
     * bianco e segue una legge di potenza [gamma]; la patch nera lascia passare [leak] del bianco.
     */
    fun gammaRuns(white: Double = 300.0, gamma: Double = 2.2, leak: Double = 0.0002, version: Int = 1): MutableList<Run> {
        val seq = manifest.sequence(12, version)!!
        val preamble = runs(seq.copy(segments = emptyList()))
        val segments = seq.segments.mapIndexed { i, s ->
            Run("segment$i", s.durationS, white * maxOf(Math.pow((s.code - 64) / 876.0, gamma), leak))
        }
        return (preamble + segments + Run("gap", manifest.gapS, 0.0)).toMutableList()
    }

    /** Cattura del video 12 con la scala lenta; [startS] sposta la fase dei frame rispetto al video. */
    fun gammaFrames(runs: List<Run> = gammaRuns(), startS: Double = 0.3, modify: (FrameSummary, Run?) -> FrameSummary = { f, _ -> f }) =
        frames(runs, startS = startS, exposures = GAMMA_EXPOSURES_NS, stepsNs = GAMMA_STEPS_NS, average = true, modify = modify)

    /**
     * Frame della cattura sui [runs], dal secondo [startS] del video, più [tailS] secondi di nero dopo la fine.
     * I tempi di esposizione girano su [exposures] (la raffica) e gli intervalli tra un frame e il dopo su [stepsNs].
     * Senza [average] un frame prende la luce del tratto in cui inizia; con [average] la media su tutta l'esposizione,
     * come sul sensore. [modify] cambia un frame dato il tratto in cui inizia.
     */
    fun frames(
        runs: List<Run>,
        startS: Double = 0.3,
        tailS: Double = 5.0,
        exposures: List<Long> = listOf(1_000_000),
        stepsNs: List<Long> = listOf(PERIOD_NS),
        average: Boolean = false,
        modify: (FrameSummary, Run?) -> FrameSummary = { f, _ -> f },
    ): List<FrameSummary> {
        val ends = runs.runningFold(0.0) { acc, r -> acc + r.seconds }.drop(1)
        val total = ends.last() + tailS
        val sensor = FakeSensor()
        return generateSequence(0 to 0L) { (i, ns) -> i + 1 to ns + stepsNs[i % stepsNs.size] }
            .takeWhile { (_, ns) -> startS + ns / 1e9 < total }
            .map { (i, ns) ->
                val from = startS + ns / 1e9
                val run = runs.getOrNull(ends.indexOfFirst { from < it })
                val meta = sensor.meta(exposureNs = exposures[i % exposures.size], timestampNs = ns)
                val to = from + meta.exposureNs / 1e9
                val nits = if (!average) run?.nits ?: 0.0 else runs.indices.sumOf { j ->
                    val lo = maxOf(from, ends[j] - runs[j].seconds)
                    val hi = minOf(to, ends[j])
                    if (hi > lo) runs[j].nits * (hi - lo) else 0.0
                } / (to - from)
                modify(summary(meta, nits / K), run)
            }.toList()
    }

    /** Scala da 2,24/8,95/35,8/143 ms sul Find X9 e intervalli tra i suoi frame (calibrazione M4, 2026-12-14). */
    val LADDER_EXPOSURES_NS = listOf(2_238_554L, 8_954_215L, 35_816_859L, 143_267_438L)
    val LADDER_STEPS_NS = listOf(60_000_000L, 40_000_000L, 36_000_000L, 208_000_000L)

    /** Riassunto con segnale [s] in DN/s, senza pixel: la segmentazione guarda solo S. */
    fun summary(meta: FrameMeta, s: Double, rOverG: Double = 0.5, bOverG: Double = 0.4): FrameSummary {
        val b = meta.black[0]
        // il sensore si ferma al bianco: oltre, il frame è fuori dalla zona valida
        val green = minOf(s * meta.exposureNs / 1e9, meta.white - b)
        val g = b + green
        return FrameSummary(
            meta, b + rOverG * green, g, g, b + bOverG * green, b, b, b, listOf(g, g, g, g), g.roundToLong().toInt(), 0.0, null,
        )
    }

    /** Soglia "acceso" in DN/s per questa traccia. */
    val onS = Thresholds.ON_NITS / K
}
