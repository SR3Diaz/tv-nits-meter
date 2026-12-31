package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Test
import java.io.File

/** Prova breve che sceglie la scala dei tempi (ADR 0058): video in pausa sul bianco, tre tempi in rotazione. */
class ScaleProbeTest {
    /** Schermo fermo con luce [s] (DN/s) per [seconds]; [modify] riceve anche il numero del frame. */
    private fun still(s: Double = 13_000.0, seconds: Double = ScaleProbe.CAPTURE_S, modify: (Int, FrameSummary) -> FrameSummary = { _, f -> f }) =
        FakeTrace.frames(
            listOf(FakeTrace.Run("bianco", seconds, s * FakeTrace.K)), startS = 0.0, tailS = 0.0,
            exposures = FakeTrace.GAMMA_EXPOSURES_NS, stepsNs = FakeTrace.GAMMA_STEPS_NS,
        ).mapIndexed(modify)

    private fun choose(trace: List<FrameSummary>, stop: Reason? = null) = ScaleProbe.choose(trace, stop, 100)
    private fun scaled(f: FrameSummary, x: Double) = FakeTrace.summary(f.meta, f.s * x)

    /** Sfarfallio finto al tempo più corto: un frame sopra e uno sotto di [a]. */
    private fun flickering(a: Double, seconds: Double = ScaleProbe.CAPTURE_S) = still(seconds = seconds) { i, f ->
        if (f.meta.exposureNs == FakeTrace.GAMMA_EXPOSURES_NS[0]) scaled(f, if (i / 3 % 2 == 0) 1 + a else 1 - a) else f
    }

    private fun again(reason: Reason) = ScaleProbe.Result(null, null, reason)

    @Test
    fun `luce ferma - resta la prima scelta`() {
        val r = choose(still())
        assertEquals(GammaScale.HZ_120 to Reason.OK, r.scale to r.reason)
        assertEquals(0.0, r.flicker!!.number, 1e-9)
        assertEquals(Kind.MISURATO, r.flicker.kind)
    }

    /**
     * Due tempi validi (a 133 ms il bianco satura), metà delle differenze vale circa ±2a e metà 0: deviazione 2a / √2,
     * CV = 2a / √2 / √2 = a. Il limite del 3% è quello della misura intera.
     */
    @Test
    fun `sfarfallio appena sotto e appena sopra il 3 percento`() {
        for ((a, scale) in listOf(0.028 to GammaScale.HZ_120, 0.032 to GammaScale.HZ_100)) {
            val r = choose(flickering(a))
            assertEquals(scale, r.scale, "$a")
            assertEquals(a, r.flicker!!.number, 0.001, "$a")
        }
    }

    @Test
    fun `bianco vero della LG - 10, 40, 120`() {
        val r = choose(V0Capture.read(File("src/test/resources/lg-primo-bianco/frames.csv")))
        assertEquals(GammaScale.HZ_100 to Reason.OK, r.scale to r.reason)
    }

    @Test
    fun `bianco che manca o troppo scuro - si ripete, appena sotto il 3 percento del fondo scala al tempo più corto`() {
        assertEquals(again(Reason.SEGNALE_BASSO), choose(still(0.0)))
        assertEquals(again(Reason.SEGNALE_BASSO), choose(still(1930.0))) // il grigio iniziale del video sulla LG
        // a mano: 0,03 · 959 / 0,008333333 s = 3452,4 DN/s
        assertEquals(again(Reason.SEGNALE_BASSO), choose(still(3440.0)))
        assertEquals(GammaScale.HZ_120, choose(still(3465.0)).scale)
    }

    @Test
    fun `bianco saturo anche al tempo più corto - si ripete`() {
        // a mano: 0,80 · 959 / 0,008333333 s = 92064 DN/s
        assertEquals(GammaScale.HZ_120, choose(still(91_500.0)).scale)
        assertEquals(again(Reason.SATURO), choose(still(92_600.0)))
    }

    @Test
    fun `frame pochi o nessuno - si ripete, servono 10 frame al tempo più corto dopo il primo secondo`() {
        assertEquals(again(Reason.POCHI_FRAME), choose(emptyList()))
        val trace = still()
        val short = { n: Int ->
            val kept = trace.withIndex().filter { (_, f) -> f.meta.timestampNs >= 1e9 && f.meta.exposureNs == FakeTrace.GAMMA_EXPOSURES_NS[0] }.map { it.index }
            trace.take(kept[n - 1] + 1)
        }
        assertEquals(again(Reason.POCHI_FRAME), choose(short(9)))
        assertEquals(GammaScale.HZ_120, choose(short(10)).scale)
    }

    @Test
    fun `video che scorre dal bianco al grigio al 90 percento - si ripete, non passa per sfarfallio`() {
        val moving = still { i, f -> if (i > 45) scaled(f, 0.79) else f }
        assertEquals(again(Reason.SINCRONIA_PERSA), choose(moving))
        // un calo lento sotto il 10% non ferma la prova
        assertEquals(GammaScale.HZ_120, choose(still { i, f -> scaled(f, 1 - 0.001 * i) }).scale)
    }

    @Test
    fun `cattura interrotta o parametri cambiati - si ripete`() {
        for (stop in listOf(Reason.INTERROTTA, Reason.CAMERA_ERRORE)) assertEquals(again(stop), choose(still(), stop))
        assertEquals(again(Reason.PARAMETRI_CAMBIATI), choose(still { _, f -> f.copy(meta = f.meta.copy(iso = 200)) }))
    }

    /** CSV di una misura intera con luce ±[a] a giri alterni al tempo più corto, solo in [where]: CV = 2a / √2, come in GammaTest. */
    private fun measured(a: Double, scale: GammaScale = GammaScale.HZ_120, where: Set<String>? = null): String {
        val m = FakeTrace.manifest
        var i = 0
        val trace = FakeTrace.frames(FakeTrace.gammaRuns(), exposures = scale.exposureNs, stepsNs = FakeTrace.GAMMA_STEPS_NS, average = true) { f, run ->
            if (f.meta.exposureNs == scale.exposureNs[0]) i++
            if (where == null || run?.label in where) scaled(f, 1 + a * if (i % 2 == 0) 1 else -1) else f
        }
        val info = Csv.Info("", "tv", "Film", null, "", origin = FakeTrace.origin)
        return Capture.measurement(trace, null, m, m.sequence(12)!!, null, 100, FakeTrace.K, info, emptyList()).csv
    }

    @Test
    fun `prova sotto il 3 percento, misura sopra - la successiva usa 10, 40, 120`() {
        assertEquals(GammaScale.HZ_120, choose(flickering(0.028)).scale)
        val rejected = measured(0.0225)
        assertEquals(Reason.BANDING.name to GammaScale.HZ_120, Csv.header(rejected).let { it["reason"] to Csv.gammaScale(it) })
        assertEquals(GammaScale.HZ_100, retry(rejected, mode = " film"))
        // rifiutata anche così: nessun'altra scala da proporre
        val again = measured(0.0225, GammaScale.HZ_100)
        assertEquals(Reason.BANDING.name to GammaScale.HZ_100, Csv.header(again).let { it["reason"] to Csv.gammaScale(it) })
        assertNull(retry(again, rejected))
    }

    private fun next(vararg texts: String, mode: String = "Film") = ScaleProbe.next(texts.asSequence(), "tv", mode)
    private fun retry(vararg texts: String, mode: String = "Film") = next(*texts, mode = mode).retry
    private fun String.dated(date: String) = replaceFirst("# date=\n", "# date=$date\n")
    private fun greys(csv: String) = Csv.report(csv)!!.readings.filter { it.role == "gammaGrey" }

    @Test
    fun `basta un grigio scartato per sfarfallio, suo o dei bianchi vicini - la successiva usa 10, 40, 120 (regola 10)`() {
        // nel video: segment4 è il grigio al 80 percento, segment3 e segment5 i suoi bianchi
        for (where in listOf(setOf("segment4"), setOf("segment3", "segment5"))) {
            val partial = measured(0.0225, where = where).dated("2026-12-30T21:00")
            assertEquals(Reason.OK.name, Csv.header(partial)["reason"])
            assertEquals(listOf(765), greys(partial).filter { it.reason == Reason.BANDING }.map { it.code })
            assertEquals(7, greys(partial).count { it.gamma != null })
            assertEquals(ScaleProbe.Next(GammaScale.HZ_100, null, false), next(partial))
            // anche in un file della versione 4, senza la chiave dei tempi
            val v4 = partial.replaceFirst("# schemaVersion=5\n", "# schemaVersion=4\n").replaceFirst("# gammaScale=8.33/33.3/133\n", "")
            assertEquals(GammaScale.HZ_100, retry(v4))
            // la casella non ripropone i tempi di questa, nemmeno per un'altra modalità
            assertEquals(ScaleProbe.Next(null, null, false), next(partial, mode = "Gioco"))
            // un'altra di prima, intera, resta il confronto possibile
            val whole = measured(0.0).dated("2026-12-30T20:00")
            assertEquals("2026-12-30T20:00", next(partial, whole).earlier!!.date)
        }
        // un solo bianco sfarfalla: ogni grigio ha ancora l'altro, nessuno è scartato
        val oneWhite = measured(0.0225, where = setOf("segment3"))
        assertEquals(8, greys(oneWhite).count { it.gamma != null })
        assertNull(retry(oneWhite))
        // con 10, 40, 120 non c'è un'altra scala da proporre: si tengono quei tempi
        val slow = measured(0.0225, GammaScale.HZ_100, setOf("segment4"))
        assertEquals(listOf(null, GammaScale.HZ_100, true), next(slow).let { listOf(it.retry, it.earlier!!.scale, it.sameTimes) })
    }

    @Test
    fun `un grigio che manca per un altro motivo non cambia i tempi, uno per sfarfallio sì anche in una misura rifiutata`() {
        val partial = measured(0.0225, where = setOf("segment4"))
        val dark = partial.replace(",BANDING,765,", ",SEGNALE_BASSO,765,")
        assertEquals(listOf(Reason.SEGNALE_BASSO), greys(dark).filter { it.gamma == null }.map { it.reason })
        assertNull(retry(dark))
        assertEquals(GammaScale.HZ_100, retry(partial.replaceFirst("# reason=OK\n", "# reason=SEGNALE_BASSO\n")))
    }

    @Test
    fun `dopo due rifiuti torna la prova breve, senza casella già spuntata (regola 11)`() {
        val whole = measured(0.0).dated("2026-12-30T20:00")
        val first = measured(0.0225)
        val second = measured(0.0225, GammaScale.HZ_100)
        // senza rifiuti la casella è spuntata nella stessa modalità, non in un'altra
        assertEquals(true, next(whole).sameTimes)
        assertEquals(false, next(whole, mode = "Gioco").sameTimes)
        assertEquals(GammaScale.HZ_100 to false, next(first, whole).let { it.retry to it.sameTimes })
        val back = next(second, first, whole)
        assertNull(back.retry)
        assertEquals("2026-12-30T20:00", back.earlier!!.date)
        assertEquals(false, back.sameTimes)
        // con 10, 40, 120 un rifiuto per un altro motivo non dice niente sui tempi: la casella resta com'era
        val offCentre = measured(0.0225, GammaScale.HZ_100, setOf("segment4")).replaceFirst("# reason=OK\n", "# reason=NON_RIEMPITA\n")
        assertEquals(null to true, next(offCentre, measured(0.0, GammaScale.HZ_100)).let { it.retry to it.sameTimes })
    }

    @Test
    fun `dopo un rifiuto conta l'ultima misura che dice qualcosa sullo sfarfallio, della stessa TV e modalità`() {
        val rejected = measured(0.0225)
        val good = measured(0.0)
        val stopped = good.replaceFirst("# reason=OK\n", "# reason=INTERROTTA\n")
        val otherTv = good.replaceFirst("# tvId=tv\n", "# tvId=altra\n")
        val otherMode = good.replaceFirst("# pictureMode=Film\n", "# pictureMode=Gioco\n")
        assertEquals(GammaScale.HZ_100, retry(stopped, otherTv, otherMode, rejected, good))
        assertNull(retry(good, rejected))
        assertNull(retry(rejected.replaceFirst("# schemaVersion=5\n", "# schemaVersion=1\n")))
        assertEquals(ScaleProbe.Next(null, null, false), next())
    }

    @Test
    fun `scala riconosciuta dai tempi usati, entro l'1 percento`() {
        fun of(vararg ms: Double) = GammaScale.of(
            FakeTrace.frames(listOf(FakeTrace.Run("bianco", 6.0, 200.0)), exposures = ms.map { (it * 1e6).toLong() }),
        )
        assertEquals(GammaScale.HZ_120, of(8.333, 33.333, 133.333))
        assertEquals(GammaScale.HZ_100, of(10.0, 40.0, 120.0))
        assertEquals(GammaScale.HZ_100, of(10.09, 40.0, 120.0))
        assertNull(of(10.11, 40.0, 120.0))
        assertNull(of(10.0, 40.0))
        assertNull(of(50.0, 100.0))
        assertNull(GammaScale.of(emptyList()))
        assertEquals(listOf(10_000_000L, 40_000_000L, 120_000_000L), GammaScale.HZ_100.exposureNs)
    }
}
