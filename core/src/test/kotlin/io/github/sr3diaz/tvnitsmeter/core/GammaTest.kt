package io.github.sr3diaz.tvnitsmeter.core

import io.github.sr3diaz.tvnitsmeter.core.FakeTrace.K
import io.github.sr3diaz.tvnitsmeter.core.FakeTrace.Run
import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertNotNull
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test
import java.util.IdentityHashMap
import kotlin.math.abs
import kotlin.random.Random

/** Gamma del video 12 (ADR 0024, 0026, 0027): i valori attesi vengono dalla TV finta, una legge di potenza. */
class GammaTest {
    private val m = FakeTrace.manifest
    private val seq = m.sequence(12)!!
    private val greys = listOf(852, 765, 677, 590, 502, 414, 327, 239)
    private val long = FakeTrace.GAMMA_EXPOSURES_NS[2]

    private val calibration = run {
        val ladder = ExposureLadder.forCalibration(959.0, 1.6, 100, K, 100_000L..32_000_000_000L, 66_666_667L)
        val trace = FakeTrace.frames(FakeTrace.runs(m.sequence(1)!!), exposures = ladder.exposureNs)
        Calibration.from(Segmenter.segment(trace, m, setOf(1), FakeTrace.onS), trace, Acceptance.Session(100, 0f, 1.6f, null))
    }

    private fun measure(
        runs: List<Run> = FakeTrace.gammaRuns(),
        cal: Calibration? = calibration,
        session: Acceptance.Session = calibration.session,
        modify: (FrameSummary, Run?) -> FrameSummary = { f, _ -> f },
    ): Gamma.Result {
        // la segmentazione vede i frame veri, le modifiche toccano solo la misura
        val seg = Segmenter.segment(FakeTrace.gammaFrames(runs), m, setOf(12), FakeTrace.onS)
        return Gamma.measure(seg, FakeTrace.gammaFrames(runs, modify = modify), session, cal, "sessione di prova")
    }

    private fun Gamma.Result.grey(code: Int) = readings.single { it.code == code }
    private fun Gamma.Result.whites() = readings.filter { it.role == "gammaWhite" }
    private fun segment(code: Int) = "segment${seq.segments.indexOfFirst { it.code == code }}"
    private fun shaped(f: FrameSummary, x: Double) = f.copy(quads = listOf(1 + x, 1 - x, 1 + x, 1 - x).map { f.blackG + f.green * it })

    @Test
    fun `legge di potenza - gamma di ogni grigio e media, bianco e patch nera`() {
        for (gamma in listOf(1.8, 2.2, 2.4)) {
            val r = measure(FakeTrace.gammaRuns(white = 300.0, gamma = gamma))
            assertEquals(Reason.OK, r.reason)
            assertEquals(listOf("gammaWhite", "gammaGrey", "gammaWhite"), r.readings.take(3).map { it.role })
            assertEquals(19, r.readings.size) // 10 bianchi, 8 grigi e la patch nera; l'assestamento non si misura
            for (code in greys) {
                val x = r.grey(code)
                assertEquals(Reason.OK, x.reason, "$code")
                assertEquals(Math.pow((code - 64) / 876.0, gamma), x.ratioWhite!!.number, 1e-9, "$code")
                assertEquals(gamma, x.gamma!!.number, 1e-9, "$code")
                assertEquals(listOf(Kind.MISURATO, Kind.MISURATO), listOf(x.ratioWhite.kind, x.gamma.kind))
                assertNull(x.nitsPeak)
                assertEquals("sessione di prova", x.calibration)
            }
            assertEquals(gamma, r.mean!!.number, 1e-9)
            assertEquals(Kind.MISURATO, r.mean.kind)
            assertEquals(300.0, r.whiteNits!!.number, 1e-6)
            assertEquals(Kind.STIMATO, r.whiteNits.kind)
            assertEquals(0.0, r.whiteSpread!!.number, 1e-9)
            // luce parassita: 0,02% del bianco, fuori dalla zona valida, quindi STIMATA e senza gamma
            val black = r.grey(64)
            assertEquals(0.0002, black.ratioWhite!!.number, 1e-9)
            assertEquals(Kind.STIMATO, black.ratioWhite.kind)
            assertEquals(Reason.SEGNALE_BASSO, black.reason)
            assertNull(black.gamma)
        }
    }

    @Test
    fun `un grigio fuori dalla legge cambia il suo punto e pesa sulla media come nella retta per l'origine`() {
        val r = measure(modify = { f, run -> if (run?.label == segment(502)) FakeTrace.summary(f.meta, f.s * 1.1) else f })
        // a mano: V = 0,5; r = 0,5^2,2 · 1,1, quindi gamma = 2,2 + ln 1,1 / ln 0,5
        assertEquals(2.2 + Math.log(1.1) / Math.log(0.5), r.grey(502).gamma!!.number, 1e-9)
        assertEquals(2.2, r.grey(590).gamma!!.number, 1e-9)
        val squares = greys.sumOf { Math.log((it - 64) / 876.0).let { x -> x * x } }
        assertEquals(2.2 + Math.log(1.1) * Math.log(0.5) / squares, r.mean!!.number, 1e-9)
    }

    @Test
    fun `deriva lenta della TV - annullata dalla media dei due bianchi vicini, visibile nella stabilità`() {
        // −5% in 160 s, più del riscaldamento misurato (circa −1% ogni 10 minuti)
        val r = measure(modify = { f, _ -> FakeTrace.summary(f.meta, f.s * (1 - 0.05 * f.meta.timestampNs / 160e9)) })
        for (code in greys) assertEquals(2.2, r.grey(code).gamma!!.number, 0.005, "$code")
        assertEquals(0.037, r.whiteSpread!!.number, 0.003) // 9 intervalli da 13 s: 117 s su 160 del 5%
    }

    @Test
    fun `riempimento - controllato sui bianchi al 3 percento, mai sui grigi (ADR 0027)`() {
        for ((x, expected) in listOf(0.029 to Reason.OK, 0.031 to Reason.NON_RIEMPITA)) {
            val r = measure(modify = { f, run -> if (run?.label == "segment3") shaped(f, x) else f })
            assertEquals(expected, r.whites()[1].reason, "scarto $x")
            assertEquals(expected == Reason.OK, r.whites()[1].ratioWhite != null)
            // il grigio vicino usa l'altro bianco
            assertEquals(2.2, r.grey(852).gamma!!.number, 1e-9)
        }
        val grey = measure(modify = { f, run -> if (run?.label == segment(239)) shaped(f, 0.053) else f })
        assertEquals(Reason.OK, grey.grey(239).reason)
    }

    @Test
    fun `riempimento - basta un solo quadrante fuori posto, non la media dei quattro`() {
        // a mano: 1,040 / 1,01 − 1 = 2,97%; 1,041 / 1,01025 − 1 = 3,04%; con l'8% la media dei quattro scarti sarebbe 2,9%
        for ((x, expected) in listOf(0.040 to Reason.OK, 0.041 to Reason.NON_RIEMPITA, 0.08 to Reason.NON_RIEMPITA)) {
            for (quad in 0..3) {
                val r = measure(cal = null, modify = { f, run ->
                    if (run?.label != "segment3") f else f.copy(quads = List(4) { f.blackG + f.green * if (it == quad) 1 + x else 1.0 })
                })
                assertEquals(expected, r.whites()[1].reason, "quadrante $quad, $x")
            }
        }
    }

    @Test
    fun `riempimento - mediana sui frame, non media`() {
        // storti pochi frame ma molto: la media direbbe 4%. Storti la maggior parte ma poco: la media direbbe 2,7%
        for ((every, x, expected) in listOf(Triple({ i: Int -> i % 5 == 0 }, 0.2, Reason.OK), Triple({ i: Int -> i % 3 != 0 }, 0.04, Reason.NON_RIEMPITA))) {
            var i = 0
            val r = measure(cal = null, modify = { f, run -> if (run?.label == "segment3" && every(i++)) shaped(f, x) else f })
            assertEquals(expected, r.whites()[1].reason, "scarto $x")
        }
    }

    @Test
    fun `grigio senza nessun bianco vicino - prende il motivo dei bianchi`() {
        val r = measure(modify = { f, run -> if (run?.label in listOf("segment3", "segment5")) shaped(f, 0.05) else f })
        assertEquals(Reason.NON_RIEMPITA, r.grey(765).reason)
        assertNull(r.grey(765).gamma)
        assertNull(r.grey(765).ratioWhite)
        assertEquals(Reason.OK, r.grey(852).reason)
        assertEquals(2.2, r.mean!!.number, 1e-9)
        // nessun bianco in tutta la cattura: nessun numero
        val none = measure(modify = { f, run -> if (run != null && runRole(run) == "gammaWhite") shaped(f, 0.05) else f })
        assertEquals(Reason.NON_RIEMPITA, none.reason)
        assertNull(none.mean)
        assertNull(none.whiteNits)
        assertNull(none.whiteSpread)
        assertNull(none.grey(64).ratioWhite)
    }

    private fun runRole(run: Run) = run.label.removePrefix("segment").toIntOrNull()?.let { seq.segments[it].role }

    @Test
    fun `gradino singolo - il grigio al 20 percento vale solo se le coppie attraversate sono lineari (ADR 0024)`() {
        // il tempo da 133 ms legge di più di quello da 33 ms: il 20% ha solo il 133 ms, il bianco solo 8 e 33 ms
        for ((error, expected) in listOf(1.019 to Reason.OK, 1.021 to Reason.NON_LINEARE)) {
            val r = measure(modify = { f, _ -> if (f.meta.exposureNs == long) FakeTrace.summary(f.meta, f.s * error) else f })
            assertEquals(expected, r.grey(239).reason, "errore $error")
            assertEquals(expected == Reason.OK, r.grey(239).gamma != null)
            // i grigi chiari non passano dal 133 ms
            assertEquals(Reason.OK, r.grey(852).reason)
        }
    }

    @Test
    fun `linearità su ogni coppia - un grigio con tre tempi non passa con una coppia fuori dal 2 percento (ADR 0028)`() {
        // il grigio al 60% ha validi tutti e tre i tempi: 8-33 ms perfetta, 33-133 ms sbagliata solo in quella patch.
        // La mediana mescolata delle due coppie resterebbe dentro il 2%
        for ((error, expected) in listOf(1.019 to Reason.OK, 1.021 to Reason.NON_LINEARE, 1.03 to Reason.NON_LINEARE)) {
            val r = measure(modify = { f, run ->
                if (f.meta.exposureNs == long && run?.label == segment(590)) FakeTrace.summary(f.meta, f.s * error) else f
            })
            assertEquals(expected, r.grey(590).reason, "errore $error")
            assertEquals(expected == Reason.OK, r.grey(590).gamma != null)
            // gli altri grigi hanno ancora la coppia controllata altrove
            assertEquals(Reason.OK, r.grey(239).reason)
        }
    }

    @Test
    fun `gradino singolo - coppia mai controllata nella cattura - NON_LINEARE`() {
        // i grigi dal 30% al 60% perdono il 133 ms (al 60% è al 71% del fondo scala): nessuna patch collega più 33 e 133 ms
        val r = measure(modify = { f, run ->
            if (f.meta.exposureNs == long && run?.label in listOf(590, 502, 414, 327).map(::segment)) f.copy(satFrac = 0.5) else f
        })
        assertEquals(Reason.NON_LINEARE, r.grey(239).reason)
        // gli altri restano sui gradini del bianco
        assertEquals(Reason.OK, r.grey(414).reason)
    }

    @Test
    fun `POCHI_FRAME - meno di 10 frame nella media, contati dal secondo 1 (ADR 0027)`() {
        for ((keep, expected) in listOf(10 to Reason.OK, 9 to Reason.POCHI_FRAME)) {
            val runs = FakeTrace.gammaRuns()
            val seg = Segmenter.segment(FakeTrace.gammaFrames(runs), m, setOf(12), FakeTrace.onS)
            val patch = seg.patches.single { it.segment.code == 239 }
            val trace = FakeTrace.gammaFrames(runs)
            val t0 = trace[patch.frames.first].meta.timestampNs
            val useful = patch.frames.filter { trace[it].valid && trace[it].meta.timestampNs - t0 >= 1e9 }
            // patch accorciata: restano tutti i frame del primo secondo, ma solo keep nella parte utile
            val cut = seg.copy(patches = seg.patches.map { if (it == patch) it.copy(frames = it.frames.first..useful[keep - 1]) else it })
            val r = Gamma.measure(cut, trace, calibration.session, calibration, "")
            assertEquals(expected, r.grey(239).reason, "$keep frame")
        }
    }

    @Test
    fun `grigio sotto il 3 percento del fondo scala - SEGNALE_BASSO, media sugli altri`() {
        // 100 nits e gamma 2,4: il 20% vale 2,1 nits, l'1,5% a 133 ms; il 30% vale 5,6 nits, il 4%
        val r = measure(FakeTrace.gammaRuns(white = 100.0, gamma = 2.4))
        assertEquals(Reason.SEGNALE_BASSO, r.grey(239).reason)
        assertNull(r.grey(239).ratioWhite)
        assertEquals(Reason.OK, r.grey(327).reason)
        assertEquals(2.4, r.mean!!.number, 1e-9)
        assertEquals(Reason.OK, r.reason)
    }

    @Test
    fun `sfarfallio di un grigio sopra il 3 percento - BANDING solo per lui`() {
        // luce ±a a giri alterni della scala: differenze tra frame dello stesso gradino ±2a, quindi CV = 2a / √2
        for ((a, expected) in listOf(0.0208 to Reason.OK, 0.0216 to Reason.BANDING)) {
            var i = 0
            val r = measure(modify = { f, run ->
                if (f.meta.exposureNs == FakeTrace.GAMMA_EXPOSURES_NS[0]) i++
                if (run?.label == segment(765)) FakeTrace.summary(f.meta, f.s * (1 + a * if (i % 2 == 0) 1 else -1)) else f
            })
            assertEquals(a * Math.sqrt(2.0), r.grey(765).cv!!.number, 5e-4)
            assertEquals(expected, r.grey(765).reason, "ampiezza $a")
            assertEquals(expected == Reason.OK, r.grey(765).gamma != null)
            assertEquals(Reason.OK, r.grey(677).reason)
        }
    }

    @Test
    fun `spettro diverso da quello della calibrazione - avviso solo sui bianchi, che danno i nits`() {
        val r = measure(modify = { f, _ -> FakeTrace.summary(f.meta, f.s, rOverG = 0.5 * 1.06) })
        assertTrue(r.whites().all { it.warning == "SPETTRO_DIVERSO" && it.reason == Reason.OK })
        assertTrue(r.readings.filter { it.role != "gammaWhite" }.all { it.warning == null })
    }

    @Test
    fun `senza una calibrazione buona - le stesse gamme, nessun nits e nessun avviso sullo spettro (ADR 0036)`() {
        val expected = measure()
        for (cal in listOf(null, calibration.copy(reason = Reason.FORMA_PQ), calibration.copy(k = null))) {
            val r = measure(cal = cal)
            assertEquals(Reason.OK, r.reason)
            assertEquals(expected.readings.map { it.gamma }, r.readings.map { it.gamma })
            assertEquals(expected.mean, r.mean)
            assertEquals(expected.whiteSpread, r.whiteSpread)
            assertNull(r.whiteNits)
            assertTrue(r.readings.all { it.warning == null && it.nitsPeak == null })
        }
    }

    @Test
    fun `senza calibrazione - riempimento dei bianchi contro lo schermo uniforme iniziale, al 3 percento (ADR 0036)`() {
        for ((x, expected) in listOf(0.029 to Reason.OK, 0.031 to Reason.NON_RIEMPITA)) {
            // il telefono vede storti tutti i bianchi; lo schermo uniforme no
            val r = measure(cal = null, modify = { f, run -> if (run != null && runRole(run) == "gammaWhite") shaped(f, x) else f })
            assertEquals(expected, r.reason, "scarto $x")
            assertEquals(expected == Reason.OK, r.mean != null)
        }
        // la stessa ombreggiatura su tutto è dell'obiettivo: non toglie niente
        assertEquals(Reason.OK, measure(cal = null, modify = { f, _ -> shaped(f, 0.2) }).reason)
    }

    /** Cattura intera a 10, 40 e 120 ms, con gli intervalli tra i frame visti sulla LG (2026-12-29). */
    private fun slowScale(modify: (FrameSummary, Run?) -> FrameSummary = { f, _ -> f }): Gamma.Result {
        val trace = FakeTrace.frames(
            FakeTrace.gammaRuns(), exposures = GammaScale.HZ_100.exposureNs, stepsNs = listOf(36_662_000L, 40_220_000L, 176_662_000L),
            average = true, modify = modify,
        )
        val info = Csv.Info("", "tv", "prova", null, "", origin = FakeTrace.origin)
        val csv = Capture.measurement(trace, null, m, seq, null, 100, K, info, emptyList()).csv
        val r = Csv.report(csv)!!
        assertEquals(GammaScale.HZ_100, r.gammaScale)
        return Gamma.Result(r.readings, r.gammaMean, r.whiteNits, r.whiteSpread, r.reason!!)
    }

    @Test
    fun `seconda scala - stessa gamma e stessi rifiuti della prima (ADR 0058)`() {
        val good = slowScale()
        assertEquals(Reason.OK to 8, good.reason to good.readings.count { it.gamma != null })
        assertEquals(2.2, good.mean!!.number, 0.005)
        // telefono fuori posto: lo ferma il riempimento
        assertEquals(Reason.NON_RIEMPITA, slowScale { f, run -> if (run != null && runRole(run) == "gammaWhite") shaped(f, 0.031) else f }.reason)
        // sfarfallio oltre il 3% anche con questa scala: nessuna gamma
        for ((a, expected) in listOf(0.0208 to Reason.OK, 0.0225 to Reason.BANDING)) {
            var i = 0
            val r = slowScale { f, _ ->
                if (f.meta.exposureNs == GammaScale.HZ_100.exposureNs[0]) i++
                FakeTrace.summary(f.meta, f.s * (1 + a * if (i % 2 == 0) 1 else -1))
            }
            assertEquals(expected, r.reason, "ampiezza $a")
        }
    }

    @Test
    fun `senza calibrazione - schermo uniforme illeggibile, nessun numero perché il riempimento non si può controllare`() {
        val r = measure(cal = null, modify = { f, run -> if (run?.label == "segment0") f.copy(satFrac = 0.5) else f })
        assertEquals(Gamma.Result(emptyList(), null, null, null, Reason.SATURO), r)
    }

    @Test
    fun `video sbagliato, sincronia persa e parametri cambiati`() {
        val wrong = Gamma.measure(Segmenter.Result(seq, Reason.VIDEO_NON_VALIDO, emptyList()), emptyList(), calibration.session, calibration, "")
        assertEquals(Reason.VIDEO_NON_VALIDO, wrong.reason)
        // persa dal grigio al 20% in poi: senza la patch nera non resta nessun numero (ADR 0028)
        val runs = FakeTrace.gammaRuns()
        val i = runs.indexOfFirst { it.label == segment(239) }
        runs[i] = runs[i].copy(seconds = 5.0)
        val lost = measure(runs)
        assertEquals(Gamma.Result(emptyList(), null, null, null, Reason.SINCRONIA_PERSA), lost)
        val iso = measure(session = calibration.session.copy(iso = 200))
        assertEquals(Reason.PARAMETRI_CAMBIATI, iso.reason)
    }

    /** Il lettore salta di [jump] secondi quando il video è al secondo [at] dall'inizio dell'assestamento. */
    private fun jumped(at: Double, jump: Double): List<Run> {
        val runs = FakeTrace.gammaRuns()
        val first = runs.indexOfFirst { it.label == "segment0" }
        val video = runs.drop(first)
        val total = video.sumOf { it.seconds }
        val cut = { from: Double, to: Double ->
            var t = 0.0
            video.mapNotNull { r ->
                val lo = maxOf(from, t)
                t += r.seconds
                r.copy(seconds = minOf(to, t) - lo).takeIf { it.seconds > 0 }
            }
        }
        return runs.take(first) + cut(0.0, at) + cut(maxOf(0.0, at + jump), total)
    }

    /** Sequenza dall'assestamento all'ultimo bianco, in secondi. */
    private val videoS = seq.segments.sumOf { it.durationS }

    @Test
    fun `salto del lettore - mai un numero alla patch sbagliata`() {
        var readable = 0
        for (jump in listOf(60.0, -30.0, 10.0, -10.0)) {
            for (step in 0 until (videoS * 4).toInt()) {
                val at = step * 0.25
                for (x in measure(jumped(at, jump)).readings.filter { it.gamma != null }) {
                    readable++
                    assertEquals(2.2, x.gamma!!.number, 0.05, "salto $jump a $at s, grigio ${x.code}")
                }
            }
        }
        assertTrue(readable > 0) // qualche numero c'è: il test non passa a vuoto
    }

    @Test
    fun `salto in avanti di un bianco e un grigio in ogni punto del video - nessun grigio ha un numero (ADR 0028)`() {
        val lastWhite = videoS - seq.segments.last().durationS
        for (jump in listOf(13.0, 26.0)) {
            for (step in 0 until (videoS * 10).toInt()) {
                val at = step / 10.0
                val r = measure(jumped(at, jump))
                if (at < lastWhite) {
                    assertEquals(Gamma.Result(emptyList(), null, null, null, Reason.SINCRONIA_PERSA), r, "salto $jump a $at s")
                } else {
                    // dopo la patch nera il salto non toglie nessun grigio: i numeri, se ci sono, sono giusti
                    for (x in r.readings.filter { it.gamma != null }) assertEquals(2.2, x.gamma!!.number, 1e-9, "salto $jump a $at s")
                }
            }
        }
    }

    @Test
    fun `salto all'indietro di un bianco e un grigio in ogni punto del video - mai un numero sbagliato (ADR 0028)`() {
        for (jump in listOf(-13.0, -26.0)) {
            val random = Random(1)
            val wrong = (0 until (videoS * 4).toInt()).map { it * 0.25 }.filter { it + jump >= 0 }.filter { at ->
                // ogni patch ha il suo livello, entro lo 0,2%: un grigio ripetuto non è mai uguale a sé stesso
                val level = IdentityHashMap<Run, Double>()
                val r = measure(jumped(at, jump), modify = { f, run ->
                    if (run == null) f else FakeTrace.summary(f.meta, f.s * level.getOrPut(run) { random.nextDouble(0.998, 1.002) })
                })
                r.readings.any { it.gamma != null && abs(it.gamma.number - 2.2) > 0.05 }
            }
            assertEquals(emptyList<Double>(), wrong, "salto $jump")
        }
    }

    @Test
    fun `schermate del lettore dopo la fine del video - la cattura resta buona (ADR 0028)`() {
        val expected = measure()
        val screens = listOf(
            // menu subito, poi la TV cambia schermata
            listOf(Run("menu", 8.0, 60.0), Run("menu2", 5.0, 120.0), Run("menu3", 7.0, 20.0)),
            // 8 s di nero in tutto, poi un menu di 5 s: le stesse durate della patch nera e dell'ultimo bianco
            listOf(Run("nero", 3.0, 0.0), Run("menu", 5.0, 120.0), Run("menu2", 7.0, 40.0)),
            listOf(Run("nero", 3.0, 0.0), Run("menu", 5.0, 340.0), Run("menu2", 7.0, 0.0)),
            // il lettore ricomincia il video
            FakeTrace.gammaRuns().take(12),
        )
        for (after in screens) assertEquals(expected, measure(FakeTrace.gammaRuns() + after), after.first().label)
    }

    @Test
    fun `patch nera non riconosciuta - tutta la cattura persa, l'ultimo bianco invece può mancare (ADR 0028)`() {
        val trace = FakeTrace.gammaFrames()
        val video = FakeTrace.gammaRuns().sumOf { it.seconds } - m.gapS
        for ((end, expected) in listOf(video - 0.5 to Reason.OK, video - 5.5 to Reason.SINCRONIA_PERSA)) {
            val cut = trace.filter { 0.3 + it.meta.timestampNs / 1e9 < end }
            val r = Gamma.measure(Segmenter.segment(cut, m, setOf(12), FakeTrace.onS), cut, calibration.session, calibration, "")
            assertEquals(expected, r.reason, "fine a $end s")
            assertEquals(if (expected == Reason.OK) 8 else 0, r.readings.count { it.gamma != null })
        }
    }

    @Test
    fun `ordine dei livelli impossibile - sincronia persa su tutta la cattura`() {
        // un grigio più chiaro di un bianco, o di un grigio con il codice più alto, vuol dire patch abbinate male
        for ((code, factor) in listOf(852 to 1.3, 502 to 1.6)) {
            val r = measure(modify = { f, run -> if (run?.label == segment(code)) FakeTrace.summary(f.meta, f.s * factor) else f })
            assertEquals(Reason.SINCRONIA_PERSA, r.reason, "$code")
            assertTrue(r.readings.none { it.gamma != null || it.ratioWhite != null })
            assertNull(r.mean)
            assertNull(r.whiteNits)
        }
    }

    @Test
    fun `un frame con un tempo fuori dalla scala non fa perdere la cattura`() {
        // il primo frame può avere ancora i parametri di prima: più lungo di tutti, o in mezzo alla scala
        for (exposure in listOf(200_000_000L, 133_333_334L, 10_000_000L)) {
            val trace = FakeTrace.gammaFrames().mapIndexed { i, f -> if (i == 0) f.copy(meta = f.meta.copy(exposureNs = exposure)) else f }
            val seg = Segmenter.segment(trace, m, setOf(12), FakeTrace.onS)
            val r = Gamma.measure(seg, trace, calibration.session, calibration, "")
            assertEquals(8, r.readings.count { it.gamma != null }, "$exposure ns")
            assertNotNull(r.grey(64).ratioWhite, "$exposure ns")
        }
    }

    @Test
    fun `cattura senza nessun grigio - nessun numero nemmeno per il bianco`() {
        val labels = greys.map { segment(it) }
        val r = measure(modify = { f, run -> if (run?.label in labels) f.copy(meta = f.meta.copy(iso = 200)) else f })
        assertEquals(Reason.PARAMETRI_CAMBIATI, r.reason)
        assertEquals(Reason.OK, r.whites().first().reason)
        assertNull(r.whiteNits)
        assertNull(r.whiteSpread)
    }

    @Test
    fun `rapporto di ogni quadrante - l'ombreggiatura dell'obiettivo si annulla, una gamma diversa resta`() {
        // metà zona vede ogni grigio più luminoso del 4%; l'ombreggiatura del 20% c'è su tutto
        val r = measure(cal = null, modify = { f, run ->
            val lift = if (run != null && runRole(run) == "gammaGrey") 1.04 else 1.0
            f.copy(quads = listOf(1.2, 0.8, 1.2, 0.8).mapIndexed { i, shade -> f.blackG + f.green * shade * if (i < 2) lift else 1.0 })
        })
        val x = r.grey(502)
        for ((q, lift) in listOf(1.04, 1.04, 1.0, 1.0).withIndex()) assertEquals(lift * x.ratioWhite!!.number, x.quadRatios!![q].number, 1e-12, "quadrante $q")
        // la gamma di quel lato è più bassa: tutti i grigi più luminosi del 4%
        val quads = Gamma.quadMeans(r.readings)!!.map { it.number }
        assertEquals(r.mean!!.number, quads[2], 1e-9)
        assertEquals(quads[0], quads[1], 1e-9)
        assertTrue(quads[0] < quads[2] - 0.02)
        assertNull(Gamma.quadMeans(r.readings.map { it.copy(quadRatios = null) }))
        assertNull(Gamma.quadMeans(emptyList()))
        assertTrue(r.whites().all { it.quadRatios == null } && r.grey(64).quadRatios == null)
    }

    @Test
    fun `versione 2 del video, H264 a 8 bit - riconosciuta dal preambolo e misurata con i suoi codici (ADR 0042)`() {
        for (gamma in listOf(2.2, 2.4)) {
            val trace = FakeTrace.gammaFrames(FakeTrace.gammaRuns(gamma = gamma, version = 2))
            val r = Csv.report(V0Capture.outcome(trace).csv)!!
            assertEquals(Reason.OK, r.reason)
            assertEquals(12, r.videoId)
            assertEquals("12.2", Csv.header(V0Capture.outcome(trace).csv)["video"])
            assertEquals(gamma, r.gammaMean!!.number, 1e-6)
            val grey = r.readings.filter { it.role == "gammaGrey" }
            assertEquals(listOf(852, 764, 676, 588, 504, 416, 328, 240), grey.map { it.code })
            assertEquals(listOf(90, 80, 70, 60, 50, 40, 30, 20), grey.map { Gamma.percent(it.code!!) })
        }
        // una versione che non c'è nel manifest non si misura
        val unknown = FakeTrace.runs(seq.copy(version = 3, segments = emptyList())) + FakeTrace.gammaRuns().drop(FakeTrace.runs(seq.copy(segments = emptyList())).size)
        assertEquals(Reason.VIDEO_NON_VALIDO, Segmenter.segment(FakeTrace.gammaFrames(unknown), m, setOf(12), FakeTrace.onS).reason)
    }

    @Test
    fun `nomi dei grigi per la UI`() = assertEquals(listOf(90, 80, 70, 60, 50, 40, 30, 20), greys.map(Gamma::percent))

    @Test
    fun `luce che si muove - seconda metà contro prima metà di ogni grigio, zero se è ferma`() {
        for (x in measure().readings.filter { it.role == "gammaGrey" }) assertEquals(0.0, x.settling!!.number, 1e-9)
        // il grigio 502 sale in linea retta del 2% al secondo: tra le due metà c'è metà del tempo misurato
        val first = HashMap<String, Long>()
        val r = measure(modify = { f, run ->
            if (run?.label != segment(502)) f
            else FakeTrace.summary(f.meta, f.s * (1 + 0.02 * (f.meta.timestampNs - first.getOrPut(run.label) { f.meta.timestampNs }) / 1e9))
        })
        val moved = r.grey(502).settling!!
        assertTrue(moved.number in 0.02..0.1, "$moved")
        assertEquals(Kind.MISURATO, moved.kind)
        assertEquals(0.0, r.grey(590).settling!!.number, 1e-9)
        assertNull(r.whites().first().settling)
    }

    @Test
    fun `scarto dal riferimento - positivo se il grigio è più chiaro`() {
        val r = measure()
        // a mano: V^2,2 / V^2,4 − 1 = V^−0,2 − 1; con V = 0,5 (codice 502) +14,87%
        val x = Gap.of(r.grey(502), Reference.G24)!!
        assertEquals(0.1487, x.gap.number, 1e-4)
        assertEquals(Kind.MISURATO, x.gap.kind)
        assertEquals(Verdict.PIU_CHIARO, x.verdict)
        assertEquals(0.0, Gap.of(r.grey(502), Reference.G22)!!.gap.number, 1e-9)
        // solo per i grigi con un numero
        assertNull(Gap.of(r.grey(64), Reference.G22))
        assertNull(Gap.of(r.whites().first(), Reference.G22))
    }

    @Test
    fun `avviso prima del Play - grigi e bianco fuori dalla copertura con gli obiettivi scelti`() {
        val ladder = ExposureLadder.forGamma(100_000L..32_000_000_000L, 66_666_667L)
        val coverage = ExposureLadder.coverage(ladder, 959.0, 0.0185913, Thresholds.GAMMA_MIN_VALID_STEPS) // 4,01–1712 nits
        val out = { gamma: Double, white: Double -> Gamma.outOfCoverage(seq, gamma, white, coverage) }
        assertTrue(out(2.2, 200.0).isEmpty()) // 20%: 200 · 0,1998^2,2 = 5,8 nits
        // ADR 0026: a 160 nits e gamma 2,4 il 20% resta senza numero (160 · 0,1998^2,4 = 3,35)
        val (segment, nits) = out(2.4, 160.0).single()
        assertEquals(239, segment.code)
        assertEquals(3.35, nits.number, 0.01)
        assertEquals(Kind.STIMATO, nits.kind)
        // bianco oltre l'80% al tempo più corto: una volta sola, non una per ogni bianco del video
        assertEquals(listOf(940), out(2.2, 1800.0).map { it.first.code })
        assertNotNull(out(2.4, 60.0).find { it.first.code == 327 }) // 60 · 0,3002^2,4 = 3,3 nits
    }
}
