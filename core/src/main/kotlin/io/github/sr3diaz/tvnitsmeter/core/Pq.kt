package io.github.sr3diaz.tvnitsmeter.core

import kotlin.math.max
import kotlin.math.pow
import kotlin.math.roundToInt

/** PQ (SMPTE ST 2084) per un segnale a 10 bit con range limitato. Formule in docs/design.md, sezione 2. */
object Pq {
    const val BLACK_CODE = 64
    const val PEAK_CODE = 940
    const val PEAK_NITS = 10000.0

    private const val M1 = 2610.0 / 16384
    private const val M2 = 2523.0 / 4096 * 128
    private const val C1 = 3424.0 / 4096
    private const val C2 = 2413.0 / 4096 * 32
    private const val C3 = 2392.0 / 4096 * 32
    private const val SPAN = (PEAK_CODE - BLACK_CODE).toDouble()

    /** Nits esatti del codice Y (64–940). */
    fun nits(code: Int): Double {
        require(code in BLACK_CODE..PEAK_CODE) { "codice $code fuori da $BLACK_CODE–$PEAK_CODE" }
        val p = ((code - BLACK_CODE) / SPAN).pow(1 / M2)
        return PEAK_NITS * (max(p - C1, 0.0) / (C2 - C3 * p)).pow(1 / M1)
    }

    /** Codice Y più vicino ai nits dati (0–10000). */
    fun code(nits: Double): Int {
        require(nits in 0.0..PEAK_NITS) { "nits $nits fuori da 0–$PEAK_NITS" }
        val y = (nits / PEAK_NITS).pow(M1)
        val e = ((C1 + C2 * y) / (1 + C3 * y)).pow(M2)
        return (BLACK_CODE + SPAN * e).roundToInt()
    }
}
