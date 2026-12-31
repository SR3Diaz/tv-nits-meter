package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertFalse
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test

class CompatReportTest {
    // camera 2 del Find X9 letta in M0
    private val findX9 = CompatReport.Camera(
        id = "2", hardwareLevel = "LEVEL_3", capabilities = setOf("RAW", "MANUAL_SENSOR", "BACKWARD_COMPATIBLE"), cfa = 3,
        exposureRangeNs = 100_000L..32_000_000_000L, isoRange = 100..19200, rawSize = "4096x3072", apertures = listOf(1.6f),
        dynamicBlack = true, dynamicWhite = true, rollingShutterSkew = false,
    )

    @Test
    fun `rifiuto senza RAW, senza MANUAL_SENSOR e con un mosaico non Bayer`() {
        assertEquals(listOf("RAW"), findX9.copy(capabilities = setOf("MANUAL_SENSOR")).missing)
        assertEquals(listOf("MANUAL_SENSOR"), findX9.copy(capabilities = setOf("RAW")).missing)
        for (cfa in listOf(4, 5, 6, null)) assertEquals(listOf("mosaico Bayer"), findX9.copy(cfa = cfa).missing, "cfa $cfa")
        assertTrue(findX9.missing.isEmpty())
        // Camera2 garantisce solo "oltre 100 ms": senza 133 ms la gamma non si può misurare
        for (range in listOf(100_000L..125_000_000L, 10_000_000L..1_000_000_000L, null)) {
            assertEquals(listOf("tempi da 8,3 a 133 ms"), findX9.copy(exposureRangeNs = range).missing, "$range")
        }
        assertTrue(findX9.copy(exposureRangeNs = 100_000L..133_333_333L, apertures = emptyList()).missing.isEmpty())
    }

    @Test
    fun `accettati i quattro mosaici Bayer, con i verdi al posto giusto`() {
        // costanti Camera2: 0 RGGB, 1 GRBG, 2 GBRG, 3 BGGR; i verdi stanno nelle celle (0,1)+(1,0) o (0,0)+(1,1)
        val expected = mapOf(0 to "RGGB", 1 to "GRBG", 2 to "GBRG", 3 to "BGGR")
        for ((v, name) in expected) {
            val cfa = findX9.copy(cfa = v).bayer!!
            assertEquals(name, cfa.name)
            val greens = cfa.name.indices.filter { cfa.name[it] == 'G' }
            assertTrue(greens == listOf(1, 2) || greens == listOf(0, 3), "$name: verdi in $greens")
        }
    }

    @Test
    fun `a parità di apertura si sceglie la camera non logica`() {
        // Find X9 in M3: la camera logica 0 viene prima della 2 nell'elenco e ha la stessa f/1.6
        val logical = findX9.copy(id = "0", capabilities = findX9.capabilities + "LOGICAL_MULTI_CAMERA")
        assertEquals("2", CompatReport.choose(listOf(logical, findX9))?.id)
        // l'apertura conta prima: una logica più luminosa vince
        assertEquals("0", CompatReport.choose(listOf(logical.copy(apertures = listOf(1.4f)), findX9))?.id)
    }

    @Test
    fun `tra le camere idonee si sceglie l'apertura più grande`() {
        val tele = findX9.copy(id = "3", apertures = listOf(2.6f))
        val noRaw = findX9.copy(id = "4", apertures = listOf(1.4f), capabilities = setOf("MANUAL_SENSOR"))
        assertEquals("2", CompatReport.choose(listOf(tele, noRaw, findX9))?.id)
        assertNull(CompatReport.choose(listOf(noRaw)))
    }

    @Test
    fun `corpo della issue senza fingerprint, numero di serie o account`() {
        val body = CompatReport.body("OPPO", "CPH2797", "16", listOf(findX9), Reason.OK)
        assertTrue(body.startsWith("Telefono: OPPO CPH2797\nAndroid: 16\n"))
        assertTrue(body.contains("mosaico BGGR"))
        for (word in listOf("fingerprint", "serial", "serie", "account", "@")) assertFalse(body.contains(word, ignoreCase = true), word)
        // solo righe delle voci ammesse (sezione 10)
        val allowed = listOf("Telefono:", "Android:", "Camera ", "  esposizione", "  chiavi annunciate nei risultati", "  manca:", "Calibrazione:")
        for (line in body.lines().filter { it.isNotBlank() }) assertTrue(allowed.any { line.startsWith(it) }, line)
    }

    @Test
    fun `corpo in inglese senza parole italiane, con gli stessi dati`() {
        val poor = findX9.copy(id = "4", capabilities = setOf("X"), cfa = 5, exposureRangeNs = null)
        val body = CompatReport.body("OPPO", "CPH2797", "17", listOf(findX9, poor), Reason.OK, italian = false)
        assertTrue(body.startsWith("Phone: OPPO CPH2797\nAndroid: 17\n"))
        assertTrue(body.contains("  missing: nothing\n"))
        assertTrue(body.contains("  missing: RAW, MANUAL_SENSOR, Bayer mosaic, exposures from 8.3 to 133 ms\n"))
        for (word in listOf("telefono", "livello", "capacità", "esposizione", "mosaico", "chiavi", "nero", "bianco", "manca", "niente", "tempi", "calibrazione"))
            assertFalse(body.contains(word, ignoreCase = true), word)
        // stesse righe e stessi numeri della versione italiana
        val digits = { s: String -> Regex("[0-9][0-9x.]*").findAll(s.replace("8,3", "8.3")).map { it.value }.toList() }
        assertEquals(digits(CompatReport.body("OPPO", "CPH2797", "17", listOf(findX9, poor), Reason.OK)), digits(body))
    }

    @Test
    fun `URL codificato appena sotto e appena sopra 6000 caratteri`() {
        val base = CompatReport.issue("Prova", "").url // URL con il corpo vuoto
        val room = 6000 - base.length
        val fits = CompatReport.issue("Prova", "a".repeat(room))
        assertEquals(6000, fits.url.length)
        assertNull(fits.clipboard)
        val over = CompatReport.issue("Prova", "a".repeat(room + 1))
        assertEquals("https://github.com/SR3Diaz/tv-nits-meter/issues/new?title=Prova", over.url)
        assertEquals("a".repeat(room + 1), over.clipboard)
        // spazi e a capo codificati, niente "+"
        assertTrue(CompatReport.issue("a b", "c\nd").url.endsWith("?title=a%20b&body=c%0Ad"))
    }
}
