package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Test

/** Confronto grigio per grigio (ADR 0039). */
class ReferenceTest {
    private val greys = listOf(852, 765, 677, 590, 502, 414, 327, 239)

    private fun grey(code: Int, ratio: Double, quads: List<Double>? = List(4) { ratio }) = Reading(
        role = "gammaGrey", windowPct = 10, ratioPeak = null, nitsPeak = null, ratioSustained = null, nitsSustained = null, cv = null,
        banding = null, rOverG = null, bOverG = null, reason = Reason.OK, warning = null, calibration = "", code = code,
        ratioWhite = Value(ratio, Kind.MISURATO), gamma = Value(Math.log(ratio) / Math.log(Gamma.signal(code)), Kind.MISURATO),
        quadRatios = quads?.map { Value(it, Kind.MISURATO) },
    )

    @Test
    fun `valori noti delle tre curve`() {
        assertEquals(0.217638, Reference.G22.light(0.5), 1e-6)
        assertEquals(0.189465, Reference.G24.light(0.5), 1e-6)
        assertEquals(0.214041, Reference.SRGB.light(0.5), 1e-6) // 188/255 = metà luce, il valore noto di sRGB
        assertEquals(0.04 / 12.92, Reference.SRGB.light(0.04), 1e-12) // tratto dritto vicino al nero
        for (r in Reference.entries) assertEquals(listOf(0.0, 1.0), listOf(r.light(0.0), r.light(1.0)))
    }

    @Test
    fun `sRGB si confonde nella media ma non grigio per grigio`() {
        val srgb = greys.map { grey(it, Reference.SRGB.light(Gamma.signal(it))) }
        assertEquals(2.162, Reference.SRGB.mean(srgb)!!, 5e-4)
        assertEquals(2.2, Reference.G22.mean(srgb)!!, 1e-9)
        assertNull(Reference.SRGB.mean(emptyList()))
        // il 20% di una TV sRGB è molto più chiaro di 2,2, il 60% più scuro
        assertEquals(0.142, Gap.of(srgb.last(), Reference.G22)!!.gap.number, 5e-4)
        assertEquals(-0.020, Gap.of(srgb[3], Reference.G22)!!.gap.number, 5e-4)
        for (x in srgb) assertEquals(0.0, Gap.of(x, Reference.SRGB)!!.gap.number, 1e-12)
    }

    @Test
    fun `verdetto - dentro o fuori dall'intervallo dei quadranti, senza tolleranze`() {
        val target = Reference.G22.light(Gamma.signal(502))
        val verdict = { low: Double, high: Double -> Gap.of(grey(502, target * (1 + (low + high) / 2), listOf(low, high, low, high).map { target * (1 + it) }), Reference.G22)!!.verdict }
        assertEquals(Verdict.PIU_CHIARO, verdict(0.001, 0.03))
        assertEquals(Verdict.PIU_SCURO, verdict(-0.03, -0.001))
        assertEquals(Verdict.NON_SI_DISTINGUE, verdict(-0.001, 0.03))
        val x = Gap.of(grey(502, target * 1.01, listOf(-0.01, 0.0, 0.02, 0.03).map { target * (1 + it) }), Reference.G22)!!
        assertEquals(listOf(0.01, -0.01, 0.03), listOf(x.gap, x.low, x.high).map { Math.round(it.number * 1e9) / 1e9 })
        assertEquals(Kind.MISURATO, x.low.kind)
    }

    @Test
    fun `curva più vicina e grigio più lontano`() {
        for (r in Reference.entries) assertEquals(r, Reference.closest(greys.map { grey(it, r.light(Gamma.signal(it))) }))
        // una TV a 2,31 sta appena più vicina a 2,4 che a 2,2; lontana da tutte, resta la meno lontana
        val power = { g: Double -> greys.map { grey(it, Math.pow(Gamma.signal(it), g)) } }
        assertEquals(Reference.G24, Reference.closest(power(2.31)))
        assertEquals(Reference.G24, Reference.closest(power(2.9)))
        assertNull(Reference.closest(emptyList()))
        // vale lo scarto più grande in valore assoluto, anche se è verso lo scuro; i grigi senza numero non contano
        val light = Reference.G22.light(Gamma.signal(414))
        val dark = Reference.G22.light(Gamma.signal(327))
        val some = listOf(grey(414, light * 1.03), grey(327, dark * 0.96), grey(239, 0.5).copy(gamma = null))
        assertEquals(327, Gap.largest(some, Reference.G22)!!.first.code)
        assertEquals(-0.04, Gap.largest(some, Reference.G22)!!.second.gap.number, 1e-9)
        assertNull(Gap.largest(some.takeLast(1), Reference.G22))
    }

    @Test
    fun `senza numero o senza quadranti nessuno scarto`() {
        assertNull(Gap.of(grey(502, 0.2, quads = null), Reference.G22))
        assertNull(Gap.of(grey(502, 0.2).copy(gamma = null), Reference.G22))
        assertNull(Gap.of(grey(502, 0.2).copy(code = null), Reference.G22))
    }
}
