package io.github.sr3diaz.tvnitsmeter.core

import io.github.sr3diaz.tvnitsmeter.core.FakeTrace.K
import io.github.sr3diaz.tvnitsmeter.core.FakeTrace.Run
import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test
import kotlin.math.pow

class CalibrationTest {
    private val m = FakeTrace.manifest
    private val cal = m.sequence(1)!!
    private val session = Acceptance.Session(iso = 100, focus = 0f, aperture = 1.6f, physicalId = null)
    // scala centrata con la k vera: 203,7 nits al 20% del fondo scala nel centro (sezione 4)
    private val ladder = ExposureLadder.forCalibration(959.0, 1.6, 100, K, 100_000L..32_000_000_000L, 66_666_667L)

    private fun calibrate(
        runs: List<Run> = FakeTrace.runs(cal),
        modify: (FrameSummary, Run?) -> FrameSummary = { f, _ -> f },
    ): Calibration {
        val trace = FakeTrace.frames(runs, exposures = ladder.exposureNs, modify = modify)
        val seg = Segmenter.segment(trace, m, setOf(1), FakeTrace.onS)
        return Calibration.from(seg, trace, session)
    }

    private fun scaled(role: String, factor: Double) = FakeTrace.runs(cal).map {
        val i = cal.segments.indexOfFirst { s -> s.role == role }
        if (it.label == "segment$i") it.copy(nits = it.nits * factor) else it
    }

    @Test
    fun `calibrazione perfetta - k vera, rapporti della curva PQ`() {
        val c = calibrate()
        assertEquals(Reason.OK, c.reason)
        // la traccia finta dà S = nits / K senza rumore: k deve tornare K
        assertEquals(K, c.k!!, K * 1e-9)
        assertEquals(203.703 / 99.913, c.ratio203over100!!, 1e-9)
        assertEquals(401.455 / 203.703, c.ratio400over203!!, 1e-9)
        assertEquals(0.0, c.stepRatioMedian!!, 1e-12)
        assertEquals(0.5, c.rOverG!!, 1e-12)
        assertEquals(List(4) { 1.0 }, c.quadShape)
    }

    @Test
    fun `rapporti appena dentro e appena fuori il 5 percento - FORMA_PQ`() {
        for ((role, factor, expected) in listOf(
            Triple("shape400", 1.049, Reason.OK), Triple("shape400", 1.051, Reason.FORMA_PQ),
            Triple("shape100", 1 / 1.049, Reason.OK), Triple("shape100", 1 / 1.051, Reason.FORMA_PQ),
        )) {
            assertEquals(expected, calibrate(scaled(role, factor)).reason, "$role × $factor")
        }
    }

    @Test
    fun `TV uniformemente più luminosa del 20 percento - passa (limite noto, sezione 3)`() {
        // Un errore uniforme del tracking PQ non si vede dall'interno: rapporti giusti, k più piccola del 20%.
        // Per questo i nits restano STIMATI.
        val runs = FakeTrace.runs(cal).map { if (it.label.startsWith("segment")) it.copy(nits = it.nits * 1.2) else it }
        val c = calibrate(runs)
        assertEquals(Reason.OK, c.reason)
        assertEquals(K / 1.2, c.k!!, K * 1e-9)
    }

    @Test
    fun `centratura sbagliata - SATURO o SEGNALE_BASSO, mai NON_LINEARE`() {
        // la stima nominale sbaglia di [ev]: tutta la scala si sposta, la TV resta la stessa
        fun shifted(ev: Double): Calibration {
            val exposures = ladder.exposureNs.map { (it * 2.0.pow(ev)).toLong() }
            val trace = FakeTrace.frames(FakeTrace.runs(cal), exposures = exposures)
            return Calibration.from(Segmenter.segment(trace, m, setOf(1), FakeTrace.onS), trace, session)
        }
        // ±2 EV passano (sezione 4)
        assertEquals(Reason.OK, shifted(2.0).reason)
        assertEquals(Reason.OK, shifted(-2.0).reason)
        // +2,5 EV: la patch a 400 ha un solo gradino valido. Verso il basso il limite al 3% (ADR 0011) lascia più
        // margine: serve circa −3,7 EV perché la patch a 100 perda il secondo gradino.
        for ((ev, expected) in listOf(2.5 to Reason.SATURO, -4.0 to Reason.SEGNALE_BASSO)) {
            val c = shifted(ev)
            assertEquals(expected, c.reason, "$ev EV")
            assertTrue(Reason.NON_LINEARE !in c.patchReasons.values, "$ev EV")
        }
    }

    @Test
    fun `ISO cambiato su tutta una patch - PARAMETRI_CAMBIATI`() {
        val c = calibrate { f, run -> if (run?.label == "segment2") f.copy(meta = f.meta.copy(iso = 200)) else f }
        assertEquals(Reason.PARAMETRI_CAMBIATI, c.reason)
        assertEquals(Reason.PARAMETRI_CAMBIATI, c.patchReasons["shape400"])
        assertEquals(Reason.OK, c.patchReasons["anchor203"])
    }

    @Test
    fun `video sbagliato - il motivo della segmentazione passa alla calibrazione`() {
        val trace = FakeTrace.frames(FakeTrace.runs(m.sequence(2)!!), exposures = ladder.exposureNs)
        val c = Calibration.from(Segmenter.segment(trace, m, setOf(1), FakeTrace.onS), trace, session)
        assertEquals(Reason.VIDEO_NON_VALIDO, c.reason)
        assertNull(c.k)
    }
}
