package io.github.sr3diaz.tvnitsmeter.core

import kotlin.math.abs
import kotlin.math.ln
import kotlin.math.pow

/** Curva con cui confrontare i grigi (ADR 0039): solo quanta luce, mai i colori. [key]: nome per preferenze e script. */
enum class Reference(val key: String) {
    G22("2.2"),
    G24("2.4"),
    SRGB("sRGB");

    /** Luce rispetto al bianco per il segnale [v] da 0 a 1; sRGB con la formula di IEC 61966-2-1. */
    fun light(v: Double): Double = when (this) {
        G22 -> v.pow(2.2)
        G24 -> v.pow(2.4)
        SRGB -> if (v <= 0.04045) v / 12.92 else ((v + 0.055) / 1.055).pow(2.4)
    }

    /**
     * Gamma media che questa curva darebbe sugli stessi [greys], con la formula di [Gamma.Result.mean]: sRGB sui nostri
     * otto grigi dà 2,16, quindi dalla sola media non si riconosce. null senza grigi con un numero.
     */
    fun mean(greys: List<Reading>): Double? {
        val v = greys.filter { it.gamma != null }.map { Gamma.signal(it.code!!) }
        return if (v.isEmpty()) null else v.sumOf { ln(it) * ln(light(it)) } / v.sumOf { ln(it) * ln(it) }
    }

    companion object {
        /**
         * Delle tre, la curva con gli scarti di luce più piccoli sui [greys] (media dei quadrati). È solo la più vicina, senza
         * soglia: la TV può essere lontana da tutte e tre (ADR 0044). null senza scarti.
         */
        fun closest(greys: List<Reading>): Reference? =
            entries.associateWith { r -> greys.mapNotNull { Gap.of(it, r)?.gap?.number } }
                .filterValues { it.isNotEmpty() }.minByOrNull { (_, gaps) -> gaps.sumOf { it * it } }?.key
    }
}

/** Esito di un grigio contro il riferimento, senza tolleranze scelte da noi (ADR 0039). */
enum class Verdict { PIU_CHIARO, PIU_SCURO, NON_SI_DISTINGUE }

/**
 * Scarto di un grigio dal riferimento, MISURATO: positivo se è più chiaro. [low] e [high]: il minimo e il massimo dello
 * scarto nei quattro quadranti della zona, che dicono quanto è precisa la lettura. [verdict]: non si distingue se il
 * riferimento cade dentro l'intervallo.
 */
data class Gap(val gap: Value, val low: Value, val high: Value) {
    val verdict: Verdict
        get() = when {
            low.number > 0 -> Verdict.PIU_CHIARO
            high.number < 0 -> Verdict.PIU_SCURO
            else -> Verdict.NON_SI_DISTINGUE
        }

    companion object {
        /** Il grigio più lontano dal riferimento, più chiaro o più scuro. null senza scarti. */
        fun largest(greys: List<Reading>, reference: Reference): Pair<Reading, Gap>? =
            greys.mapNotNull { x -> of(x, reference)?.let { x to it } }.maxByOrNull { (_, g) -> abs(g.gap.number) }

        /** null senza un numero o senza i quadranti: uno scarto senza l'intervallo accanto non si mostra. */
        fun of(grey: Reading, reference: Reference): Gap? {
            val code = grey.code ?: return null
            val ratio = grey.ratioWhite?.takeIf { grey.gamma != null } ?: return null
            val quads = grey.quadRatios ?: return null
            val gap = { r: Value -> Value(r.number / reference.light(Gamma.signal(code)) - 1, Kind.MISURATO) }
            return Gap(gap(ratio), gap(quads.minBy { it.number }), gap(quads.maxBy { it.number }))
        }
    }
}
