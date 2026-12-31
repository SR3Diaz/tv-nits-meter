package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test

class RepeatabilityTest {
    private val m = FakeTrace.manifest
    private val cal = Calibration(1.0, 2.0, 4.0, 2.0, 2.0, 0.0, 0.5, 0.4, 203.703, 101.85, null, emptyMap(), Reason.OK,
        Acceptance.Session(100, 0f, 1.6f, null))

    private fun csv(session: String, ratio: Double, tv: String = "tv-1", mode: String = "Filmmaker", video: Int = 2, reason: Reason = Reason.OK): String {
        val reading = Reading("window", 10, Value(ratio, Kind.MISURATO), Value(ratio * 203.703, Kind.STIMATO), null, null,
            null, null, null, null, Reason.OK, null, session)
        return Csv.write(Csv.Info("2026-12-09", tv, mode, m.sequence(video)!!, session, origin = FakeTrace.origin), reason, cal, null, null, emptyList(), emptyList(), listOf(reading))
    }

    /** CSV della stessa sessione senza risultati: calibrazione, controllo incrociato o cattura interrotta. */
    private fun empty(session: String, video: Int?, reason: Reason) =
        Csv.write(Csv.Info("2026-12-09", "tv-1", "Filmmaker", video?.let { m.sequence(it) }, session, origin = FakeTrace.origin), reason, cal, null, null, emptyList(), emptyList(), emptyList())

    @Test
    fun `calibrazioni, controlli incrociati, catture fallite e video SDR non tolgono né aggiungono misure`() {
        val good = listOf(csv("a", 4.9), csv("b", 5.0), csv("c", 5.1))
        val noise = listOf(
            empty("a", 1, Reason.OK), empty("b", null, Reason.OK), empty("c", 2, Reason.INTERROTTA),
            csv("d", 9.0, reason = Reason.SINCRONIA_PERSA), csv("e", 9.0, video = 3), csv("f", 9.0, video = 3),
        )
        val d = Repeatability.dispersion(good + noise, "tv-1", "Filmmaker", 2)
        assertEquals(0.2 / 5.0, d.getValue(10).number, 1e-12)
        assertTrue(Repeatability.dispersion(good + noise, "tv-1", "Filmmaker", 3).isEmpty())
    }

    @Test
    fun `una riga dei risultati senza finestra si salta, senza fermare il calcolo`() {
        val broken = csv("d", 9.0).replace("\n10,", "\n,").also { assertTrue(it.contains("\n,9.0,")) }
        val d = Repeatability.dispersion(listOf(csv("a", 4.9), csv("b", 5.0), csv("c", 5.1), broken), "tv-1", "Filmmaker", 2)
        assertEquals(0.2 / 5.0, d.getValue(10).number, 1e-12)
    }

    @Test
    fun `una misura in formato vecchio non entra nel confronto tra sessioni`() {
        val v1 = csv("c", 5.1).replace(Regex("# schemaVersion=\\d+"), "# schemaVersion=1")
        assertTrue(Repeatability.dispersion(listOf(csv("a", 4.9), csv("b", 5.0), v1), "tv-1", "Filmmaker", 2).isEmpty())
    }

    @Test
    fun `curva PQ e gamma non entrano nella dispersione delle finestre (ADR 0025)`() {
        for (video in listOf(5, 12)) {
            val texts = listOf("a", "b", "c").map { csv(it, 4.9, video = video) }
            assertTrue(Repeatability.dispersion(texts, "tv-1", "Filmmaker", video).isEmpty(), "video $video")
            // un c scritto in quei file non fa da riferimento per C_CAMBIATO
            val warn = { text: String -> Measurement.cWarnings(Value(1.0, Kind.MISURATO), listOf(text), "tv-1", "Filmmaker") }
            assertTrue(warn(texts[0].replace("# c=\n", "# c=0.5\n")).isEmpty(), "video $video")
            assertEquals(listOf("C_CAMBIATO"), warn(csv("a", 4.9).replace("# c=\n", "# c=0.5\n")))
        }
    }

    @Test
    fun `meno di 3 misure in sessioni diverse - nessun valore`() {
        assertTrue(Repeatability.dispersion(listOf(csv("a", 4.9), csv("b", 5.0)), "tv-1", "Filmmaker", 2).isEmpty())
        // due misure nella stessa sessione contano una volta
        assertTrue(Repeatability.dispersion(listOf(csv("a", 4.9), csv("b", 5.0), csv("b", 5.1)), "tv-1", "Filmmaker", 2).isEmpty())
    }

    @Test
    fun `3 misure - dispersione (max - min) diviso media`() {
        val texts = listOf(csv("a", 4.9), csv("b", 5.0), csv("c", 5.1), csv("d", 9.0, tv = "tv-2"), csv("e", 9.0, mode = "Standard"))
        val d = Repeatability.dispersion(texts, "tv-1", "Filmmaker", 2)
        assertEquals(0.2 / 5.0, d.getValue(10).number, 1e-12)
        assertEquals(Kind.MISURATO, d.getValue(10).kind)
    }
}
