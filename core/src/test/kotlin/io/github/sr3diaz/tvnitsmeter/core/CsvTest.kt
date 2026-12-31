package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertFalse
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Assertions.assertThrows
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test
import java.util.Locale

class CsvTest {
    private val m = FakeTrace.manifest
    private val session = Acceptance.Session(iso = 100, focus = 0f, aperture = 1.6f, physicalId = null)
    private val ladder = ExposureLadder.forCalibration(959.0, 1.6, 100, FakeTrace.K, 100_000L..32_000_000_000L, 66_666_667L)
    private val trace = FakeTrace.frames(FakeTrace.runs(m.sequence(1)!!), exposures = ladder.exposureNs)
    private val seg = Segmenter.segment(trace, m, setOf(1), FakeTrace.onS)
    private val cal = Calibration.from(seg, trace, session)
    private val info = Csv.Info("2026-12-09", "tv-1", "Filmmaker", m.sequence(1)!!, "2026-12-09 21:00", origin = FakeTrace.origin)
    private val reading = Reading(
        "window", 10, Value(4.9, Kind.MISURATO), Value(998.1, Kind.STIMATO), null, null, Value(0.0012, Kind.MISURATO),
        null, Value(0.5, Kind.MISURATO), Value(0.4, Kind.MISURATO), Reason.OK, null, "2026-12-09 21:00",
    )

    private fun text() = Csv.write(info, Reason.OK, cal, Value(0.93, Kind.MISURATO), Reason.OK, listOf("C_CAMBIATO"), Csv.rows(trace, seg, session), listOf(reading))

    @Test
    fun `punto decimale anche con la lingua italiana attiva`() {
        val before = Locale.getDefault()
        Locale.setDefault(Locale.ITALY)
        try {
            val t = text()
            assertTrue(t.contains("# c=0.93\n"))
            assertTrue(t.lines().any { it.startsWith("10,4.9,998.1,,,0.0012,,0.5,0.4,OK,") })
            assertFalse(t.contains("0,93"), "c con la virgola")
        } finally {
            Locale.setDefault(before)
        }
    }

    @Test
    fun `andata e ritorno dell'intestazione`() {
        val h = Csv.header(text())
        assertEquals("5", h["schemaVersion"])
        assertEquals("1.1", h["video"])
        assertEquals("tv-1", h["tvId"])
        assertEquals("OK", h["calibrationReason"])
        assertEquals(cal.s203, h.getValue("s203").toDouble())
        assertEquals(cal.k, h.getValue("k").toDouble())
        assertEquals(cal.ratio203over100, h.getValue("ratio203over100").toDouble())
        assertEquals("C_CAMBIATO", h["warnings"])
        assertEquals("OK", h["cReason"])
        // senza c (video SDR o calibrazione) il campo resta vuoto
        assertEquals("", Csv.header(Csv.write(info, Reason.OK, cal, null, null, emptyList(), emptyList(), emptyList()))["c"])
        // c mancante per un motivo: il motivo resta nell'intestazione
        val off = Csv.header(Csv.write(info, Reason.OK, cal, null, Reason.NON_RIEMPITA, emptyList(), emptyList(), emptyList()))
        assertEquals("", off["c"])
        assertEquals("NON_RIEMPITA", off["cReason"])
    }

    @Test
    fun `blocco dei frame con le colonne della sezione 9 e il motivo di scarto`() {
        val rows = Csv.rows(trace, seg, session).toMutableList()
        rows[0] = rows[0].copy(rejection = Acceptance.Rejection.ISO)
        val lines = Csv.write(info, Reason.OK, cal, null, null, emptyList(), rows, emptyList()).lines()
        val start = lines.indexOf("# block=frames") + 1
        assertEquals(24, lines[start].split(",").size)
        assertTrue(lines[start + 1].endsWith(",false,ISO"))
        assertTrue(lines[start + 2].endsWith(",true,"))
        // le righe delle patch portano ruolo e finestra
        assertTrue(lines.any { it.contains(",anchor20310,true,") })
        assertEquals(trace.size, lines.indexOf("# block=results") - start - 1)
    }

    @Test
    fun `resoconto per la UI - letture con MISURATO e STIMATO, c, avvisi, calibrazione e controlli incrociati`() {
        val cc = CrossCheck(250.0, "instrument", Value(258.0, Kind.STIMATO), Value(0.032, Kind.STIMATO), Reason.OK)
        val failed = CrossCheck(300.0, "datasheet", null, null, Reason.SATURO)
        val full = info.copy(failures = 3, orphans = 1, crossChecks = listOf(cc, failed))
        val r = Csv.report(Csv.write(full, Reason.OK, cal, Value(0.93, Kind.MISURATO), Reason.OK, listOf("C_CAMBIATO"), emptyList(), listOf(reading)))!!
        assertEquals(Reason.OK, r.reason)
        assertEquals(listOf(reading), r.readings)
        assertEquals(Value(0.93, Kind.MISURATO), r.c)
        assertEquals(Reason.OK, r.cReason)
        assertEquals(listOf("C_CAMBIATO"), r.warnings)
        assertEquals(Value(cal.ratio203over100!!, Kind.MISURATO), r.ratio203over100)
        assertEquals(Value(cal.ratio400over203!!, Kind.MISURATO), r.ratio400over203)
        assertEquals(cal.anchorNits, r.anchorNits)
        assertEquals(listOf(cc, failed), r.crossChecks)
        assertEquals(1, r.videoId)
        assertEquals(3, r.failures)
        assertEquals(1, r.orphans)
        assertEquals("tv-1", r.tvId)
        assertEquals("Filmmaker", r.pictureMode)

        // senza calibrazione e senza video (cattura vuota del controllo incrociato): campi vuoti, nessun numero
        val empty = Csv.report(Csv.write(info.copy(sequence = null), Reason.INTERROTTA, null, null, null, emptyList(), emptyList(), emptyList()))!!
        assertEquals(Reason.INTERROTTA, empty.reason)
        assertNull(empty.videoId)
        assertNull(empty.ratio203over100)
        assertNull(empty.anchorNits)
        assertNull(empty.c)
        assertNull(empty.cReason)
        assertTrue(empty.warnings.isEmpty() && empty.readings.isEmpty() && empty.crossChecks.isEmpty())
    }

    @Test
    fun `resoconto di una calibrazione rifiutata - i rapporti restano nel CSV per la diagnosi ma la UI non li mostra`() {
        for (reason in listOf(Reason.FORMA_PQ, Reason.NON_LINEARE, Reason.SATURO)) {
            val csv = Csv.write(info, reason, cal.copy(reason = reason), null, null, emptyList(), emptyList(), emptyList())
            assertEquals(cal.ratio203over100.toString(), Csv.header(csv)["ratio203over100"])
            val r = Csv.report(csv)!!
            assertNull(r.ratio203over100, "$reason")
            assertNull(r.ratio400over203, "$reason")
        }
    }

    @Test
    fun `resoconto di un CSV rovinato - righe illeggibili saltate, nessun motivo sconosciuto diventa OK`() {
        val good = text()
        val bad = good
            .replace("# crossChecks=", "# crossChecks=250.0/instrument/258.0/0.032/OK;300/x/;-1/instrument///OK;250/a b///OK;250/instrument///NUOVO")
            .replace(Regex(",OK,,,,,,,,,\n$"), ",MOTIVO_NUOVO,,,,,,,,,\n") + ",4.9,998.1,,,,,,,OK,\n"
        val r = Csv.report(bad)!!
        assertTrue(r.readings.isEmpty(), "riga con motivo sconosciuto o senza finestra")
        assertEquals(listOf(CrossCheck(250.0, "instrument", Value(258.0, Kind.STIMATO), Value(0.032, Kind.STIMATO), Reason.OK)), r.crossChecks)
    }

    @Test
    fun `CSV della versione 1 o senza versione - non si legge e si conta come formato vecchio, non confrontabile`() {
        val v1 = text().replace(Regex("# schemaVersion=\\d+"), "# schemaVersion=1")
        val none = text().replace(Regex("# schemaVersion=\\d+\n"), "")
        assertNull(Csv.report(v1))
        assertNull(Csv.report(none))
        assertEquals(2, Csv.oldFormat(listOf(v1, none, text())))
        assertEquals(0, Csv.oldFormat(listOf(text())))
    }

    @Test
    fun `CSV vero della M5 in versione 2 - si legge come prima, colonne nuove vuote, ancora confrontabile`() {
        val v2 = javaClass.getResource("/m5-misura-schema2.csv")!!.readText()
        assertEquals("2", Csv.header(v2)["schemaVersion"])
        assertEquals(0, Csv.oldFormat(listOf(v2)))
        val r = Csv.report(v2)!!
        assertEquals(Reason.OK, r.reason)
        assertEquals(2, r.videoId)
        // valori in docs/validation/m5-2026-12-15.csv
        assertEquals(0.9238, r.c!!.number, 5e-5)
        assertEquals(listOf(1, 2, 5, 10, 25, 50, 100), r.readings.map { it.windowPct })
        assertEquals(982.6667039295819, r.readings.single { it.windowPct == 10 }.nitsPeak!!.number)
        assertEquals(698.4937951583976, r.readings.single { it.windowPct == 100 }.nitsSustained!!.number)
        assertTrue(r.readings.all { it.role == "window" && it.code == null && it.ratioWhite == null && it.gamma == null })
        assertTrue(listOf(r.gammaTarget, r.whiteTargetNits, r.gammaMean, r.whiteNits, r.whiteSpread).all { it == null })
        // stessa finestra in due sessioni della versione 2 e una della 3: la storia della G4 non si perde
        val again = v2.replace("# calibration=2026-12-15", "# calibration=altra")
        val now = Csv.write(
            info.copy(tvId = r.tvId!!, sequence = m.sequence(2)!!), Reason.OK, cal, null, null, emptyList(), emptyList(),
            listOf(reading.copy(ratioPeak = Value(4.9, Kind.MISURATO))),
        )
        val d = Repeatability.dispersion(listOf(v2, again, now), r.tvId, "Filmmaker", 2)
        assertEquals((4.9 - 4.824016847712512) / ((4.9 + 2 * 4.824016847712512) / 3), d.getValue(10).number, 1e-12)
        // e resta il riferimento di C_CAMBIATO
        assertEquals(listOf("C_CAMBIATO"), Measurement.cWarnings(Value(1.0, Kind.MISURATO), listOf(v2), r.tvId, "Filmmaker"))
    }

    @Test
    fun `CSV di un video che non è più nel manifest - si legge come prima (QC3)`() {
        assertNull(m.sequence(4))
        val old = text().replace(Regex("# video=.*"), "# video=4.1")
        assertEquals(Csv.report(text())!!.copy(videoId = 4), Csv.report(old))
    }

    @Test
    fun `gamma nel CSV - colonne nuove, obiettivi e riassunto letti indietro con MISURATO e STIMATO`() {
        val blank = reading.copy(ratioPeak = null, nitsPeak = null)
        val readings = listOf(
            blank.copy(role = "gammaWhite", code = 940, ratioWhite = Value(1.0, Kind.MISURATO)),
            blank.copy(role = "gammaGrey", code = 502, ratioWhite = Value(0.2176, Kind.MISURATO), gamma = Value(2.2, Kind.MISURATO), quadRatios = listOf(0.217, 0.218, 0.219, 0.216).map { Value(it, Kind.MISURATO) }, settling = Value(-0.004, Kind.MISURATO)),
            blank.copy(role = "gammaBlack", code = 64, ratioWhite = Value(2.3E-4, Kind.STIMATO), reason = Reason.SEGNALE_BASSO),
        )
        val gamma = Gamma.Result(readings, Value(2.18, Kind.MISURATO), Value(201.5, Kind.STIMATO), Value(0.0007, Kind.MISURATO), Reason.OK)
        val csv = Csv.write(
            info.copy(sequence = m.sequence(12)!!, gammaTarget = 2.2, whiteTargetNits = 200.0),
            Reason.OK, cal, null, null, emptyList(), emptyList(), readings, gamma,
        )
        assertTrue(csv.lines().any { it.endsWith(",OK,,502,0.2176,2.2,0.217,0.218,0.219,0.216,-0.004") })
        val r = Csv.report(csv)!!
        assertEquals(readings, r.readings)
        assertEquals(12, r.videoId)
        assertEquals(listOf(2.2, 200.0), listOf(r.gammaTarget, r.whiteTargetNits))
        assertEquals(listOf(gamma.mean, gamma.whiteNits, gamma.whiteSpread), listOf(r.gammaMean, r.whiteNits, r.whiteSpread))
    }

    @Test
    fun `obiettivi della gamma non validi - rifiutati prima di scrivere`() {
        for (bad in listOf(0.0, -2.2, Double.NaN, Double.POSITIVE_INFINITY)) {
            assertThrows(IllegalArgumentException::class.java) { info.copy(gammaTarget = bad) }
            assertThrows(IllegalArgumentException::class.java) { info.copy(whiteTargetNits = bad) }
        }
    }

    @Test
    fun `intestazione con telefono, Android, fotocamera, impronta del manifest e lista di controllo`() {
        val h = Csv.header(Csv.write(info.copy(checklistConfirmed = true), Reason.OK, cal, null, null, emptyList(), emptyList(), emptyList()))
        assertEquals("OPPO", h["manufacturer"])
        assertEquals("CPH2797", h["model"])
        assertEquals("16 (API 36)", h["android"])
        assertEquals("2", h["cameraId"])
        assertEquals("0".repeat(64), h["manifestSha256"])
        assertEquals("true", h["checklistConfirmed"])
        // fuori dalla calibrazione la lista di controllo non c'è: campo vuoto, non "false"
        assertEquals("", Csv.header(text())["checklistConfirmed"])
    }

    @Test
    fun `un a capo nella modalità scritta dalla persona non entra nell'intestazione`() {
        assertThrows(IllegalArgumentException::class.java) { info.copy(pictureMode = "Filmmaker\n# reason=OK") }
        assertThrows(IllegalArgumentException::class.java) { info.copy(tvId = "tv\r1") }
        // anche il modello del telefono arriva da fuori (Build.MODEL)
        assertThrows(IllegalArgumentException::class.java) { info.copy(origin = FakeTrace.origin.copy(model = "X\n# reason=OK")) }
    }

    @Test
    fun `blocco dei risultati letto indietro`() {
        val r = Csv.results(text()).single()
        assertEquals("10", r["window_pct"])
        assertEquals(4.9, r.getValue("ratio_peak").toDouble())
        assertEquals("", r["ratio_sustained"])
        assertEquals("OK", r["reason"])
    }
}
