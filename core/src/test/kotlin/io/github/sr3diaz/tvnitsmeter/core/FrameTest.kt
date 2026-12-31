package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertFalse
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Assertions.assertThrows
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test
import kotlin.math.PI
import kotlin.math.sin

class FrameTest {
    private val rgb = mapOf('R' to 100.0, 'G' to 300.0, 'B' to 50.0)

    @Test
    fun `fondo scala del verde - bianco meno la media del nero dei due verdi`() {
        // Find X9: bianco 1023, nero 64 → 959; con neri diversi per cella contano solo le due celle verdi
        assertEquals(959.0, Frame.fullScale(listOf(64.0, 64.0, 64.0, 64.0), 1023, Cfa.BGGR))
        // BGGR: verdi nelle celle 1 e 2 → nero (62 + 66) / 2 = 64
        assertEquals(959.0, Frame.fullScale(listOf(10.0, 62.0, 66.0, 90.0), 1023, Cfa.BGGR))
        // RGGB ha i verdi nelle stesse celle; GRBG nelle celle 0 e 3 → nero (10 + 90) / 2 = 50
        assertEquals(973.0, Frame.fullScale(listOf(10.0, 62.0, 66.0, 90.0), 1023, Cfa.GRBG))
    }

    @Test
    fun `medie per canale con i verdi al posto giusto in tutti e quattro i mosaici`() {
        for (cfa in Cfa.entries) {
            // nero diverso per cella: il nero del verde deve venire dalle due celle verdi
            val black = listOf(60.0, 62.0, 64.0, 66.0)
            val sensor = FakeSensor(cfa = cfa, black = black)
            val f = sensor.reduce(sensor.pixels { _, _, c -> rgb.getValue(c) })
            val cell = { ch: Char -> cfa.name.indices.filter { cfa.name[it] == ch } }
            val g = cell('G')
            assertEquals(100 + black[cell('R').single()], f.meanR, 1e-9, "$cfa R")
            assertEquals(50 + black[cell('B').single()], f.meanB, 1e-9, "$cfa B")
            assertEquals(300 + black[g[0]], f.meanG1, 1e-9, "$cfa G1")
            assertEquals(300 + black[g[1]], f.meanG2, 1e-9, "$cfa G2")
            assertEquals((black[g[0]] + black[g[1]]) / 2, f.blackG, 1e-9, "$cfa nero G")
            assertEquals(100 / 300.0, f.rOverG, 1e-9, "$cfa R/G")
            assertEquals(50 / 300.0, f.bOverG, 1e-9, "$cfa B/G")
        }
    }

    @Test
    fun `S è il verde sopra il nero diviso per il tempo riportato`() {
        val sensor = FakeSensor()
        val f = sensor.reduce(sensor.pixels(noise = 2.0) { _, _, _ -> 400.0 }, sensor.meta(exposureNs = 2_000_000))
        // 400 DN in 2 ms = 200000 DN/s; il rumore con media zero su 40000 verdi sposta la media di circa 0,01 DN
        assertEquals(200_000.0, f.s, 200_000.0 * 1e-4)
        assertEquals(400.0 / (1023 - 64), f.fraction, 1e-4)
        assertTrue(f.valid)
    }

    @Test
    fun `saturo appena sopra lo 0,1 percento dei pixel, non saturo appena sotto`() {
        val sensor = FakeSensor() // 200 × 400 = 80000 pixel: lo 0,1% sono 80
        val limit = 64 + 0.8 * (1023 - 64) // 831,2
        fun withHot(n: Int) = sensor.reduce(sensor.pixels { x, y, _ -> if (y * 200 + x < n) limit - 64 + 1 else 200.0 })
        val below = withHot(80)
        val above = withHot(81)
        assertEquals(80 / 80_000.0, below.satFrac, 1e-12)
        assertFalse(below.saturated)
        assertTrue(above.saturated)
        assertFalse(above.valid)
        // la regola è "> nero + 0,8 × (bianco − nero)" = 831,2: un pixel a 831 non conta, uno a 832 sì
        fun onePixel(v: Double) = sensor.reduce(sensor.pixels { x, y, _ -> if (x == 0 && y == 0) v - 64 else 200.0 }).satFrac
        assertEquals(0.0, onePixel(831.0))
        assertEquals(1 / 80_000.0, onePixel(832.0), 1e-12)
    }

    @Test
    fun `il limite di saturazione usa il nero della cella, su tutti e quattro i canali`() {
        val black = listOf(60.0, 62.0, 64.0, 66.0)
        val sensor = FakeSensor(black = black)
        for (cell in 0..3) {
            val limit = black[cell] + 0.8 * (1023 - black[cell]) // 830,4 / 830,8 / 831,2 / 831,6
            fun one(v: Int) = sensor.reduce(
                sensor.pixels { x, y, _ -> if (x == cell % 2 && y == cell / 2) v - black[cell] else 200.0 },
            ).satFrac
            val below = limit.toInt() // il limite non è mai intero qui: il valore sotto non conta, quello sopra sì
            assertEquals(0.0, one(below), "cella $cell, $below")
            assertEquals(1 / 80_000.0, one(below + 1), 1e-12, "cella $cell, ${below + 1}")
        }
    }

    @Test
    fun `zona valida tra il 3 e l'80 percento del fondo scala`() {
        val sensor = FakeSensor()
        val span = 1023 - 64.0
        fun at(fraction: Double) = sensor.reduce(sensor.pixels { _, _, _ -> fraction * span })
        assertFalse(at(0.029).valid)
        assertTrue(at(0.031).valid)
        assertTrue(at(0.79).valid)
        assertFalse(at(0.81).valid) // tutti i pixel oltre l'80%: anche saturo
        // oltre l'80% di media senza essere saturo: verdi a 831 (79,98%) più 80 verdi al bianco (lo 0,1%, non saturo)
        var hot = 0
        val f = sensor.reduce(sensor.pixels { _, _, c -> if (c == 'G' && hot++ < 80) 1023.0 - 64 else 831.0 - 64 })
        assertFalse(f.saturated)
        assertTrue(f.fraction > 0.8, "frazione ${f.fraction}")
        assertFalse(f.valid)
    }

    @Test
    fun `quadranti del verde in alto a sinistra, in alto a destra, in basso a sinistra, in basso a destra`() {
        val sensor = FakeSensor()
        val f = sensor.reduce(sensor.pixels { x, y, _ -> (if (x < 100) 100.0 else 200.0) + (if (y < 200) 0.0 else 400.0) })
        assertEquals(listOf(164.0, 264.0, 564.0, 664.0), f.quads)
    }

    // Valori dorati di tools/v0/analyze_dng.py (row_banding, numpy) sugli stessi pixel, calcolati il 2026-12-09.
    // L'ombreggiatura ha un termine di grado 4: col grado 3 il banding finto sarebbe 0,037, col grado 2 0,060.
    private fun shade(y: Int): Double {
        val u = 2.0 * y / 400 - 1
        return 1 - 0.15 * u * u + 0.12 * u * u * u * u - 0.05 * u * u * u
    }

    @Test
    fun `l'ombreggiatura curva dell'obiettivo non dà banding finto`() {
        val sensor = FakeSensor()
        val f = sensor.reduce(sensor.pixels { _, y, _ -> 500.0 * shade(y) })
        assertEquals(0.0010647814312425563, f.banding!!, 1e-9)
    }

    @Test
    fun `il PWM per righe dà il banding della v0 sopra l'ombreggiatura`() {
        val sensor = FakeSensor()
        // onda quadra ±10% con periodo di 48 righe (6 gruppi da 8): max − min circa 0,2, il polinomio sovrastima un po'
        val f = sensor.reduce(sensor.pixels { _, y, _ -> 500.0 * shade(y) * (if (sin(2 * PI * y / 48) >= 0) 1.1 else 0.9) })
        assertEquals(0.22826230064858466, f.banding!!, 1e-9)
    }

    @Test
    fun `nessun banding sotto la zona valida, per esempio sul nero tra le patch`() {
        val sensor = FakeSensor()
        assertNull(sensor.reduce(sensor.pixels { _, _, _ -> 0.0 }).banding)
        assertNull(sensor.reduce(sensor.pixels { _, _, _ -> 0.029 * 959 }).banding)
    }

    @Test
    fun `metadati e zone impossibili si rifiutano`() {
        val sensor = FakeSensor()
        val bad = IllegalArgumentException::class.java
        assertThrows(bad) { sensor.meta().copy(black = listOf(64.0, 64.0, 64.0)) }
        assertThrows(bad) { sensor.meta(exposureNs = 0) }
        // 202 × 400: quadranti con un numero diverso di verdi
        assertThrows(bad) { Frame.reduce(ShortArray(202 * 400), 202, 400, Cfa.BGGR, sensor.meta()) }
        // 72 righe = 9 gruppi da 8, meno del doppio dei 5 coefficienti
        assertThrows(bad) { Frame.reduce(ShortArray(200 * 72), 200, 72, Cfa.BGGR, sensor.meta()) }
    }

    @Test
    fun `zona di misura centrata, 20 per cento per 50 per cento, sulla griglia 2x2 come nella v0`() {
        // valori scritti nel CSV della v0 dal Find X9: raw 4096×3072, zona 1640,768,816,1536
        assertEquals(Frame.Zone(1640, 768, 816, 1536), Frame.zone(4096, 3072))
        val z = Frame.zone(4000, 3001)
        assertEquals(0, z.left % 2)
        assertEquals(0, z.top % 2)
        assertEquals(0, z.width % 2)
        assertEquals(0, z.height % 2)
    }

}
