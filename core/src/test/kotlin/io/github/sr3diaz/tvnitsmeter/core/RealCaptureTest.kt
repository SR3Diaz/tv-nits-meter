package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test
import java.io.File

/**
 * Cattura vera del QN90A in Gioco SDR 13 / 38, ridotta alle colonne che servono. Gli attesi vengono da
 * tools/v0/gamma_info.py sulla stessa cattura; tools/v0/test_gamma_info.py controlla lo script sullo stesso file.
 */
class RealCaptureTest {
    private val trace = V0Capture.read(File("src/test/resources/gamma-gioco-c13-l38/frames.csv"))
    private val r = Csv.report(V0Capture.outcome(trace).csv)!!

    @Test
    fun `gamma senza calibrazione - gli stessi numeri dello script, 2,173`() {
        assertEquals(Reason.OK, r.reason)
        assertEquals(2.172772, r.gammaMean!!.number, 1e-5)
        val expected = mapOf(852 to 2.108130, 765 to 2.157962, 677 to 2.171819, 590 to 2.168140, 502 to 2.158058, 414 to 2.163198, 327 to 2.176919, 239 to 2.177363)
        assertEquals(expected.keys, r.readings.filter { it.gamma != null }.map { it.code }.toSet())
        for ((code, gamma) in expected) assertEquals(gamma, r.readings.single { it.code == code }.gamma!!.number, 1e-5, "$code")
    }

    @Test
    fun `telefono che non riporta fuoco e apertura - gli stessi numeri, campi vuoti nel CSV (ADR 0038)`() {
        val blind = trace.map { it.copy(meta = it.meta.copy(focus = Float.NaN, aperture = Float.NaN)) }
        val csv = V0Capture.outcome(blind, ExposureLadder.UNKNOWN_APERTURE.toDouble()).csv
        assertEquals(r.readings, Csv.report(csv)!!.readings)
        assertEquals(r.gammaMean, Csv.report(csv)!!.gammaMean)
        assertTrue("NaN" !in csv)
    }

    @Test
    fun `apertura sbagliata nella stima nominale - sposta solo la soglia di acceso, non i numeri`() {
        for (aperture in listOf(1.2, 2.8)) assertEquals(r.readings, Csv.report(V0Capture.outcome(trace, aperture).csv)!!.readings, "f/$aperture")
    }

    @Test
    fun `nessun nits senza calibrazione`() {
        assertNull(r.whiteNits)
        assertNull(r.anchorNits)
    }
}
