package io.github.sr3diaz.tvnitsmeter.core

import io.github.sr3diaz.tvnitsmeter.core.FakeTrace.Run
import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test

class SegmenterTest {
    private val m = FakeTrace.manifest
    private val hdr = m.sequence(2)!!
    private val measure = setOf(2, 3)

    private fun run(runs: List<Run>, allowed: Set<Int> = measure) =
        Segmenter.segment(FakeTrace.frames(runs), m, allowed, FakeTrace.onS)

    private fun segmentIndex(runs: List<Run>, i: Int) = runs.indexOfFirst { it.label == "segment$i" }

    @Test
    fun `soglia acceso - 10 nits in DN al secondo con la k data`() {
        assertEquals(10.0 / 0.02, Segmenter.onS(0.02), 1e-9)
    }

    @Test
    fun `traccia perfetta - ID e versione dal preambolo, tutte le patch abbinate in ordine`() {
        val r = run(FakeTrace.runs(hdr))
        assertEquals(Reason.OK, r.reason)
        assertEquals(hdr, r.sequence)
        assertEquals(List(8) { Reason.OK }, r.patches.map { it.reason })
        // ogni patch ha i frame della sua durata a 15 frame al secondo, senza l'ultimo (sezione 2)
        for ((p, seg) in r.patches.zip(hdr.segments)) {
            assertEquals(seg, p.segment)
            assertEquals(seg.durationS * 15, p.frames.count() + 1.0, 1.0, seg.toString())
        }
    }

    @Test
    fun `frame a intervalli irregolari - preambolo e patch riconosciuti a ogni fase (M4, 2026-12-14)`() {
        // con la scala da 143 ms un frame lungo è seguito da 208 ms senza frame: misurare con il passo mediano (60 ms)
        // accorciava gli impulsi fino a 0,2 s e l'impulso d'inizio da 1 s finiva sotto 0,9 s
        val cal = m.sequence(1)!!
        for (phase in 0 until 35) {
            val frames = FakeTrace.frames(
                FakeTrace.runs(cal), startS = phase / 100.0,
                exposures = FakeTrace.LADDER_EXPOSURES_NS, stepsNs = FakeTrace.LADDER_STEPS_NS, average = true,
            )
            val r = Segmenter.segment(frames, m, setOf(1), FakeTrace.onS)
            assertEquals(Reason.OK, r.reason, "fase $phase")
            assertEquals(List(cal.segments.size) { Reason.OK }, r.patches.map { it.reason }, "fase $phase")
        }
    }

    @Test
    fun `impulso d'inizio misurato corto - riconosciuto fino alla soglia dei bit (ADR 0018)`() {
        // con frame lunghi l'impulso da 1 s può risultare 0,7 s: il gruppo dei 9 impulsi lo riconosce comunque
        for ((seconds, expected) in listOf(0.7 to Reason.OK, 0.5 to Reason.SINCRONIA_PERSA)) {
            val runs = FakeTrace.runs(hdr)
            val i = runs.indexOfFirst { it.label == "start" }
            runs[i] = runs[i].copy(seconds = seconds)
            assertEquals(expected, run(runs).reason, "inizio $seconds s")
        }
    }

    @Test
    fun `lampo vicino all'impulso d'inizio - mai un video sbagliato preso per buono (ADR 0018)`() {
        // un lampo da 0,7 s a 0,5 s dall'inizio sposta il gruppo di un impulso: ID e versione non tornano
        val runs = FakeTrace.runs(hdr)
        val i = runs.indexOfFirst { it.label == "start" }
        runs.addAll(i, listOf(Run("lampo", 0.7, 30.0), Run("nero", 0.5, 0.0)))
        val r = run(runs)
        assertEquals(Reason.VIDEO_NON_VALIDO, r.reason)
        assertTrue(r.patches.isEmpty())
    }

    @Test
    fun `soglia acceso appena sopra e appena sotto`() {
        for ((factor, expected) in listOf(1.01 to Reason.OK, 0.99 to Reason.SINCRONIA_PERSA)) {
            val runs = FakeTrace.runs(hdr)
            val i = segmentIndex(runs, 7)
            runs[i] = runs[i].copy(nits = Thresholds.ON_NITS * factor)
            assertEquals(expected, run(runs).patches[7].reason, "fattore $factor")
        }
    }

    @Test
    fun `durata appena dentro e appena fuori il 10 percento`() {
        for ((factor, expected) in listOf(1.09 to Reason.OK, 1.11 to Reason.SINCRONIA_PERSA, 0.91 to Reason.OK, 0.89 to Reason.SINCRONIA_PERSA)) {
            val runs = FakeTrace.runs(hdr)
            val i = segmentIndex(runs, 3)
            runs[i] = runs[i].copy(seconds = runs[i].seconds * factor)
            val reasons = run(runs).patches.map { it.reason }
            assertEquals(List(3) { Reason.OK }, reasons.take(3), "fattore $factor")
            assertEquals(List(5) { expected }, reasons.drop(3), "fattore $factor")
        }
    }

    @Test
    fun `tratto mancante - SINCRONIA_PERSA da lì in poi, le patch prima restano valide`() {
        val runs = FakeTrace.runs(hdr)
        val i = segmentIndex(runs, 4)
        runs[i] = runs[i].copy(nits = 0.0)
        val reasons = run(runs).patches.map { it.reason }
        assertEquals(List(4) { Reason.OK } + List(4) { Reason.SINCRONIA_PERSA }, reasons)
    }

    @Test
    fun `tratto in più tra due patch - SINCRONIA_PERSA dalla patch dopo`() {
        val runs = FakeTrace.runs(hdr)
        val gap = segmentIndex(runs, 2) + 1
        runs[gap] = runs[gap].copy(seconds = 2.0)
        runs.add(gap + 1, Run("lampo", 1.0, 30.0))
        runs.add(gap + 2, Run("gap", 2.0, 0.0))
        val reasons = run(runs).patches.map { it.reason }
        assertEquals(List(3) { Reason.OK } + List(5) { Reason.SINCRONIA_PERSA }, reasons)
    }

    @Test
    fun `lampi falsi prima del preambolo e dopo l'ultima patch non contano (v0, 16-25 nits)`() {
        val runs = FakeTrace.runs(hdr)
        runs[0] = Run("lead", 4.0, 0.0)
        runs.addAll(1, listOf(Run("lampo", 0.4, 25.0), Run("nero", 6.0, 0.0)))
        runs.addAll(listOf(Run("lampo", 0.3, 16.0), Run("nero", 2.0, 0.0)))
        val r = run(runs)
        assertEquals(Reason.OK, r.reason)
        assertEquals(List(8) { Reason.OK }, r.patches.map { it.reason })
    }

    @Test
    fun `ID sconosciuto - VIDEO_NON_VALIDO`() {
        val r = run(FakeTrace.runs(hdr.copy(id = 5)))
        assertEquals(Reason.VIDEO_NON_VALIDO, r.reason)
        assertTrue(r.patches.isEmpty())
    }

    @Test
    fun `versione diversa da quella del manifest - VIDEO_NON_VALIDO`() {
        assertEquals(Reason.VIDEO_NON_VALIDO, run(FakeTrace.runs(hdr.copy(version = 2))).reason)
    }

    @Test
    fun `video di misura avviato con Calibra - VIDEO_NON_VALIDO`() {
        assertEquals(Reason.VIDEO_NON_VALIDO, run(FakeTrace.runs(hdr), allowed = setOf(1)).reason)
        assertEquals(Reason.OK, run(FakeTrace.runs(m.sequence(1)!!), allowed = setOf(1)).reason)
    }

    @Test
    fun `senza preambolo - SINCRONIA_PERSA`() {
        val runs = FakeTrace.runs(hdr).map { if (it.label.startsWith("bit") || it.label == "start") it.copy(nits = 0.0) else it }
        val r = run(runs)
        assertEquals(Reason.SINCRONIA_PERSA, r.reason)
        assertTrue(r.patches.isEmpty())
    }

    @Test
    fun `la cattura si ferma 15 s dopo la fine del video`() {
        // calibrazione, ID 1 e versione 1 = bit 0001 0001: nero 10 s, inizio 1 s, 9 pause e 6 bit 0 da 10 frame a 24 fps,
        // 2 bit 1 da 19 frame, 4 pause da 5 s, patch 8 + 14 + 8 s, più 15 s
        val expected = 10 + 1 + 15 * 10 / 24.0 + 2 * 19 / 24.0 + 4 * 5 + 30 + 15
        assertEquals(expected, Segmenter.captureLimitS(m, m.sequence(1)!!), 1e-9)
    }
}
