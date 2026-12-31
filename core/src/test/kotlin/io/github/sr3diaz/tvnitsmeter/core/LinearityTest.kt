package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertFalse
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test

class LinearityTest {
    private val sensor = FakeSensor()
    private val ladder = listOf(400_000L, 1_600_000L, 6_400_000L, 25_600_000L) // ×4

    /**
     * Patch finta: frame in raffica sui 4 tempi, luce [light] DN/s al tempo i. Il sensore espone t + [deltaNs] ma
     * riporta t (offset δ); [gain] moltiplica il segnale del gradino lungo di ogni coppia (non linearità voluta).
     */
    private fun patch(
        frames: Int = 120,
        deltaNs: Long = 0,
        times: List<Long> = ladder,
        light: (Int) -> Double = { 20_000.0 },
        gain: (Long) -> Double = { 1.0 },
    ) = List(frames) { i ->
        val t = times[i % times.size]
        val meta = sensor.meta(exposureNs = t, timestampNs = i * FakeTrace.PERIOD_NS)
        FakeTrace.summary(meta, light(i) * (t + deltaNs) / t * gain(t))
    }

    @Test
    fun `sensore lineare - A1 zero, gradini pieni quelli nella zona valida`() {
        val frames = patch()
        // 20000 DN/s × 0,4 ms = 8 DN, sotto il 3% di 959; 32 / 128 / 512 DN validi
        assertEquals(listOf(1_600_000L, 6_400_000L, 25_600_000L), Linearity.fullSteps(frames))
        assertEquals(0.0, Linearity.a1(frames)!!, 1e-12)
        assertFalse(Linearity.nonLinear(Linearity.a1(frames)))
    }

    @Test
    fun `mediana dei rapporti appena dentro e appena fuori il 2 percento`() {
        // ogni gradino rende 1,9% o 2,1% in più del precedente: il rapporto tra vicini è quello
        for ((step, expected) in listOf(1.019 to false, 1.021 to true, 1 / 1.021 to true, 1 / 1.019 to false)) {
            val frames = patch(gain = { t -> Math.pow(step, ladder.indexOf(t).toDouble()) })
            val a1 = Linearity.a1(frames)!!
            assertEquals(step - 1, a1, 1e-9)
            assertEquals(expected, Linearity.nonLinear(a1), "passo $step")
        }
    }

    @Test
    fun `offset sul tempo di esposizione - NON_LINEARE ai tempi brevi`() {
        // luce forte, gradini da 0,1 a 6,4 ms come per un picco; il sensore espone 20 µs in più di quanto riporta
        val short = listOf(100_000L, 400_000L, 1_600_000L, 6_400_000L)
        val frames = patch(deltaNs = 20_000, times = short, light = { 300_000.0 })
        // validi 0,1 / 0,4 / 1,6 ms (6,4 ms oltre l'80%): rapporti 1,05/1,2 = 0,875 e 1,0125/1,05 = 0,964
        val a1 = Linearity.a1(frames)!!
        assertTrue(a1 < -0.02, "A1 $a1")
        assertTrue(Linearity.nonLinear(a1))
    }

    @Test
    fun `calo lento dell'ABL - nessun NON_LINEARE`() {
        // la TV perde il 20% in 8 s (120 frame): tra due frame consecutivi lo 0,17%
        val frames = patch(light = { i -> 20_000.0 * (1 - 0.2 * i / 120) })
        assertFalse(Linearity.nonLinear(Linearity.a1(frames)))
    }

    @Test
    fun `tempi arrotondati al passo del sensore - S usa il tempo riportato e resta lineare`() {
        // il sensore arrotonda a passi di 13,7 µs e riporta il tempo vero: lo stesso usato per S
        val rounded = ladder.map { it / 13_700 * 13_700 }
        assertEquals(0.0, Linearity.a1(patch(times = rounded))!!, 1e-12)
    }

    @Test
    fun `frame persi - le coppie restano solo tra frame consecutivi di gradini vicini`() {
        val frames = patch(gain = { t -> Math.pow(1.01, ladder.indexOf(t).toDouble()) }).filterIndexed { i, _ -> i % 7 != 3 }
        assertEquals(0.01, Linearity.a1(frames)!!, 1e-9)
    }

    @Test
    fun `tempi lontani non si confrontano, anche se i frame sono di fila`() {
        // tre coppie su cinque sono 1,6 e 25,6 ms: due passi, 2,01% invece di 1%, e con loro dentro sarebbe la mediana
        val order = listOf(1_600_000L, 25_600_000L, 1_600_000L, 25_600_000L, 6_400_000L)
        val frames = patch(times = order, gain = { t -> Math.pow(1.01, ladder.indexOf(t).toDouble()) })
        assertEquals(setOf(1_600_000L to 6_400_000L, 6_400_000L to 25_600_000L), Linearity.a1ByPair(frames).keys)
        assertEquals(0.01, Linearity.a1(frames)!!, 1e-9)
    }

    @Test
    fun `senza coppie valide nessun A1`() {
        assertNull(Linearity.a1(patch(times = listOf(25_600_000L))))
        assertFalse(Linearity.nonLinear(null))
    }

    @Test
    fun `gradino pieno con il 90 percento di frame validi, non con meno`() {
        // 20 frame del gradino da 6,4 ms: 2 saturi (90%) è pieno, 3 (85%) no
        for ((bad, full) in listOf(2 to true, 3 to false)) {
            var n = 0
            val frames = patch(frames = 80).map { f ->
                if (f.meta.exposureNs == 6_400_000L && n++ < bad) f.copy(satFrac = 0.01) else f
            }
            assertEquals(full, 6_400_000L in Linearity.fullSteps(frames), "$bad saturi")
        }
    }
}
