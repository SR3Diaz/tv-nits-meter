package io.github.sr3diaz.tvnitsmeter.core

import kotlin.math.abs

/** Linearità A1 (sezione 2, ADR 0012), uguale in calibrazione e in ogni finestra. Frame in ordine di tempo. */
object Linearity {
    /**
     * Tempi di esposizione con almeno il 90% di frame utilizzabili ("gradini pieni", ADR 0012 S1), dal più corto.
     * [ok] dice se un frame è utilizzabile: valido e, nella misura, accettato (sezione 6).
     */
    fun fullSteps(frames: List<FrameSummary>, ok: (FrameSummary) -> Boolean = { it.valid }): List<Long> =
        frames.groupBy { it.meta.exposureNs }
            .filterValues { step -> step.count(ok) >= Thresholds.FULL_STEP * step.size }
            .keys.sorted()

    /**
     * Mediana di S(gradino più lungo) / S(gradino più corto) − 1 sulle coppie di frame consecutivi, entrambi validi,
     * di due gradini pieni vicini. Frame consecutivi: l'ABL e la deriva della TV si annullano nel rapporto.
     * null senza coppie.
     */
    fun a1(frames: List<FrameSummary>, ok: (FrameSummary) -> Boolean = { it.valid }): Double? =
        ratios(frames, ok).map { it.second }.median()?.minus(1)

    /** Come [a1], ma per ogni coppia (gradino più corto, più lungo): serve al gradino singolo della gamma (ADR 0024). */
    fun a1ByPair(frames: List<FrameSummary>, ok: (FrameSummary) -> Boolean = { it.valid }): Map<Pair<Long, Long>, Double> =
        ratios(frames, ok).groupBy({ it.first }, { it.second }).mapValues { (_, r) -> r.median()!! - 1 }

    private fun ratios(frames: List<FrameSummary>, ok: (FrameSummary) -> Boolean): List<Pair<Pair<Long, Long>, Double>> {
        val rank = fullSteps(frames, ok).withIndex().associate { (i, e) -> e to i }
        return frames.zipWithNext().mapNotNull { (a, b) ->
            val ra = rank[a.meta.exposureNs]
            val rb = rank[b.meta.exposureNs]
            when {
                ra == null || rb == null || !ok(a) || !ok(b) || abs(ra - rb) != 1 -> null
                rb > ra -> (a.meta.exposureNs to b.meta.exposureNs) to b.s / a.s
                else -> (b.meta.exposureNs to a.meta.exposureNs) to a.s / b.s
            }
        }
    }

    /** NON_LINEARE se A1 esce da ±2%. */
    fun nonLinear(a1: Double?): Boolean = a1 != null && abs(a1) > Thresholds.LINEARITY_TOL
}

/** Mediana; null se la lista è vuota. */
internal fun List<Double>.median(): Double? = if (isEmpty()) null else sorted().let { s ->
    if (s.size % 2 == 1) s[s.size / 2] else (s[s.size / 2 - 1] + s[s.size / 2]) / 2
}
