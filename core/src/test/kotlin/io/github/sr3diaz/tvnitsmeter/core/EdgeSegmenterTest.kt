package io.github.sr3diaz.tvnitsmeter.core

import io.github.sr3diaz.tvnitsmeter.core.FakeTrace.Run
import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test

/** Segmentazione per fronti del video 12 (ADR 0026, punto 3). */
class EdgeSegmenterTest {
    private val m = FakeTrace.manifest
    private val seq = m.sequence(12)!!
    private val n = seq.segments.size

    private fun segment(trace: List<FrameSummary>) = Segmenter.segment(trace, m, setOf(12), FakeTrace.onS)
    private fun run(runs: List<Run>) = segment(FakeTrace.gammaFrames(runs))
    private fun index(runs: List<Run>, i: Int) = runs.indexOfFirst { it.label == "segment$i" }
    private fun reasons(r: Segmenter.Result) = r.patches.map { it.reason }
    private fun lostFrom(i: Int) = List(i) { Reason.OK } + List(n - i) { Reason.SINCRONIA_PERSA }

    @Test
    fun `video 12 - tutte le patch abbinate a ogni fase, ognuna dentro il suo segmento`() {
        val runs = FakeTrace.gammaRuns()
        val ends = runs.runningFold(0.0) { acc, r -> acc + r.seconds }.drop(1)
        for (phase in 0 until 27) {
            val start = phase / 100.0
            val trace = FakeTrace.gammaFrames(runs, startS = start)
            val r = segment(trace)
            assertEquals(Reason.OK, r.reason, "fase $phase")
            assertEquals(lostFrom(n), reasons(r), "fase $phase")
            for ((i, p) in r.patches.withIndex()) {
                val end = ends[index(runs, i)]
                val begin = end - runs[index(runs, i)].seconds
                val first = start + trace[p.frames.first].meta.timestampNs / 1e9
                val last = trace[p.frames.last].let { start + (it.meta.timestampNs + it.meta.exposureNs) / 1e9 }
                // la patch inizia entro un giro di frame dal fronte; i frame usati (dal secondo 1) stanno dentro il segmento
                assertEquals(begin, first, 0.3, "inizio $i, fase $phase")
                assertTrue(last <= end, "fine $i, fase $phase: $last oltre $end")
                assertTrue(last > end - 0.8, "fine $i, fase $phase: $last troppo prima di $end")
            }
        }
    }

    @Test
    fun `grigio al 20 percento sotto il 3 percento del fondo scala - trovato lo stesso`() {
        // 100 nits e gamma 2,6: 1,5 nits, cioè l'1,1% a 133 ms; non avrà un numero, ma la sincronia regge
        val r = run(FakeTrace.gammaRuns(white = 100.0, gamma = 2.6))
        assertEquals(lostFrom(n), reasons(r))
    }

    @Test
    fun `cambio tra segmenti vicini appena sopra e appena sotto il 10 percento`() {
        // grigio al 90% (segmento 2) tra due bianchi da 300 nits: dopo − prima, rispetto a prima
        for ((level, expected) in listOf(0.89 to lostFrom(n), 0.92 to lostFrom(1))) {
            val runs = FakeTrace.gammaRuns()
            val i = index(runs, 2)
            runs[i] = runs[i].copy(nits = 300.0 * level)
            assertEquals(expected, reasons(run(runs)), "livello $level")
        }
    }

    @Test
    fun `durata appena dentro e appena fuori il 10 percento`() {
        // 8 s: margine di un giro di frame (0,27 s, 3,3%) sui due fronti
        for ((factor, expected) in listOf(1.06 to lostFrom(n), 1.14 to lostFrom(4), 0.94 to lostFrom(n), 0.86 to lostFrom(4))) {
            val runs = FakeTrace.gammaRuns()
            val i = index(runs, 4)
            runs[i] = runs[i].copy(seconds = runs[i].seconds * factor)
            assertEquals(expected, reasons(run(runs)), "fattore $factor")
        }
    }

    @Test
    fun `fronte in più dentro un segmento - SINCRONIA_PERSA da lì in poi`() {
        val runs = FakeTrace.gammaRuns()
        val i = index(runs, 6)
        val r = runs[i]
        runs[i] = r.copy(seconds = 3.0)
        runs.add(i + 1, Run("lampo", 2.0, 300.0))
        runs.add(i + 2, r.copy(label = "resto", seconds = 3.0))
        assertEquals(lostFrom(6), reasons(run(runs)))
    }

    @Test
    fun `scatto breve che torna al livello di prima non è un fronte`() {
        val runs = FakeTrace.gammaRuns()
        val i = index(runs, 6)
        val r = runs[i]
        runs[i] = r.copy(seconds = 4.0)
        runs.add(i + 1, Run("scatto", 0.5, 300.0))
        runs.add(i + 2, r.copy(label = "resto", seconds = 3.5))
        assertEquals(lostFrom(n), reasons(run(runs)))
    }

    @Test
    fun `rampa lenta di 1,6 s all'inizio di un segmento - un fronte solo (passo 2, BT-1886 -2)`() {
        val runs = FakeTrace.gammaRuns()
        val i = index(runs, 16) // grigio al 20%
        val r = runs[i]
        runs[i] = r.copy(seconds = r.seconds - 1.6)
        runs.addAll(i, (0 until 8).map { Run("rampa", 0.2, r.nits * (0.62 + 0.38 * it / 8)) })
        assertEquals(lostFrom(n), reasons(run(runs)))
    }

    @Test
    fun `bianco saturo al tempo più corto - nessun frame utile, sincronia persa e mai un numero`() {
        // a 8,33 ms con la K della v0 l'80% del fondo scala vale circa 1750 nits
        val trace = FakeTrace.gammaFrames(FakeTrace.gammaRuns(white = 3000.0))
        assertTrue(segment(trace).patches.filter { it.segment.role == "gammaWhite" }.none { it.reason == Reason.OK })
    }

    @Test
    fun `cattura interrotta dopo il preambolo - tutte le patch perse`() {
        val trace = FakeTrace.gammaFrames()
        val cut = trace.filter { it.meta.timestampNs < 25e9 }
        val r = segment(cut)
        assertEquals(Reason.OK, r.reason)
        assertEquals(lostFrom(0), reasons(r))
    }

    @Test
    fun `cattura finita prima dell'ultimo fronte - persa solo l'ultima patch`() {
        val end = FakeTrace.gammaRuns().sumOf { it.seconds } - m.gapS
        val trace = FakeTrace.gammaFrames().filter { 0.3 + it.meta.timestampNs / 1e9 < end - 0.5 }
        assertEquals(lostFrom(n - 1), reasons(segment(trace)))
    }

    @Test
    fun `video 12 con un altro pulsante - VIDEO_NON_VALIDO`() {
        val r = Segmenter.segment(FakeTrace.gammaFrames(), m, setOf(2), FakeTrace.onS)
        assertEquals(Reason.VIDEO_NON_VALIDO, r.reason)
        assertTrue(r.patches.isEmpty())
    }

    @Test
    fun `la cattura del video 12 si ferma 15 s dopo la fine - nessun nero tra le patch`() {
        // 159,2 s è la durata del file (m5b.md)
        assertEquals(159.2 + 15, Segmenter.captureLimitS(m, seq), 0.05)
    }
}
