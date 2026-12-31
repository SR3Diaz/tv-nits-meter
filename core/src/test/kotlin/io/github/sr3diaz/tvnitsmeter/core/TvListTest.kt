package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertNotEquals
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Assertions.assertThrows
import org.junit.jupiter.api.Test

class TvListTest {
    @Test
    fun `andata e ritorno, con id diversi e nome senza spazi ai bordi`() {
        val list = TvList.EMPTY.add("  TV QN90A ", "Samsung").add("Camera", "Other")
        val back = TvList.parse(list.encode())!!
        assertEquals(list, back)
        assertEquals(listOf("TV QN90A", "Camera"), back.tvs.map { it.label })
        assertEquals("Samsung", back.tvs[0].brand)
        assertNotEquals(back.tvs[0].id, back.tvs[1].id)
        assertEquals(1, back.schemaVersion)
    }

    @Test
    fun `schema sconosciuto o file rovinato - non si legge, così non si sovrascrive`() {
        assertNull(TvList.parse("""{"schemaVersion":2,"tvs":[]}"""))
        assertNull(TvList.parse("""{"schemaVersion":1,"tvs":[{"id":"a"""))
        assertNull(TvList.parse(""))
    }

    @Test
    fun `nome vuoto rifiutato`() {
        assertThrows(IllegalArgumentException::class.java) { TvList.EMPTY.add("   ", "Samsung") }
    }
}
