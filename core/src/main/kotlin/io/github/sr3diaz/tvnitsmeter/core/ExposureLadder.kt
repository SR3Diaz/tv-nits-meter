package io.github.sr3diaz.tvnitsmeter.core

import kotlin.math.pow
import kotlin.math.roundToLong

/**
 * Scala fissa di esposizioni (sezione 4): 4 tempi ×4, scelti prima di partire. [fullScale] è bianco − nero del verde
 * in DN; k è nits per (DN/s). I tempi servono solo a catturare: i nits non usano mai la stima nominale.
 */
object ExposureLadder {
    data class Ladder(val exposureNs: List<Long>, val frameDurationNs: List<Long>)

    private val span = Thresholds.LADDER_RATIO.pow(Thresholds.LADDER_STEPS - 1) // 64

    /**
     * Calibrazione (D1): il tempo centrale, media geometrica dei due gradini di mezzo, porta 203,7 nits al 20% del
     * fondo scala. Con [k] della sessione si centra su k; senza, sulla stima nominale t = K · N² / (L · ISO) per il
     * fattore misurato nella v0.
     */
    fun forCalibration(fullScale: Double, aperture: Double, iso: Int, k: Double?, range: LongRange, minFrameNs: Long): Ladder {
        val centerS = Thresholds.CAL_CENTER_FRACTION * fullScale * (k ?: nominalK(fullScale, aperture, iso)) / ANCHOR_NITS
        // centro = √(t2 · t3) = t1 · 4^1,5 = t1 · 8
        return ladder(centerS / Thresholds.LADDER_RATIO.pow((Thresholds.LADDER_STEPS - 1) / 2.0), range, minFrameNs)
    }

    /**
     * k stimata prima della prima calibrazione: quella per cui il tempo nominale t = K · N² / (L · ISO), per il fattore
     * della v0, porta L nits al 20% del fondo scala. Serve solo a scegliere i tempi e la soglia "acceso", mai ai nits.
     */
    fun nominalK(fullScale: Double, aperture: Double, iso: Int): Double =
        Thresholds.NOMINAL_FACTOR * Thresholds.METER_K * aperture * aperture / (iso * Thresholds.CAL_CENTER_FRACTION * fullScale)

    /**
     * Apertura da mettere in [nominalK] se il telefono non la dichiara (ADR 0038). Sposta solo la soglia "acceso" del
     * preambolo, mai un numero.
     */
    const val UNKNOWN_APERTURE = 1.8f

    /** Misura (A2): il gradino più lungo porta 150 nits al 50% del fondo scala. */
    fun forMeasurement(fullScale: Double, k: Double, range: LongRange, minFrameNs: Long): Ladder {
        val longestS = Thresholds.MEASURE_LONGEST_FRACTION * fullScale * k / Thresholds.MEASURE_LONGEST_NITS
        return ladder(longestS / span, range, minFrameNs)
    }

    /** Gamma (ADR 0024 e 0058): i tre tempi fissi di [scale], non centrati su k e mai spostati per entrare nel range. */
    fun forGamma(range: LongRange, minFrameNs: Long, scale: GammaScale = GammaScale.HZ_120): Ladder {
        val exposures = scale.exposureNs
        require(coversGamma(range)) { "range di esposizione del sensore senza i tempi della gamma ($exposures ns)" }
        return Ladder(exposures, durations(exposures, minFrameNs))
    }

    /** Il sensore arriva a tutti i tempi della gamma, di tutte e due le scale: 133 ms non sono garantiti da Camera2. */
    fun coversGamma(range: LongRange): Boolean = GammaScale.entries.all { scale -> scale.exposureNs.all { it in range } }

    /**
     * Tempi della scala ritrovati in una traccia, dal più corto: quelli con almeno metà dei frame che toccherebbero a
     * ognuno. Un frame isolato con i parametri di prima non è un gradino.
     */
    fun stepsOf(trace: List<FrameSummary>): List<Long> {
        val counts = trace.groupingBy { it.meta.exposureNs }.eachCount()
        return counts.filterValues { it * 2 * counts.size >= trace.size }.keys.sorted()
    }

    /**
     * Nits (STIMATI) tra cui almeno [minSteps] gradini cadono nella zona valida: con 2 (misura) in basso servono i
     * due gradini più lunghi sopra il 3%, in alto i due più corti sotto l'80%; con 1 (gamma) basta il più lungo o il più corto.
     */
    fun coverage(ladder: Ladder, fullScale: Double, k: Double, minSteps: Int = Thresholds.MIN_VALID_STEPS): Pair<Value, Value> {
        val t = ladder.exposureNs.sorted().map { it / 1e9 }
        val n = minSteps
        val low = Thresholds.VALID_LOW * fullScale * k / t[t.size - n]
        val high = Thresholds.VALID_HIGH * fullScale * k / t[n - 1]
        return Value(low, Kind.STIMATO) to Value(high, Kind.STIMATO)
    }

    private fun ladder(shortestS: Double, range: LongRange, minFrameNs: Long): Ladder {
        val lo = range.first.toDouble()
        val hi = range.last.toDouble()
        require(hi / lo >= span) { "range di esposizione del sensore più stretto di ${span.toInt()}×" }
        // fuori range si sposta tutta la scala, così i passi restano ×4
        val t1 = (shortestS * 1e9).coerceIn(lo, hi / span)
        val exposures = List(Thresholds.LADDER_STEPS) { (t1 * Thresholds.LADDER_RATIO.pow(it)).roundToLong() }
        return Ladder(exposures, durations(exposures, minFrameNs))
    }

    /** Sfalsamento: +0%, +1%, +2%, +3% sulla durata minima, solo verso l'alto, contro l'aggancio al PWM. */
    private fun durations(exposures: List<Long>, minFrameNs: Long): List<Long> {
        val stagger = Thresholds.STAGGER_MAX / (Thresholds.LADDER_STEPS - 1)
        return exposures.mapIndexed { i, e -> (maxOf(e, minFrameNs) * (1 + stagger * i)).roundToLong() }
    }

    private val ANCHOR_NITS = Pq.nits(573) // nits esatti del codice della patch a 203 (sezione 2)
}
