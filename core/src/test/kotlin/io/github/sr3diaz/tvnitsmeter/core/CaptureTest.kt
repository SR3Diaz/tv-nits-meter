package io.github.sr3diaz.tvnitsmeter.core

import io.github.sr3diaz.tvnitsmeter.core.FakeTrace.K
import io.github.sr3diaz.tvnitsmeter.core.FakeTrace.Run
import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertFalse
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test

class CaptureTest {
    private val m = FakeTrace.manifest
    private val range = 100_000L..32_000_000_000L
    private val frameNs = 66_666_667L
    private val info = Csv.Info("2026-12-13T21:00", "tv-1", "Filmmaker", null, "2026-12-13 21:00", failures = 2, orphans = 1, origin = FakeTrace.origin)
    private val calLadder = ExposureLadder.forCalibration(959.0, 1.6, 100, K, range, frameNs)
    private val calTrace = FakeTrace.frames(FakeTrace.runs(m.sequence(1)!!), exposures = calLadder.exposureNs)
    private val ladder = ExposureLadder.forMeasurement(959.0, K, range, frameNs)

    // K come stima nominale: la soglia "acceso" della traccia finta
    private fun calibrate(trace: List<FrameSummary> = calTrace, stop: Reason? = null) = Capture.calibration(trace, stop, m, 100, K, info)

    private val cal = calibrate().calibration!!

    private fun hdrTrace(midtone: Double = 203.703) = FakeTrace.frames(
        FakeTrace.runs(m.sequence(2)!!).map {
            when {
                it.label == "segment0" -> it.copy(nits = midtone)
                it.label.startsWith("segment") -> it.copy(nits = 1000.0)
                else -> it
            }
        },
        exposures = ladder.exposureNs,
    )

    private fun measure(
        trace: List<FrameSummary> = hdrTrace(),
        stop: Reason? = null,
        calibration: Calibration? = cal,
        expected: Manifest.Sequence = m.sequence(2)!!,
        history: List<String> = emptyList(),
    ) = Capture.measurement(trace, stop, m, expected, calibration, 100, K, info, history)

    private fun frameLines(csv: String) = csv.lines().let { it.indexOf("# block=results") - it.indexOf("# block=frames") - 2 }

    @Test
    fun `calibrazione riuscita - CSV con motivo, video, frame falliti e persi`() {
        val o = calibrate()
        assertEquals(Reason.OK, o.reason)
        assertTrue(o.calibration!!.ok)
        val h = Csv.header(o.csv)
        assertEquals("OK", h["reason"])
        assertEquals("1.1", h["video"])
        assertEquals("2", h["failures"])
        assertEquals("1", h["orphans"])
        assertEquals(calTrace.size, frameLines(o.csv))
    }

    @Test
    fun `cattura vuota - CSV salvato comunque, con il motivo`() {
        for ((stop, expected) in listOf(null to Reason.SINCRONIA_PERSA, Reason.INTERROTTA to Reason.INTERROTTA, Reason.CAMERA_ERRORE to Reason.CAMERA_ERRORE)) {
            val o = calibrate(emptyList(), stop)
            assertEquals(expected, o.reason)
            assertNull(o.calibration)
            assertEquals(expected.name, Csv.header(o.csv)["reason"])
            assertEquals("1.1", Csv.header(o.csv)["video"])
            assertEquals(0, frameLines(o.csv))
        }
    }

    @Test
    fun `calibrazione interrotta anche dopo il blocco 100-203-400 - nessuna calibrazione e nessun numero, i frame restano nel CSV`() {
        for (stop in listOf(Reason.INTERROTTA, Reason.CAMERA_ERRORE)) {
            val o = calibrate(stop = stop)
            assertEquals(stop, o.reason)
            assertFalse(o.calibration!!.ok)
            val h = Csv.header(o.csv)
            assertEquals(stop.name, h["calibrationReason"])
            for (key in listOf("s100", "s203", "s400", "ratio203over100", "ratio400over203", "stepRatioMedian", "rOverG", "bOverG", "k")) {
                assertEquals("", h[key], "$stop $key")
            }
            assertNull(o.calibration.k)
            assertNull(o.calibration.quadShape)
            assertEquals(calTrace.size, frameLines(o.csv))
        }
    }

    @Test
    fun `misura completa - letture nel CSV, c e motivo`() {
        val o = measure()
        assertEquals(Reason.OK, o.reason)
        val r = Csv.report(o.csv)!!
        assertEquals(7, r.readings.size)
        assertTrue(r.readings.all { it.reason == Reason.OK && it.nitsPeak!!.kind == Kind.STIMATO })
        assertEquals(1.0, r.c!!.number, 1e-9)
        assertEquals(2, r.videoId)
        assertEquals(hdrTrace().size, frameLines(o.csv))
    }

    @Test
    fun `misura interrotta - INTERROTTA prima di ogni altro motivo, nessun numero`() {
        for (calibration in listOf(cal, null)) {
            val o = measure(stop = Reason.INTERROTTA, calibration = calibration)
            assertEquals(Reason.INTERROTTA, o.reason)
            assertTrue(Csv.report(o.csv)!!.readings.isEmpty())
            assertNull(Csv.report(o.csv)!!.c)
        }
        assertEquals(Reason.CAMERA_ERRORE, measure(emptyList(), Reason.CAMERA_ERRORE).reason)
    }

    @Test
    fun `misura senza calibrazione riuscita - CALIBRAZIONE_ASSENTE, anche con la cattura vuota`() {
        assertEquals(Reason.CALIBRAZIONE_ASSENTE, measure(calibration = null).reason)
        assertEquals(Reason.CALIBRAZIONE_ASSENTE, measure(calibration = cal.copy(reason = Reason.FORMA_PQ)).reason)
        assertEquals(Reason.CALIBRAZIONE_ASSENTE, measure(emptyList(), calibration = null).reason)
        assertEquals(Reason.SINCRONIA_PERSA, measure(emptyList()).reason)
        // la traccia resta nel CSV anche senza calibrazione
        assertEquals(hdrTrace().size, frameLines(measure(calibration = null).csv))
    }

    @Test
    fun `video sbagliato per il pulsante - VIDEO_NON_VALIDO, e nel CSV il video del pulsante premuto`() {
        val sdr = measure(expected = m.sequence(3)!!)
        assertEquals(Reason.VIDEO_NON_VALIDO, sdr.reason)
        assertEquals(3, Csv.report(sdr.csv)!!.videoId)
        // Calibra con il video di misura
        val cal = calibrate(hdrTrace())
        assertEquals(Reason.VIDEO_NON_VALIDO, cal.reason)
        assertEquals(1, Csv.report(cal.csv)!!.videoId)
    }

    @Test
    fun `gamma - dal video 12 al CSV, con gli obiettivi della persona`() {
        val trace = FakeTrace.gammaFrames()
        val gammaInfo = info.copy(gammaTarget = 2.2, whiteTargetNits = 200.0)
        val run = { stop: Reason?, calibration: Calibration?, expected: Int ->
            Capture.measurement(trace, stop, m, m.sequence(expected)!!, calibration, 100, K, gammaInfo, emptyList())
        }
        val o = run(null, cal, 12)
        assertEquals(Reason.OK, o.reason)
        val r = Csv.report(o.csv)!!
        assertEquals(12, r.videoId)
        assertEquals(2.2, r.gammaMean!!.number, 1e-9)
        assertEquals(300.0, r.whiteNits!!.number, 1e-6)
        assertEquals(listOf(10, 8, 1), listOf("gammaWhite", "gammaGrey", "gammaBlack").map { role -> r.readings.count { it.role == role } })
        assertEquals(Kind.STIMATO, r.readings.single { it.role == "gammaBlack" }.ratioWhite!!.kind)
        assertEquals(trace.size, frameLines(o.csv))
        // i frame di ogni grigio si distinguono dal codice, e i nits del bianco dicono di essere stimati
        assertTrue(o.csv.lines().any { it.contains(",gammaGrey239,true,") } && o.csv.lines().any { it.contains(",gammaWhite940,true,") })
        assertTrue(o.csv.contains("\n# whiteNitsEst="))
        assertNull(r.c)

        // senza calibrazione le stesse gamme, senza nits (ADR 0036); una cattura vuota non chiede di calibrare
        val free = Csv.report(run(null, null, 12).csv)!!
        assertEquals(Reason.OK, free.reason)
        assertEquals(r.gammaMean, free.gammaMean)
        assertNull(free.whiteNits)
        // niente nits nel file, nemmeno come campi vuoti (ADR 0037); i frame ci sono tutti
        assertTrue(run(null, null, 12).csv.lines().none { it.contains("nits", ignoreCase = true) })
        assertEquals(trace.size, frameLines(run(null, null, 12).csv))
        assertEquals(Reason.SINCRONIA_PERSA, Capture.measurement(emptyList(), null, m, m.sequence(12)!!, null, 100, K, gammaInfo, emptyList()).reason)

        for ((outcome, expected) in listOf(
            run(Reason.INTERROTTA, cal, 12) to Reason.INTERROTTA,
            run(null, cal, 2) to Reason.VIDEO_NON_VALIDO,
        )) {
            assertEquals(expected, outcome.reason)
            val failed = Csv.report(outcome.csv)!!
            assertTrue(failed.readings.isEmpty())
            assertNull(failed.gammaMean)
            assertNull(failed.whiteNits)
        }
    }

    @Test
    fun `gamma - i CSV salvati prima non cambiano niente nel file nuovo`() {
        // l'app per la gamma non li legge più: con o senza, il CSV è identico byte per byte
        val changedC = measure(hdrTrace(midtone = 150.0)).csv
        assertEquals(listOf("C_CAMBIATO"), Csv.report(measure(history = listOf(changedC)).csv)!!.warnings) // questa storia conta, nei nits
        for (trace in listOf(FakeTrace.gammaFrames(), hdrTrace(), emptyList())) for (stop in listOf(null, Reason.INTERROTTA)) for (calibration in listOf(null, cal)) {
            val run = { history: List<String> -> measure(trace, stop, calibration, m.sequence(12)!!, history).csv }
            assertEquals(run(emptyList()), run(listOf(changedC, run(emptyList()), "rovinato")))
        }
    }

    @Test
    fun `gamma fallita - per ogni motivo nessun grigio ha un numero, neanche riletto dal CSV`() {
        // la schermata dei risultati si fida di questo: senza grigi letti mostra solo il motivo e cosa fare
        // SATURO qui non c'è: una patch tutta satura diventa SINCRONIA_PERSA (ADR 0027)
        val gamma = { trace: List<FrameSummary>, stop: Reason?, iso: Int ->
            Csv.report(Capture.measurement(trace, stop, m, m.sequence(12)!!, null, iso, K, info, emptyList()).csv)!!
        }
        val changed = { change: (FrameSummary) -> FrameSummary ->
            FakeTrace.gammaFrames(modify = { f, run -> if (run?.label?.startsWith("segment") == true) change(f) else f })
        }
        val whites = m.sequence(12)!!.segments.withIndex().filter { it.value.role == "gammaWhite" }.map { "segment${it.index}" }
        val tilted = FakeTrace.gammaFrames(modify = { f, run ->
            if (run?.label in whites) f.copy(quads = listOf(1.4, 0.6, 1.4, 0.6).map { f.blackG + f.green * it }) else f
        })
        // monitor S24F350 (docs/validation/monitor-2026-12-22.md): il grigio al 90% fa il 95% della luce del bianco
        val merged = FakeTrace.gammaRuns().map { if (it.label == "segment2") it.copy(nits = 300.0 * 0.948) else it }
        var i = 0
        val failures = listOf(
            Reason.INTERROTTA to gamma(FakeTrace.gammaFrames(), Reason.INTERROTTA, 100),
            Reason.CAMERA_ERRORE to gamma(FakeTrace.gammaFrames(), Reason.CAMERA_ERRORE, 100),
            Reason.VIDEO_NON_VALIDO to gamma(FakeTrace.frames(FakeTrace.runs(m.sequence(3)!!)), null, 100),
            Reason.SINCRONIA_PERSA to gamma(FakeTrace.gammaFrames(merged), null, 100),
            Reason.PARAMETRI_CAMBIATI to gamma(FakeTrace.gammaFrames(), null, 200),
            Reason.NON_RIEMPITA to gamma(tilted, null, 100),
            Reason.NON_LINEARE to gamma(changed { if (it.meta.exposureNs == FakeTrace.GAMMA_EXPOSURES_NS[1]) FakeTrace.summary(it.meta, it.s * 1.05) else it }, null, 100),
            Reason.BANDING to gamma(changed {
                if (it.meta.exposureNs == FakeTrace.GAMMA_EXPOSURES_NS[0]) i++
                FakeTrace.summary(it.meta, it.s * if (i % 2 == 0) 1.04 else 0.96)
            }, null, 100),
        )
        for ((expected, r) in failures) {
            assertEquals(expected, r.reason)
            assertNull(r.gammaMean, "$expected")
            assertTrue(r.readings.filter { it.role == "gammaGrey" }.all { it.gamma == null && it.ratioWhite == null }, "$expected")
        }
    }

    @Test
    fun `curva PQ - uno qualunque dei video 5-11, nel CSV quello riconosciuto`() {
        // TV che sale fino a circa 800 nits: massimo a 2004 nominali, raggiunto entro il 2% già da 797
        val shown = mapOf(701 to 785.0, 723 to 795.0, 789 to 800.0, 855 to 799.0, 940 to 798.0)
        val scale = { id: Int ->
            val seq = m.sequence(id)!!
            FakeTrace.frames(
                FakeTrace.runs(seq).map { run ->
                    val i = run.label.removePrefix("segment").toIntOrNull()
                    if (i == null) run else run.copy(nits = seq.segments[i].let { shown[it.code] ?: it.nits!! })
                },
                exposures = ladder.exposureNs,
            )
        }
        for (id in listOf(5, 11)) {
            val o = measure(scale(id), expected = m.sequence(5)!!)
            assertEquals(Reason.OK, o.reason)
            val r = Csv.report(o.csv)!!
            assertEquals(id, r.videoId)
            assertEquals(listOf(509, 573, 609, 636, 657, 674, 689, 701, 723, 789, 855, 940), r.readings.map { it.code })
            assertTrue(r.readings.all { it.role == "pqStep" && it.reason == Reason.OK && it.ratioSustained == null })
            // la patch a 203 è una patch come le altre, non diventa c
            assertNull(r.c)
            assertEquals(1.0, r.readings[1].ratioPeak!!.number, 1e-4)
            // scarto dal PQ: 0 dove la TV segue, 785 / 797,4 − 1 alla patch da 797
            assertEquals(0.0, Measurement.pqGap(r.readings[3])!!.number, 1e-4)
            assertEquals(785 / 797.385 - 1, Measurement.pqGap(r.readings[7])!!.number, 1e-4)
            assertEquals(Kind.STIMATO, Measurement.pqGap(r.readings[7])!!.kind)
            val top = Measurement.pqTop(r.readings)!!
            assertEquals(800.0, top.max.nitsPeak!!.number, 1e-6)
            assertEquals(789, top.max.code)
            assertEquals(701, top.reachedAt.code)
        }
        // video della misura con il pulsante della curva, e viceversa
        assertEquals(Reason.VIDEO_NON_VALIDO, measure(expected = m.sequence(5)!!).reason)
        assertEquals(Reason.VIDEO_NON_VALIDO, measure(scale(6)).reason)
        // versione che l'app non conosce: nel CSV il video del pulsante, non quello riprodotto con la versione sbagliata
        val other = FakeTrace.frames(FakeTrace.runs(m.sequence(6)!!.copy(version = 2)), exposures = ladder.exposureNs)
        val o = measure(other, expected = m.sequence(5)!!)
        assertEquals(Reason.VIDEO_NON_VALIDO, o.reason)
        assertEquals("5.1", Csv.header(o.csv)["video"])
    }

    @Test
    fun `massimo della scala PQ - solo patch con OK, la più bassa entro il 2 percento`() {
        val step = { code: Int, nits: Double, reason: Reason ->
            Reading("pqStep", 10, Value(nits / 203.7, Kind.MISURATO), Value(nits, Kind.STIMATO).takeIf { reason == Reason.OK },
                null, null, null, null, null, null, reason, null, "", code = code)
        }
        val top = { near: Double -> Measurement.pqTop(listOf(step(701, near, Reason.OK), step(723, 800.0, Reason.OK), step(940, 900.0, Reason.NON_LINEARE)))!! }
        assertEquals(701, top(784.1).reachedAt.code)
        assertEquals(723, top(783.9).reachedAt.code)
        assertEquals(723, top(784.1).max.code)
        assertNull(Measurement.pqTop(listOf(step(940, 900.0, Reason.SATURO))))
        assertNull(Measurement.pqGap(step(940, 900.0, Reason.SATURO)))
    }

    @Test
    fun `C_CAMBIATO dalla storia dei CSV nell'intestazione`() {
        val first = measure(hdrTrace(midtone = 203.703 / 1.051)).csv
        assertEquals("C_CAMBIATO", Csv.header(measure(history = listOf(first)).csv)["warnings"])
        assertEquals("", Csv.header(measure(history = emptyList()).csv)["warnings"])
    }

    @Test
    fun `controllo incrociato - CSV senza video, con lo scarto nell'intestazione`() {
        val trace = FakeTrace.frames(listOf(Run("white", 5.0, 250.0)), startS = 0.0, tailS = 0.0, exposures = ladder.exposureNs)
        val o = Capture.crossCheck(trace, null, cal, 240.0, "instrument", 100, info)
        assertEquals(Reason.OK, o.reason)
        assertEquals(250.0 / 240 - 1, o.crossCheck!!.gap!!.number, 1e-9)
        val r = Csv.report(o.csv)!!
        assertNull(r.videoId)
        assertEquals(listOf(o.crossCheck), r.crossChecks)
        assertEquals(trace.size, frameLines(o.csv))

        val stopped = Capture.crossCheck(trace, Reason.INTERROTTA, cal, 240.0, "instrument", 100, info)
        assertEquals(Reason.INTERROTTA, stopped.reason)
        assertNull(stopped.crossCheck!!.gap)
        assertEquals(Reason.CALIBRAZIONE_ASSENTE, Capture.crossCheck(emptyList(), null, null, 240.0, "instrument", 100, info).reason)
    }

    @Test
    fun `saturazione durante la cattura - solo quando anche il gradino più corto supera l'80 percento`() {
        val shortest = ladder.exposureNs.min()
        val at = { exposure: Long, fraction: Double -> FakeTrace.summary(FakeSensor().meta(exposureNs = exposure), fraction * 959 / (exposure / 1e9)) }
        assertFalse(Capture.saturating(at(shortest, 0.79), ladder))
        assertTrue(Capture.saturating(at(shortest, 0.81), ladder))
        // i gradini lunghi saturano per scelta sulle patch luminose
        assertFalse(Capture.saturating(at(ladder.exposureNs.max(), 1.0), ladder))
    }

    @Test
    fun `fuori centro durante la misura - forma dei quadranti oltre il 3 percento da quella della calibrazione`() {
        val f = FakeTrace.summary(FakeSensor().meta(exposureNs = 10_000_000), 0.3 * 959 / 0.01)
        val shaped = { q: Double -> f.copy(quads = listOf(q, 2 - q, q, 2 - q).map { f.blackG + f.green * it }) }
        assertFalse(Capture.offCenter(shaped(1.029), cal))
        assertTrue(Capture.offCenter(shaped(1.031), cal))
        // frame fuori dalla zona valida (nero tra le patch): nessun avviso; senza calibrazione: nessun riferimento
        assertFalse(Capture.offCenter(FakeTrace.summary(f.meta, 0.0), cal))
        assertFalse(Capture.offCenter(shaped(1.2), null))
    }
}
