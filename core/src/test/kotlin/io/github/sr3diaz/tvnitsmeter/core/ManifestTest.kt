package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Assertions.assertThrows
import org.junit.jupiter.api.Test
import java.io.File

class ManifestTest {
    // Il vero manifest dei video: i valori attesi vengono dalle tabelle della sezione 7 del design, non dal parser.
    private val text = File("../patterns/manifest.json").readText()
    private val manifest = Manifest.parse(text)

    @Test
    fun `preambolo e pause come nella sezione 7`() {
        assertEquals(10.0, manifest.leadS)
        assertEquals(5.0, manifest.gapS)
        with(manifest.preamble) {
            assertEquals(listOf(1.0, 0.4, 0.8, 0.4), listOf(startS, bit0S, bit1S, pauseS))
            assertEquals(4, idBits)
            assertEquals(4, versionBits)
        }
    }

    @Test
    fun `calibrazione con le patch a 100, 203 e 400 nits`() {
        val cal = manifest.sequence(1)!!
        assertEquals(1, cal.version)
        assertEquals(listOf("shape100", "anchor203", "shape400"), cal.segments.map { it.role })
        assertEquals(listOf(509, 573, 636), cal.segments.map { it.code })
        assertEquals(listOf(8.0, 14.0, 8.0), cal.segments.map { it.durationS })
        // i nits del manifest sono quelli esatti del codice (sezione 2), entro l'arrotondamento a 3 decimali
        for (s in cal.segments) assertEquals(Pq.nits(s.code), s.nits!!, 5e-4)
    }

    @Test
    fun `misura HDR10 con il controllo a 203 e sette finestre, SDR senza controllo`() {
        val hdr = manifest.sequence(2)!!
        assertEquals("pq", hdr.transfer)
        assertEquals("midtoneCheck", hdr.segments.first().role)
        assertEquals(listOf(1, 2, 5, 10, 25, 50, 100), hdr.segments.drop(1).map { it.windowPct })
        assertEquals(listOf(10.0, 12.5, 8.0, 32.0, 8.0, 10.0, 32.0), hdr.segments.drop(1).map { it.durationS })
        assertEquals(listOf(10, 100), hdr.segments.filter { it.sustained }.map { it.windowPct })

        val sdr = manifest.sequence(3)!!
        assertEquals("bt709", sdr.transfer)
        assertEquals(hdr.segments.drop(1).map { it.copy(nits = null) }, sdr.segments)
    }

    @Test
    fun `video 12 con lo sfondo, gli altri senza (ADR 0026)`() {
        assertEquals(listOf(12 to 1, 12 to 2), manifest.sequences.filter { it.surround != null }.map { it.id to it.version })
        val gamma = manifest.sequence(12)!!
        // assestamento, 9 bianchi e 8 grigi alternati, patch nera, ultimo bianco
        val grey = listOf("gammaWhite", "gammaGrey")
        assertEquals(listOf("gammaSettle") + List(8) { grey }.flatten() + listOf("gammaWhite", "gammaBlack", "gammaWhite"), gamma.segments.map { it.role })
        assertEquals(listOf(852, 765, 677, 590, 502, 414, 327, 239), gamma.segments.filter { it.role == "gammaGrey" }.map { it.code })
        // versione 2, H.264 a 8 bit (ADR 0042): stessi ruoli e durate, codici multipli di 4 (a 8 bit: 213, 191, 169…)
        val h264 = manifest.sequence(12, 2)!!
        assertEquals(gamma.segments.map { it.role to it.durationS }, h264.segments.map { it.role to it.durationS })
        assertEquals(listOf(213, 191, 169, 147, 126, 104, 82, 60), h264.segments.filter { it.role == "gammaGrey" }.map { it.code / 4 })
        assertTrue(h264.segments.all { it.code % 4 == 0 })
        assertEquals(1, gamma.version)
        assertNull(manifest.sequence(12, 3))
    }

    @Test
    fun `metadati HDR dei video della curva PQ come nella tabella del progetto (ADR 0025)`() {
        val expected = mapOf(
            5 to Triple(1000.0, 402, 41), 6 to Triple(10000.0, 10000, 10000), 7 to Triple(700.0, 402, 41), 8 to Triple(4000.0, 402, 41),
            9 to Triple(10000.0, 402, 41), 10 to Triple(1000.0, 10000, 10000), 11 to Triple(null, 0, 0),
        )
        assertEquals(expected, expected.keys.associateWith { id -> manifest.sequence(id)!!.let { Triple(it.masteringMaxNits, it.maxCll, it.maxFall) } })
        assertNull(manifest.sequence(12)!!.maxCll)
    }

    @Test
    fun `ID sconosciuto non ha sequenza`() {
        assertNull(manifest.sequence(13)) // 5–11 sono della M5b (ADR 0025), 12 dell'ADR 0026
        assertNull(manifest.sequence(4)) // uscito dall'app (QC3, ADR 0026): vive in tools/v0/video-4.json, l'ID non si riusa
    }

    @Test
    fun `impronta SHA-256 del manifest in esadecimale, come sha256sum`() {
        // vettore di prova di FIPS 180-2 per "abc"
        assertEquals("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", Manifest.sha256("abc"))
    }

    @Test
    fun `schemaVersion diversa da 1 si rifiuta`() {
        val other = text.replaceFirst("\"schemaVersion\": 1", "\"schemaVersion\": 2")
        assertThrows(IllegalArgumentException::class.java) { Manifest.parse(other) }
    }
}
