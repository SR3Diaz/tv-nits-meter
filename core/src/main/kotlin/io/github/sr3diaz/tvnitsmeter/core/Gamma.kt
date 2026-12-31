package io.github.sr3diaz.tvnitsmeter.core

import kotlin.math.ln
import kotlin.math.pow

/**
 * Gamma SDR dal video 12 (docs/design-m5b.md, sezioni 2, 3 e 7; ADR 0024, 0026, 0027): ogni grigio si confronta con la
 * media dei due bianchi vicini, così la deriva lenta della TV si annulla. Misura la catena lettore + TV. Non serve la
 * calibrazione (ADR 0036): se c'è, aggiunge i nits del bianco.
 */
object Gamma {
    const val VIDEO_ID = 12

    /**
     * [readings]: bianchi, grigi e patch nera, nell'ordine del video. [mean]: gamma media, MISURATA, sui grigi con un
     * numero. [whiteNits]: bianco STIMATO, solo con la calibrazione. [whiteSpread]: (max − min) / media dei
     * bianchi, MISURATA, da 2 bianchi in su.
     */
    data class Result(val readings: List<Reading>, val mean: Value?, val whiteNits: Value?, val whiteSpread: Value?, val reason: Reason)

    /** [session]: parametri della camera che ogni frame deve avere. [calibration]: null o rifiutata, niente nits. */
    fun measure(
        segmentation: Segmenter.Result,
        trace: List<FrameSummary>,
        session: Acceptance.Session,
        calibration: Calibration?,
        calibrationLabel: String,
    ): Result {
        val none = { reason: Reason -> Result(emptyList(), null, null, null, reason) }
        val cal = calibration?.takeIf { it.ok && it.k != null }
        if (segmentation.reason != Reason.OK) return none(segmentation.reason)
        // dopo un salto del lettore di un bianco e un grigio durate e livelli tornano: manca solo la coda (ADR 0028)
        if (segmentation.patches.any { it.segment.role == "gammaBlack" && it.reason != Reason.OK }) return none(Reason.SINCRONIA_PERSA)
        val (settle, patches) = segmentation.patches.partition { it.segment.role == "gammaSettle" }
        val analyze = { patch: Segmenter.Patch -> Measurement.analyze(trace, patch, session, Thresholds.GAMMA_MIN_VALID_STEPS) }
        // riempimento: contro la patch a 203 della calibrazione o, senza, contro lo schermo uniforme iniziale (ADR 0036)
        val fillReference = if (cal != null) cal.quadShape else analyze(settle.first()).let { it.quadShape ?: return none(it.reason) }
        val signals = patches.map(analyze)
        val reasons = patches.zip(signals) { patch, sig -> patchReason(patch, sig, fillReference) }

        // un salto del lettore può lasciare durate giuste con la patch sbagliata: i livelli lo dicono (ADR 0027, punto 6)
        if (!plausible(patches, signals)) return none(Reason.SINCRONIA_PERSA)

        // coppie di gradini vicini con almeno un controllo di linearità riuscito nella cattura (ADR 0024, punto 2)
        val ladder = ExposureLadder.stepsOf(trace).zipWithNext()
        val linear = signals.filterIndexed { i, _ -> reasons[i] == Reason.OK }
            .flatMap { it.a1ByPair.keys }.toSet()

        val whites = patches.indices.filter { patches[it].segment.role == "gammaWhite" && reasons[it] == Reason.OK }
        val whiteS = whites.map { signals[it].s!! }
        val whiteMean = whiteS.takeIf { it.isNotEmpty() }?.average()

        val readings = patches.mapIndexed { i, patch ->
            val sig = signals[i]
            val near = listOf(i - 1, i + 1).filter { it in whites }
            val nearS = near.takeIf { it.isNotEmpty() }?.map { signals[it].s!! }?.average()
            val reason = when {
                patch.segment.role != "gammaGrey" || reasons[i] != Reason.OK -> reasons[i]
                nearS == null -> Reason.first(listOf(i - 1, i + 1).mapNotNull { reasons.getOrNull(it) })
                !chained(ladder, linear, near.flatMap { signals[it].steps } + sig.steps) -> Reason.NON_LINEARE
                else -> Reason.OK
            }
            val ratio = when (patch.segment.role) {
                "gammaWhite" -> sig.s.takeIf { reason == Reason.OK }?.let { Value(it / whiteMean!!, Kind.MISURATO) }
                "gammaGrey" -> sig.s.takeIf { reason == Reason.OK }?.let { Value(it / nearS!!, Kind.MISURATO) }
                else -> stray(trace, patch, session, reason)?.let { s -> nearS?.let { Value(s / it, Kind.STIMATO) } }
            }
            Reading(
                role = patch.segment.role,
                windowPct = patch.segment.windowPct,
                ratioPeak = null, nitsPeak = null, ratioSustained = null, nitsSustained = null,
                cv = sig.cv?.let { Value(it, Kind.MISURATO) },
                banding = sig.banding?.let { Value(it, Kind.MISURATO) },
                rOverG = sig.rOverG?.let { Value(it, Kind.MISURATO) },
                bOverG = sig.bOverG?.let { Value(it, Kind.MISURATO) },
                reason = reason,
                // lo spettro tocca solo i nits del bianco: i rapporti sono nella stessa modalità
                warning = cal?.takeIf { patch.segment.role == "gammaWhite" && reason == Reason.OK }?.let { Measurement.spectrumWarning(sig, it) },
                calibration = calibrationLabel,
                code = patch.segment.code,
                ratioWhite = ratio,
                gamma = ratio?.takeIf { patch.segment.role == "gammaGrey" }?.let { Value(ln(it.number) / ln(signal(patch.segment.code)), Kind.MISURATO) },
                quadRatios = sig.quadS?.takeIf { patch.segment.role == "gammaGrey" && ratio != null }?.mapIndexed { q, s ->
                    Value(s / near.map { signals[it].quadS!![q] }.average(), Kind.MISURATO)
                },
                settling = sig.settling?.takeIf { patch.segment.role == "gammaGrey" && ratio != null }?.let { Value(it, Kind.MISURATO) },
            )
        }
        val greys = readings.filter { it.role == "gammaGrey" }
        // senza nemmeno un grigio la misura è fallita: nessun numero di riassunto accanto a un motivo
        if (greys.none { it.reason == Reason.OK }) return Result(readings, null, null, null, Reason.first(greys.map { it.reason }))
        return Result(
            readings = readings,
            mean = meanOf(greys),
            whiteNits = cal?.let { Value(it.k!! * whiteMean!!, Kind.STIMATO) },
            whiteSpread = whiteS.takeIf { it.size > 1 }?.let { Value((it.max() - it.min()) / it.average(), Kind.MISURATO) },
            reason = Reason.OK,
        )
    }

    /** Ogni bianco è più luminoso di ogni grigio e i grigi scendono con il codice, come nel video. */
    private fun plausible(patches: List<Segmenter.Patch>, signals: List<Measurement.PatchSignal>): Boolean {
        val levels = { role: String -> patches.zip(signals).filter { it.first.segment.role == role }.mapNotNull { it.second.s } }
        val greys = levels("gammaGrey")
        return greys.zipWithNext().all { (a, b) -> a > b } && levels("gammaWhite").all { w -> greys.all { w > it } }
    }

    /**
     * Patch che resterebbero senza numero se la TV seguisse gli obiettivi ([target], [whiteNits]), con i loro nits
     * STIMATI: fuori da [coverage] ([ExposureLadder.coverage] con un gradino). Per l'avviso prima del Play.
     */
    fun outOfCoverage(sequence: Manifest.Sequence, target: Double, whiteNits: Double, coverage: Pair<Value, Value>): List<Pair<Manifest.Segment, Value>> =
        sequence.segments.filter { it.role == "gammaWhite" || it.role == "gammaGrey" }.distinctBy { it.code }
            .map { it to Value(whiteNits * signal(it.code).pow(target), Kind.STIMATO) }
            .filter { (_, nits) -> nits.number !in coverage.first.number..coverage.second.number }

    /** Grigio in percento del segnale, per la UI: codice 239 → 20. */
    fun percent(code: Int): Int = Math.round(signal(code) * 100).toInt()

    /** Segnale V del codice, da 0 (nero, 64) a 1 (bianco, 940). */
    fun signal(code: Int) = (code - Pq.BLACK_CODE).toDouble() / (Pq.PEAK_CODE - Pq.BLACK_CODE)

    /** Gamma media dei grigi con un numero in [readings]. */
    fun meanOf(readings: List<Reading>): Value? = mean(readings.filter { it.gamma != null }.map { it.code!! to it.ratioWhite })

    /** Retta per l'origine nel piano (ln V, ln r) sui grigi con un numero: Σ ln r · ln V / Σ (ln V)². */
    private fun mean(ratios: List<Pair<Int, Value?>>): Value? {
        val points = ratios.mapNotNull { (code, r) -> r?.let { ln(signal(code)) to ln(it.number) } }
        if (points.isEmpty()) return null
        return Value(points.sumOf { (x, y) -> x * y } / points.sumOf { (x, _) -> x * x }, Kind.MISURATO)
    }

    /**
     * Gamma media di ogni quadrante della zona, con la stessa retta della media: se sono diverse, la lettura dipende da
     * dove si guarda (telefono storto, riflessi, TV non uniforme). INFO, senza soglia. null senza i quadranti.
     */
    fun quadMeans(readings: List<Reading>): List<Value>? {
        val greys = readings.filter { it.gamma != null }
        if (greys.isEmpty() || greys.any { it.quadRatios == null }) return null
        return List(4) { q -> mean(greys.map { it.code!! to it.quadRatios!![q] })!! }
    }

    /** Il riempimento si controlla solo sui bianchi, i frame si contano dove entrano nella media (ADR 0027). */
    private fun patchReason(patch: Segmenter.Patch, sig: Measurement.PatchSignal, fillReference: List<Double>?): Reason {
        val fill = sig.quadShape?.takeIf { patch.segment.role == "gammaWhite" }
            ?.let { shape -> fillReference?.let { Measurement.fillSpread(shape, it) } }
        return Reason.first(
            listOfNotNull(
                sig.reason,
                // ogni coppia, non la mediana di tutte: una coppia giusta ne nasconderebbe una sbagliata (ADR 0028)
                Reason.NON_LINEARE.takeIf { sig.a1ByPair.values.any(Linearity::nonLinear) },
                Reason.NON_RIEMPITA.takeIf { fill != null && fill > Thresholds.FILL_MAX },
                Reason.POCHI_FRAME.takeIf { sig.usedFrames < Thresholds.GAMMA_MIN_FRAMES },
            ),
        )
    }

    /** Ogni coppia di gradini tra il più corto e il più lungo di [steps] ha un controllo riuscito. */
    private fun chained(ladder: List<Pair<Long, Long>>, linear: Set<Pair<Long, Long>>, steps: List<Long>): Boolean =
        ladder.filter { (a, b) -> a >= steps.min() && b <= steps.max() }.all { it in linear }

    /**
     * Patch nera: media di S al tempo più lungo, dal secondo 1, anche sotto la zona valida. Luce parassita, solo INFO:
     * non si sottrae dai grigi (ADR 0026).
     */
    private fun stray(trace: List<FrameSummary>, patch: Segmenter.Patch, session: Acceptance.Session, reason: Reason): Double? {
        if (reason != Reason.OK && reason != Reason.SEGNALE_BASSO) return null
        val longest = ExposureLadder.stepsOf(trace).last()
        val t0 = trace[patch.frames.first].meta.timestampNs
        return patch.frames.map { trace[it] }
            .filter { it.meta.exposureNs == longest && it.meta.timestampNs - t0 >= Thresholds.SETTLE_S * 1e9 && Acceptance.check(session, it.meta) == null }
            .map { it.s }.takeIf { it.isNotEmpty() }?.average()
    }
}
