package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertThrows
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test

class ExposureLadderTest {
    // Find X9 (M0): esposizione 0,1 ms–32 s, durata minima del frame 66,7 ms (15 RAW al secondo), fondo scala 1023 − 64.
    private val range = 100_000L..32_000_000_000L
    private val minFrameNs = 66_666_667L
    private val fullScale = 959.0
    private val k = 203.7 / 10_700 // nits per (DN/s), dalla v0

    @Test
    fun `misura - il gradino più lungo porta 150 nits al 50 percento, gli altri a passi per 4`() {
        val ladder = ExposureLadder.forMeasurement(fullScale, k, range, minFrameNs)
        // 150 nits = 150 / k DN/s; 50% del fondo scala = 479,5 DN: t = 479,5 · k / 150 s
        val longest = 479.5 * k / 150 * 1e9
        assertEquals(longest, ladder.exposureNs[3].toDouble(), 1.0)
        for ((i, ratio) in listOf(64.0, 16.0, 4.0, 1.0).withIndex()) assertEquals(ratio, longest / ladder.exposureNs[i], 1e-3)
    }

    @Test
    fun `k nominale - stima prima della calibrazione, vicina alla k della v0`() {
        // a mano: 11,4 · 12,5 · 1,6² / (100 · 0,20 · 959) = 364,8 / 19180
        val kNominal = ExposureLadder.nominalK(fullScale, aperture = 1.6, iso = 100)
        assertEquals(364.8 / 19180, kNominal, 1e-9)
        // il fattore della v0 la porta entro pochi punti dalla k misurata (203,7 / 10700)
        assertEquals(1.0, kNominal / k, 0.05)
        // centrata su kNominal, la calibrazione è identica a quella senza k
        assertEquals(
            ExposureLadder.forCalibration(fullScale, 1.6, 100, k = null, range, minFrameNs),
            ExposureLadder.forCalibration(fullScale, 1.6, 100, k = kNominal, range, minFrameNs),
        )
    }

    @Test
    fun `copertura dichiarata da circa 36 a 3840 nits con 2 gradini validi`() {
        val ladder = ExposureLadder.forMeasurement(fullScale, k, range, minFrameNs)
        val (low, high) = ExposureLadder.coverage(ladder, fullScale, k)
        // design, sezione 4: 150 nits al 50% → 2 gradini validi da 150 · 0,03/0,5 · 4 = 36 a 150 · 0,8/0,5 · 16 = 3840
        assertEquals(36.0, low.number, 0.01)
        assertEquals(3840.0, high.number, 0.1)
        assertEquals(Kind.STIMATO, low.kind)
        // appena dentro i limiti 2 gradini validi, appena fuori 1 solo
        assertEquals(2, validSteps(ladder, 36.1))
        assertEquals(1, validSteps(ladder, 35.9))
        assertEquals(2, validSteps(ladder, 3839.0))
        assertEquals(1, validSteps(ladder, 3841.0))
        // nessun buco in mezzo: la zona valida (26,7×) è più larga di due passi ×4
        for (nits in listOf(50.0, 100.0, 203.7, 500.0, 1000.0, 2000.0)) assertTrue(validSteps(ladder, nits) >= 2, "$nits nits")
    }

    @Test
    fun `calibrazione senza k - centro dalla stima nominale per il fattore della v0`() {
        val ladder = ExposureLadder.forCalibration(fullScale, aperture = 1.6, iso = 100, k = null, range, minFrameNs)
        // t = 11,4 · 12,5 · 1,6² / (203,7 · 100) s = 17,91 ms, media geometrica dei due gradini di mezzo
        val center = 11.4 * 12.5 * 1.6 * 1.6 / (203.703 * 100) * 1e9
        assertEquals(center, kotlin.math.sqrt(ladder.exposureNs[1].toDouble() * ladder.exposureNs[2]), center * 1e-5)
        assertEquals(64.0, ladder.exposureNs[3].toDouble() / ladder.exposureNs[0], 1e-4) // tempi arrotondati al ns
    }

    @Test
    fun `calibrazione con k - 203,7 nits al 20 percento del fondo scala nel centro`() {
        val ladder = ExposureLadder.forCalibration(fullScale, aperture = 1.6, iso = 100, k = k, range, minFrameNs)
        val center = 0.2 * fullScale * k / 203.703 * 1e9 // 17,93 ms
        assertEquals(center, kotlin.math.sqrt(ladder.exposureNs[1].toDouble() * ladder.exposureNs[2]), center * 1e-5)
    }

    @Test
    fun `una scala fuori dal range del sensore si sposta tutta dentro, con gli stessi passi`() {
        // TV molto luminosa: k grande porta il gradino più corto sotto 0,1 ms
        val low = ExposureLadder.forMeasurement(fullScale, k / 100, range, minFrameNs)
        assertEquals(range.first, low.exposureNs[0])
        assertEquals(64 * range.first, low.exposureNs[3])
        val high = ExposureLadder.forMeasurement(fullScale, k * 1e6, range, minFrameNs)
        assertEquals(range.last, high.exposureNs[3])
        assertEquals(range.last / 64, high.exposureNs[0])
        assertThrows(IllegalArgumentException::class.java) {
            ExposureLadder.forMeasurement(fullScale, k, 100_000L..6_000_000L, minFrameNs) // range più stretto di 64×
        }
    }

    @Test
    fun `durate del frame sfalsate solo verso l'alto, al massimo del 3 percento`() {
        val ladder = ExposureLadder.forMeasurement(fullScale, k, range, minFrameNs)
        for (i in 0..3) {
            val base = maxOf(ladder.exposureNs[i], minFrameNs)
            val d = ladder.frameDurationNs[i]
            assertTrue(d >= base && d <= base * 1.03 + 1, "gradino $i: $d contro $base")
        }
        assertEquals(4, ladder.frameDurationNs.toSet().size)
    }

    @Test
    fun `scala lenta della gamma - 1, 4 e 16 periodi di 120 Hz, fissi (ADR 0024)`() {
        val ladder = ExposureLadder.forGamma(range, minFrameNs)
        assertEquals(listOf(8_333_333L, 33_333_333L, 133_333_333L), ladder.exposureNs)
        for ((e, d) in ladder.exposureNs.zip(ladder.frameDurationNs)) {
            val base = maxOf(e, minFrameNs)
            assertTrue(d >= base && d <= base * 1.03 + 1, "$d contro $base")
        }
        assertEquals(listOf(10_000_000L, 40_000_000L, 120_000_000L), ExposureLadder.forGamma(range, minFrameNs, GammaScale.HZ_100).exposureNs)
        // un sensore che non arriva a 133 ms non può misurare la gamma; al limite esatto sì
        assertThrows(IllegalArgumentException::class.java) { ExposureLadder.forGamma(100_000L..133_333_332L, minFrameNs) }
        assertEquals(ladder, ExposureLadder.forGamma(8_333_333L..133_333_333L, minFrameNs))
    }

    @Test
    fun `copertura della scala lenta con un gradino valido - circa 4 nits con la k del passo 2 (m5b)`() {
        val ladder = ExposureLadder.forGamma(range, minFrameNs)
        val (low, high) = ExposureLadder.coverage(ladder, fullScale, 0.0185913, Thresholds.GAMMA_MIN_VALID_STEPS)
        // a mano: 0,03 · 959 · 0,0185913 / 0,133333 s = 4,01; 0,8 · 959 · 0,0185913 / 0,00833333 s = 1711,6
        assertEquals(4.01, low.number, 0.005)
        assertEquals(1711.6, high.number, 0.1)
        assertEquals(Kind.STIMATO, low.kind)
        assertEquals(Kind.STIMATO, high.kind)
    }

    /** Gradini con il segnale tra il 3% e l'80% del fondo scala, per una luce di [nits] (formula di S, sezione 2). */
    private fun validSteps(ladder: ExposureLadder.Ladder, nits: Double) =
        ladder.exposureNs.count { (nits / k * it / 1e9 / fullScale) in Thresholds.VALID_LOW..Thresholds.VALID_HIGH }
}
