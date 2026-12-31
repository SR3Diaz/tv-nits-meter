package io.github.sr3diaz.tvnitsmeter.core

import io.github.sr3diaz.tvnitsmeter.core.FakeTrace.K
import io.github.sr3diaz.tvnitsmeter.core.FakeTrace.Run
import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertFalse
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test

class MeasurementTest {
    private val m = FakeTrace.manifest
    private val hdr = m.sequence(2)!!
    private val session = Acceptance.Session(iso = 100, focus = 0f, aperture = 1.6f, physicalId = null)
    private val range = 100_000L..32_000_000_000L
    private val frameNs = 66_666_667L

    // calibrazione della sessione dal video di calibrazione finto: k = K, S_203 = 203,703 / K, quadranti uniformi
    private val calibration = run {
        val ladder = ExposureLadder.forCalibration(959.0, 1.6, 100, K, range, frameNs)
        val trace = FakeTrace.frames(FakeTrace.runs(m.sequence(1)!!), exposures = ladder.exposureNs)
        Calibration.from(Segmenter.segment(trace, m, setOf(1), FakeTrace.onS), trace, session)
    }
    private val ladder = ExposureLadder.forMeasurement(959.0, K, range, frameNs)

    /** Video di misura su una TV che mostra [tv] nits per finestra (invece dei 10000 del segnale). */
    private fun runs(tv: (Int) -> Double = { 1000.0 }, midtone: Double = 203.703) = FakeTrace.runs(hdr).map { r ->
        val i = r.label.removePrefix("segment").toIntOrNull() ?: return@map r
        r.copy(nits = if (i == 0) midtone else tv(hdr.segments[i].windowPct))
    }

    private fun measure(
        runs: List<Run> = runs(),
        cal: Calibration? = calibration,
        edit: (List<FrameSummary>, Segmenter.Result) -> List<FrameSummary> = { t, _ -> t },
        modify: (FrameSummary, Run?) -> FrameSummary = { f, _ -> f },
    ): Measurement.Result {
        val trace0 = FakeTrace.frames(runs, exposures = ladder.exposureNs, modify = modify)
        val seg = Segmenter.segment(trace0, m, setOf(2, 3), FakeTrace.onS)
        val trace = edit(trace0, seg)
        return Measurement.measure(seg, trace, cal, "sessione di prova")
    }

    private fun Measurement.Result.window(pct: Int) = readings.single { it.windowPct == pct && it.role == "window" }

    @Test
    fun `TV stabile - picco come rapporto MISURATO e nits STIMATI`() {
        val r = measure()
        assertEquals(Reason.OK, r.reason)
        assertEquals(7, r.readings.size)
        for (w in r.readings) {
            assertEquals(Reason.OK, w.reason, "${w.windowPct}%")
            assertEquals(1000 / 203.703, w.ratioPeak!!.number, 1e-9)
            assertEquals(Kind.MISURATO, w.ratioPeak.kind)
            assertEquals(1000.0, w.nitsPeak!!.number, 1e-6)
            assertEquals(Kind.STIMATO, w.nitsPeak.kind)
            assertEquals("sessione di prova", w.calibration)
        }
        // sustained solo nelle patch da 32 s (10% e 100%)
        assertEquals(listOf(10, 100), r.readings.filter { it.ratioSustained != null }.map { it.windowPct })
        assertEquals(Kind.STIMATO, r.window(100).nitsSustained!!.kind)
        assertEquals(1.0, r.c!!.number, 1e-9)
        assertEquals(Kind.MISURATO, r.c.kind)
    }

    @Test
    fun `ABL - picco nei primi 3 s, sustained negli ultimi 5 s`() {
        // finestra al 100%: 1000 nits all'accensione, poi giù di 300 nits in 32 s, in modo lineare
        val runs = runs().toMutableList()
        val i = runs.indexOfFirst { it.label == "segment7" }
        val start = runs.take(i).sumOf { it.seconds }
        val r = measure(runs, modify = { f, run ->
            if (run?.label != "segment7") return@measure f
            val since = 0.3 + f.meta.timestampNs / 1e9 - start
            FakeTrace.summary(f.meta, (1000 - 300 * since / 32) / K)
        })
        val w = r.window(100)
        // picco: i primi frame utilizzabili, quasi 1000; sustained: luce media tra 27 e 32 s, circa 1000 − 300 · 29,5/32
        assertEquals(1000.0, w.nitsPeak!!.number, 5.0)
        assertEquals(1000 - 300 * 29.5 / 32, w.nitsSustained!!.number, 3.0)
        assertTrue(w.nitsSustained.number < w.nitsPeak.number)
        assertNull(w.cv?.takeIf { it.number > Thresholds.CV_MAX }, "l'ABL non alza il CV")
    }

    @Test
    fun `POCHI_FRAME con meno di 10 frame utilizzabili nei primi 3 s`() {
        for ((keep, expected) in listOf(10 to Reason.OK, 9 to Reason.POCHI_FRAME)) {
            val r = measure(edit = { trace, seg ->
                val patch = seg.patches.single { it.segment.windowPct == 10 && it.segment.role == "window" }
                val t0 = trace[patch.frames.first].meta.timestampNs
                var kept = 0
                trace.mapIndexed { i, f ->
                    val early = i in patch.frames && f.meta.timestampNs - t0 < 3e9 && f.valid
                    if (early && kept++ >= keep) f.copy(satFrac = 0.01) else f
                }
            })
            assertEquals(expected, r.window(10).reason, "$keep frame")
        }
    }

    @Test
    fun `un gradino con metà dei frame scartati non entra nella media`() {
        // patch a 203: il gradino più lungo ha un frame saturo su due, e quelli rimasti sono il 10% troppo luminosi
        var n = 0
        val r = measure(modify = { f, run ->
            if (run?.label != "segment0" || f.meta.exposureNs != ladder.exposureNs[3]) return@measure f
            assertTrue(f.valid, "senza la modifica il gradino sarebbe pieno")
            if (n++ % 2 == 0) f.copy(satFrac = 0.01) else FakeTrace.summary(f.meta, f.s * 1.1)
        })
        assertTrue(n > 10)
        assertEquals(1.0, r.c!!.number, 1e-9)
    }

    @Test
    fun `il picco è la media di tre frame, non il più luminoso`() {
        // un frame solo del 10% più luminoso, dopo il primo secondo della finestra
        val runs = runs()
        val start = runs.take(runs.indexOfFirst { it.label == "segment4" }).sumOf { it.seconds }
        var done = false
        val r = measure(runs, modify = { f, run ->
            val since = 0.3 + f.meta.timestampNs / 1e9 - start
            if (run?.label != "segment4" || since < 1.0 || done || !f.valid) return@measure f
            done = true
            FakeTrace.summary(f.meta, f.s * 1.1)
        })
        assertTrue(done)
        assertEquals(1000 * (1 + 0.1 / 3), r.window(10).nitsPeak!!.number, 1e-6)
    }

    @Test
    fun `finestra satura mentre le altre restano valide`() {
        // 10000 nits sono oltre la copertura di circa 3840: un solo gradino valido
        val r = measure(runs(tv = { if (it == 100) 10_000.0 else 1000.0 }))
        assertEquals(Reason.SATURO, r.window(100).reason)
        assertNull(r.window(100).nitsPeak)
        assertTrue(r.readings.filter { it.windowPct != 100 }.all { it.reason == Reason.OK })
    }

    @Test
    fun `riempimento appena dentro e appena fuori il 3 percento, prima di SATURO`() {
        for ((x, expected) in listOf(0.029 to Reason.OK, 0.031 to Reason.NON_RIEMPITA)) {
            val r = measure(modify = { f, run ->
                if (run?.label != "segment2") return@measure f
                val g = f.green
                f.copy(quads = listOf(1 + x, 1 - x, 1 + x, 1 - x).map { f.blackG + g * it })
            })
            assertEquals(expected, r.window(2).reason, "scarto $x")
        }
        // finestra fuori centro e satura: vale NON_RIEMPITA, prima nell'ordine della sezione 9
        val r = measure(runs(tv = { if (it == 2) 10_000.0 else 1000.0 }), modify = { f, run ->
            if (run?.label != "segment2") return@measure f
            f.copy(quads = listOf(1.1, 0.9, 1.1, 0.9).map { f.blackG + f.green * it })
        })
        assertEquals(Reason.NON_RIEMPITA, r.window(2).reason)
    }

    @Test
    fun `CV appena sotto e appena sopra il 3 percento - BANDING`() {
        // ogni passaggio della raffica alterna ±d: CV ≈ √2 · d (differenze tra frame dello stesso gradino)
        for ((d, expected) in listOf(0.0205 to Reason.OK, 0.0220 to Reason.BANDING)) {
            val r = measure(modify = { f, run ->
                if (run?.label != "segment4") return@measure f
                val sign = if ((f.meta.timestampNs / FakeTrace.PERIOD_NS / 4) % 2 == 0L) 1 else -1
                FakeTrace.summary(f.meta, f.s * (1 + sign * d))
            })
            val w = r.window(10)
            assertEquals(expected, w.reason, "d = $d, CV ${w.cv?.number}")
        }
    }

    @Test
    fun `spettro appena dentro e appena fuori il 5 percento - SPETTRO_DIVERSO, il numero resta`() {
        for ((rg, warning) in listOf(0.5 * 1.049 to null, 0.5 * 1.051 to "SPETTRO_DIVERSO")) {
            val r = measure(modify = { f, run -> if (run?.label == "segment5") FakeTrace.summary(f.meta, f.s, rOverG = rg) else f })
            val w = r.window(25)
            assertEquals(warning, w.warning, "R/G $rg")
            assertEquals(Reason.OK, w.reason)
        }
    }

    @Test
    fun `c dalla patch di controllo a 203 e avviso C_CAMBIATO a parità di modalità`() {
        val r = measure(runs(midtone = 203.703 * 0.93))
        assertEquals(0.93, r.c!!.number, 1e-9)
        assertFalse(Measurement.cChanged(0.93, 0.93 / 1.049))
        assertTrue(Measurement.cChanged(0.93, 0.93 / 1.051))
    }

    @Test
    fun `senza calibrazione riuscita - CALIBRAZIONE_ASSENTE`() {
        assertEquals(Reason.CALIBRAZIONE_ASSENTE, measure(cal = null).reason)
        assertEquals(Reason.CALIBRAZIONE_ASSENTE, measure(cal = calibration.copy(reason = Reason.FORMA_PQ)).reason)
    }

    @Test
    fun `il riempimento si misura rispetto alla forma della patch a 203, non ai quadranti uguali`() {
        // ombreggiatura: quadranti 1,05 / 0,95 / 1,05 / 0,95 in calibrazione e nelle finestre ben riempite
        val shade = listOf(1.05, 0.95, 1.05, 0.95)
        val shaded = { f: FrameSummary -> f.copy(quads = shade.map { f.blackG + f.green * it }) }
        val ladderCal = ExposureLadder.forCalibration(959.0, 1.6, 100, K, range, frameNs)
        val calTrace = FakeTrace.frames(FakeTrace.runs(m.sequence(1)!!), exposures = ladderCal.exposureNs) { f, _ -> shaded(f) }
        val cal = Calibration.from(Segmenter.segment(calTrace, m, setOf(1), FakeTrace.onS), calTrace, session)
        // scarto assoluto del 5% ma relativo nullo: OK; quadranti uguali (scarto relativo del 5%): NON_RIEMPITA
        assertEquals(Reason.OK, measure(cal = cal, modify = { f, _ -> shaded(f) }).window(2).reason)
        assertEquals(Reason.NON_RIEMPITA, measure(cal = cal, modify = { f, r -> if (r?.label == "segment2") f else shaded(f) }).window(2).reason)
    }

    @Test
    fun `frame scartati a metà raffica - la finestra resta valida e il numero non cambia`() {
        val r = measure(modify = { f, run ->
            val n = f.meta.timestampNs / FakeTrace.PERIOD_NS
            if (run?.label == "segment4" && n % 13 == 0L) f.copy(meta = f.meta.copy(iso = 200)) else f
        })
        assertEquals(Reason.OK, r.window(10).reason)
        assertEquals(1000.0, r.window(10).nitsPeak!!.number, 1e-6)
    }

    @Test
    fun `misura con parametri diversi da quelli della calibrazione - PARAMETRI_CAMBIATI`() {
        val r = measure(modify = { f, _ -> f.copy(meta = f.meta.copy(focus = 0.5f)) })
        assertTrue(r.readings.all { it.reason == Reason.PARAMETRI_CAMBIATI })
        assertNull(r.c)
        assertEquals(Reason.PARAMETRI_CAMBIATI, r.cReason)
        // nessuna finestra riuscita: la misura intera non è OK (vibrazione, dispersione, C_CAMBIATO)
        assertEquals(Reason.PARAMETRI_CAMBIATI, r.reason)
    }

    @Test
    fun `una sola finestra riuscita basta perché la misura sia OK, il motivo delle altre resta per finestra`() {
        val r = measure(modify = { f, run -> if (run?.label == "segment4") f else f.copy(meta = f.meta.copy(focus = 0.5f)) })
        assertEquals(Reason.OK, r.window(10).reason)
        assertEquals(Reason.OK, r.reason)
    }

    @Test
    fun `sustained con i gradini pieni contati negli ultimi 5 s`() {
        // finestra al 100% a 300 nits: gradini pieni al 6% e al 25% del fondo scala. Negli ultimi 5 s 8 frame su circa
        // 19 del gradino corto scendono sotto il 3%: sulla patch intera quel gradino resta pieno (93%), negli ultimi
        // 5 s no (58%). Resta un gradino pieno solo, quindi niente sustained; il picco resta.
        val runs = runs(tv = { if (it == 100) 300.0 else 1000.0 })
        val start = runs.take(runs.indexOfFirst { it.label == "segment7" }).sumOf { it.seconds }
        var dimmed = 0
        val r = measure(runs, modify = { f, run ->
            val since = 0.3 + f.meta.timestampNs / 1e9 - start
            val short = f.meta.exposureNs == ladder.exposureNs[1]
            if (run?.label == "segment7" && since > 26.5 && short && dimmed++ < 8) FakeTrace.summary(f.meta, 100.0 / K) else f
        })
        val w = r.window(100)
        assertEquals(Reason.OK, w.reason)
        assertEquals(300.0, w.nitsPeak!!.number, 1e-6)
        assertNull(w.nitsSustained)
    }

    @Test
    fun `c dalla patch di controllo fuori centro - nessun c e il motivo`() {
        val r = measure(modify = { f, run ->
            if (run?.label != "segment0") return@measure f
            f.copy(quads = listOf(1.04, 0.96, 1.04, 0.96).map { f.blackG + f.green * it })
        })
        assertNull(r.c)
        assertEquals(Reason.NON_RIEMPITA, r.cReason)
    }

    @Test
    fun `scarto del controllo incrociato come valore STIMATO`() {
        assertEquals(Value(250.0 / 240 - 1, Kind.STIMATO), Measurement.crossCheckGap(250.0, 240.0))
    }

    /** Schermo bianco a [nits] per 5 s davanti al telefono, con la scala della misura (CUJ 4). */
    private fun white(nits: Double, modify: (FrameSummary, Run?) -> FrameSummary = { f, _ -> f }) =
        FakeTrace.frames(listOf(Run("white", 5.0, nits)), startS = 0.0, tailS = 0.0, exposures = ladder.exposureNs, modify = modify)

    @Test
    fun `controllo incrociato - nits STIMATI con k della sessione e scarto STIMATO`() {
        val cc = Measurement.crossCheck(white(250.0), calibration, 240.0, "instrument")
        assertEquals(Reason.OK, cc.reason)
        assertEquals(250.0, cc.estimatedNits!!.number, 1e-6)
        assertEquals(Kind.STIMATO, cc.estimatedNits.kind)
        assertEquals(250.0 / 240 - 1, cc.gap!!.number, 1e-9)
        assertEquals(Kind.STIMATO, cc.gap.kind)
        assertEquals(240.0, cc.referenceNits)
        assertEquals("instrument", cc.provenance)
    }

    @Test
    fun `controllo incrociato senza numero - calibrazione assente, parametri cambiati, saturo, nessun frame`() {
        val none = { cc: CrossCheck -> assertNull(cc.estimatedNits); assertNull(cc.gap); cc.reason }
        assertEquals(Reason.CALIBRAZIONE_ASSENTE, none(Measurement.crossCheck(white(250.0), null, 240.0, "instrument")))
        assertEquals(Reason.CALIBRAZIONE_ASSENTE, none(Measurement.crossCheck(white(250.0), calibration.copy(reason = Reason.FORMA_PQ), 240.0, "instrument")))
        val moved = white(250.0) { f, _ -> f.copy(meta = f.meta.copy(iso = 200)) }
        assertEquals(Reason.PARAMETRI_CAMBIATI, none(Measurement.crossCheck(moved, calibration, 240.0, "instrument")))
        // 20000 nits: anche il gradino più corto oltre l'80%
        assertEquals(Reason.SATURO, none(Measurement.crossCheck(white(20000.0), calibration, 240.0, "instrument")))
        assertEquals(Reason.POCHI_FRAME, none(Measurement.crossCheck(emptyList(), calibration, 240.0, "instrument")))
    }

    @Test
    fun `nits dello schermo di riferimento scritti a mano - virgola o punto decimale, niente separatore delle migliaia`() {
        assertEquals(250.0, CrossCheck.parseNits(" 250 "))
        assertEquals(250.5, CrossCheck.parseNits("250,5"))
        assertEquals(250.5, CrossCheck.parseNits("250.5"))
        assertEquals(1000.0, CrossCheck.parseNits("1000"))
        // "1.000" in italiano e "1,000" in inglese sono mille: letti come 1 darebbero uno scarto assurdo
        for (bad in listOf("1.000", "1,000", "1.000,5", "1.2.3", "", "0", "-5", "abc", "1e3")) assertNull(CrossCheck.parseNits(bad), bad)
    }

    /** CSV di una misura passata con c = [c], per la storia di C_CAMBIATO. */
    private fun past(c: Double?, date: String, mode: String = "Filmmaker", tv: String = "tv-1", reason: Reason = Reason.OK) = Csv.write(
        Csv.Info(date, tv, mode, hdr, "sessione $date", origin = FakeTrace.origin), reason, calibration, c?.let { Value(it, Kind.MISURATO) },
        if (c == null) Reason.NON_RIEMPITA else Reason.OK, emptyList(), emptyList(), emptyList(),
    )

    @Test
    fun `C_CAMBIATO rispetto alla prima misura con c nella stessa TV e modalità`() {
        val c = Value(1.0, Kind.MISURATO)
        val warn = { history: List<String> -> Measurement.cWarnings(c, history, "tv-1", "Filmmaker") }
        // nessuna storia: niente con cui confrontare
        assertTrue(warn(emptyList()).isEmpty())
        // prima misura appena dentro e appena fuori il 5%
        assertTrue(warn(listOf(past(1 / 1.049, "2026-12-10T21:00"))).isEmpty())
        assertEquals(listOf("C_CAMBIATO"), warn(listOf(past(1 / 1.051, "2026-12-10T21:00"))))
        // vale la prima per data, non l'ultima; le misure senza c, di un'altra modalità o di un'altra TV non contano
        val history = listOf(
            past(1.0, "2026-12-12T21:00"),
            past(1 / 1.051, "2026-12-10T21:00"),
            past(null, "2026-12-09T21:00"),
            past(1.0, "2026-12-08T21:00", mode = "Dinamico"),
            past(1.0, "2026-12-08T21:00", tv = "tv-2"),
            // una misura fallita non fa da riferimento, anche se ha scritto c
            past(1.0, "2026-12-07T21:00", reason = Reason.SINCRONIA_PERSA),
        )
        assertEquals(listOf("C_CAMBIATO"), warn(history))
        // una misura in formato vecchio non fa da riferimento
        assertTrue(warn(listOf(past(1 / 1.051, "2026-12-10T21:00").replace(Regex("# schemaVersion=\\d+"), "# schemaVersion=1"))).isEmpty())
        // un CSV senza data (rovinato o estraneo) non conta e non ferma la misura
        assertTrue(warn(listOf(past(1 / 1.051, "2026-12-10T21:00").replace("# date=2026-12-10T21:00\n", ""))).isEmpty())
        // senza c nella misura di adesso (video SDR o patch di controllo scartata), nessun avviso
        assertTrue(Measurement.cWarnings(null, history, "tv-1", "Filmmaker").isEmpty())
    }
}
