package io.github.sr3diaz.tvnitsmeter.core

import kotlin.math.abs
import kotlin.math.roundToLong

/** Scale di tempi della gamma (ADR 0024 e 0058), nell'ordine di scelta. [key] (millisecondi) va nel CSV. */
enum class GammaScale(val key: String, stepsS: List<Double>) {
    /** 1, 4 e 16 periodi di 1/120 s: la prima scelta. */
    HZ_120("8.33/33.3/133", Thresholds.GAMMA_STEPS_S),

    /** 1, 4 e 12 periodi di 1/100 s: solo se con la prima lo sfarfallio supera [Thresholds.CV_MAX]. */
    HZ_100("10/40/120", Thresholds.GAMMA_STEPS_100_S);

    val exposureNs: List<Long> = stepsS.map { (it * 1e9).roundToLong() }

    companion object {
        /** Scala usata davvero dalla camera in [trace], non quella chiesta; null se i tempi non sono di nessuna delle due. */
        fun of(trace: List<FrameSummary>): GammaScale? {
            val steps = ExposureLadder.stepsOf(trace)
            return entries.find { scale ->
                steps.size == scale.exposureNs.size &&
                    steps.zip(scale.exposureNs).all { (got, asked) -> abs(got.toDouble() / asked - 1) <= Thresholds.SCALE_TOL }
            }
        }
    }
}

/**
 * Prova breve prima della gamma (ADR 0058): con il video in pausa sul primo rettangolo bianco e la scala [GammaScale.HZ_120]
 * in rotazione, sceglie i tempi della misura. Non giudica la misura: sfarfallio, linearità e riempimento si controllano
 * dopo, sulla cattura intera, con qualunque scala.
 */
object ScaleProbe {
    /** Un secondo di assestamento ([Thresholds.SETTLE_S]) più 5 s usati. */
    const val CAPTURE_S = Thresholds.SETTLE_S + 5.0

    /** [scale] null se la prova va ripetuta, e allora [reason] dice perché; SINCRONIA_PERSA: la luce cambiava. */
    data class Result(val scale: GammaScale?, val flicker: Value?, val reason: Reason)

    /** Lo sfarfallio ha fatto rifiutare la misura o le ha tolto almeno un grigio (regole 9 e 10). */
    private fun flickered(r: Csv.Report) = r.reason == Reason.BANDING || r.readings.any { it.role == "gammaGrey" && it.reason == Reason.BANDING }

    /** Tempi della misura dopo [last], senza rifare la prova; null: niente da proporre. */
    fun retry(last: Csv.Report): GammaScale? = GammaScale.HZ_100.takeIf { last.gammaScale == GammaScale.HZ_120 && flickered(last) }

    /**
     * Tempi della prossima misura. [retry]: scelti dallo sfarfallio dell'ultima. [earlier]: misura da cui una "dopo" può
     * prenderli. [sameTimes]: la casella che li propone è già spuntata.
     */
    data class Next(val retry: GammaScale?, val earlier: BeforeAfter.Earlier?, val sameTimes: Boolean)

    /**
     * [texts]: CSV della gamma dal più recente. Decide l'ultima misura di [tvId] in [pictureMode] riuscita,
     * rifiutata per lo sfarfallio o che fa cambiare i tempi; le altre non ne dicono niente. Dopo un rifiuto la casella
     * non è spuntata (regola 11).
     */
    fun next(texts: Sequence<String>, tvId: String, pictureMode: String): Next {
        val inMode = { mode: String? -> mode.orEmpty().trim().equals(pictureMode.trim(), ignoreCase = true) }
        val last = texts.filter { text -> Csv.header(text).let { it["tvId"] == tvId && inMode(it["pictureMode"]) } }
            .mapNotNull(Csv::report).firstOrNull { it.reason == Reason.OK || it.reason == Reason.BANDING || retry(it) != null }
        val retry = last?.let(::retry)
        val earlier = BeforeAfter.earlier(texts, tvId)
        return Next(retry, earlier, retry == null && last?.reason == Reason.OK && earlier != null && inMode(earlier.pictureMode))
    }

    /** [stop]: perché la cattura si è fermata prima (INTERROTTA, CAMERA_ERRORE), null se è finita da sola. */
    fun choose(trace: List<FrameSummary>, stop: Reason?, isoRequested: Int): Result {
        val again = { reason: Reason -> Result(null, null, reason) }
        if (stop != null) return again(stop)
        val t0 = trace.firstOrNull()?.meta?.timestampNs ?: return again(Reason.POCHI_FRAME)
        val settled = trace.filter { it.meta.timestampNs - t0 >= Thresholds.SETTLE_S * 1e9 }
        val shortest = settled.minOfOrNull { it.meta.exposureNs } ?: return again(Reason.POCHI_FRAME)
        val short = settled.filter { it.meta.exposureNs == shortest }
        if (short.size < Thresholds.GAMMA_MIN_FRAMES) return again(Reason.POCHI_FRAME)

        val white = Segmenter.Patch(Manifest.Segment("gammaWhite", Pq.PEAK_CODE, null, 10, CAPTURE_S, false), trace.indices, Reason.OK)
        val signal = Measurement.analyze(trace, white, Acceptance.sessionOf(isoRequested, trace.first().meta), Thresholds.GAMMA_MIN_VALID_STEPS)
        if (signal.reason in setOf(Reason.PARAMETRI_CAMBIATI, Reason.SATURO, Reason.SEGNALE_BASSO)) return again(signal.reason)
        // senza il tempo più corto lo sfarfallio non si vede: la prova non può dire niente
        if (shortest !in signal.steps) return again(Reason.SEGNALE_BASSO)

        // al tempo valido più lungo, dove lo sfarfallio pesa meno: se la luce salta il video non è in pausa
        val levels = settled.filter { it.valid && it.meta.exposureNs == signal.steps.last() }.map { it.s }
            .windowed(Thresholds.EDGE_FRAMES) { it.median()!! }
        if (levels.isNotEmpty() && levels.max() / levels.min() - 1 >= Thresholds.EDGE_MIN_CHANGE) return again(Reason.SINCRONIA_PERSA)

        val cv = signal.cv ?: return again(Reason.POCHI_FRAME)
        return Result(if (cv > Thresholds.CV_MAX) GammaScale.HZ_100 else GammaScale.HZ_120, Value(cv, Kind.MISURATO), Reason.OK)
    }
}
