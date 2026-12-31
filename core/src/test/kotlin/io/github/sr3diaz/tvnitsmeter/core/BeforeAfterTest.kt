package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test
import java.io.File

/** Confronto prima / dopo (ADR 0041), sulla cattura vera di Gioco 13 / 38. */
class BeforeAfterTest {
    private val csv = V0Capture.outcome(V0Capture.read(File("src/test/resources/gamma-gioco-c13-l38/frames.csv"))).csv
    private fun report(date: String, text: String = csv) = Csv.report(text.replace(Regex("# date=.*"), "# date=$date"))!!
    private val before = report("2026-12-20 21:00:00")

    /** Come [before], ma con il grigio [code] più chiaro di [lift] nei quadranti dati. */
    private fun changed(code: Int, lift: List<Double>): Csv.Report {
        val x = before.readings.single { it.code == code }
        val y = x.copy(
            ratioWhite = Value(x.ratioWhite!!.number * lift.average(), Kind.MISURATO),
            gamma = Value(Math.log(x.ratioWhite.number * lift.average()) / Math.log(Gamma.signal(code)), Kind.MISURATO),
            quadRatios = x.quadRatios!!.zip(lift) { q, l -> Value(q.number * l, Kind.MISURATO) },
        )
        return report("2026-12-20 21:10:00").copy(readings = before.readings.map { if (it.code == code) y else it })
    }

    @Test
    fun `cambia solo il grigio cambiato, con l'intervallo dei quadranti`() {
        val r = BeforeAfter.of(before, changed(239, listOf(1.02, 1.04, 1.06, 1.08)))!!
        assertEquals(listOf(852, 765, 677, 590, 502, 414, 327, 239), r.rows.map { it.code })
        val dark = r.rows.last()
        for ((expected, got) in listOf(0.05 to dark.light, 0.02 to dark.low!!, 0.08 to dark.high!!)) assertEquals(expected, got.number, 1e-12)
        assertEquals(Kind.MISURATO, dark.light.kind)
        for (x in r.rows.dropLast(1)) assertEquals(0.0, x.light.number, 1e-12)
        assertEquals(before.gammaMean!!.number, r.meanBefore.number, 1e-12)
        assertTrue(r.meanAfter.number < r.meanBefore.number)
    }

    @Test
    fun `solo i grigi letti in tutte e due - anche le medie si rifanno su quelli`() {
        val less = before.copy(readings = before.readings.map { if (it.code == 239) it.copy(gamma = null, ratioWhite = null, reason = Reason.SEGNALE_BASSO) else it })
        val r = BeforeAfter.of(before, less)!!
        assertEquals(7, r.rows.size)
        assertEquals(r.meanBefore, r.meanAfter)
        assertEquals(Gamma.meanOf(less.readings), r.meanBefore)
        assertNull(BeforeAfter.of(before, before.copy(readings = emptyList())))
        // CSV della versione 3: senza quadranti resta lo scarto, senza intervallo
        val old = before.copy(readings = before.readings.map { it.copy(quadRatios = null) })
        assertNull(BeforeAfter.of(old, before)!!.rows[0].low)
    }

    private val h264 = csv.replace("# video=12.1\n", "# video=12.2\n")

    /** Il 90% ha lo stesso codice nei due video (ADR 0042): senza il blocco uscirebbe un confronto su quel solo grigio. */
    @Test
    fun `HEVC e H 264 non si confrontano, nemmeno sul grigio in comune`() {
        val other = report("2026-12-20 21:10:00", h264)
        assertEquals(1 to 2, before.videoVersion to other.videoVersion)
        assertEquals(setOf(852), FakeTrace.manifest.sequences.filter { it.id == Gamma.VIDEO_ID }
            .map { s -> s.segments.filter { it.role == "gammaGrey" }.map { it.code }.toSet() }.reduce(Set<Int>::intersect))
        assertNull(BeforeAfter.of(before, other))
        assertNull(BeforeAfter.of(other, before))
        assertEquals(emptyList<Csv.Report>(), BeforeAfter.candidates(other, listOf(before)))
        assertEquals(8, BeforeAfter.of(other, other)!!.rows.size)
        // versione illeggibile: meglio nessun confronto che uno dubbio
        assertNull(BeforeAfter.of(before.copy(videoVersion = null), before.copy(videoVersion = null)))
    }

    @Test
    fun `si propongono solo misure riuscite, della stessa TV e di prima`() {
        val after = report("2026-12-20 21:10:00")
        val all = listOf(
            before, report("2026-12-20 21:05:00"), after, report("2026-12-20 21:20:00"),
            report("2026-12-20 21:06:00", h264), before.copy(tvId = "altra"), before.copy(reason = Reason.SINCRONIA_PERSA), before.copy(videoId = 2),
        )
        assertEquals(listOf("2026-12-20 21:05:00", "2026-12-20 21:00:00"), BeforeAfter.candidates(after, all).map { it.date })
    }

    private val slow = csv.replace("# gammaScale=8.33/33.3/133\n", "# gammaScale=10/40/120\n")

    @Test
    fun `scale di tempi diverse non si confrontano (ADR 0058)`() {
        val other = report("2026-12-20 21:10:00", slow)
        assertEquals(GammaScale.HZ_120 to GammaScale.HZ_100, before.gammaScale to other.gammaScale)
        assertNull(BeforeAfter.of(before, other))
        assertEquals(emptyList<Csv.Report>(), BeforeAfter.candidates(other, listOf(before)))
        assertEquals(8, BeforeAfter.of(report("2026-12-20 21:00:00", slow), other)!!.rows.size)
        // tempi di nessuna scala: meglio nessun confronto che uno dubbio
        val unknown = report("2026-12-20 21:10:00", csv.replace("# gammaScale=8.33/33.3/133\n", "# gammaScale=\n"))
        assertNull(unknown.gammaScale)
        assertNull(BeforeAfter.of(unknown, unknown))
    }

    @Test
    fun `misura da cui prendere i tempi - la più recente riuscita di quella TV, anche in un file della versione 4`() {
        val v4 = csv.replace("# schemaVersion=5\n", "# schemaVersion=4\n").replace("# gammaScale=8.33/33.3/133\n", "")
        val failed = slow.replaceFirst("# reason=OK\n", "# reason=BANDING\n")
        val other = slow.replaceFirst("# tvId=tv\n", "# tvId=altra\n")
        val cross = slow.replaceFirst(Regex("# video=12.*\n"), "# video=3.1\n")
        val old = slow.replace("# schemaVersion=5\n", "# schemaVersion=1\n")
        assertEquals(GammaScale.HZ_100, BeforeAfter.earlier(sequenceOf(slow, v4), "tv")!!.scale)
        val found = BeforeAfter.earlier(sequenceOf(failed, other, cross, old, v4, slow), "tv")!!
        assertEquals(GammaScale.HZ_120 to "prova", found.scale to found.pictureMode)
        assertNull(BeforeAfter.earlier(sequenceOf(failed, other, cross, old), "tv"))
    }
}
