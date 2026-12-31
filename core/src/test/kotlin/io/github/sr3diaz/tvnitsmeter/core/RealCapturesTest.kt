package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Test

/** Che cosa conta come errore nel confronto con gli script ([differences]): le catture vere non sono nel repository. */
class RealCapturesTest {
    private val script = mapOf("media" to 2.2, "gamma 128" to 2.21)

    @Test
    fun `un numero diverso e un errore, anche in una cattura rifiutata`() {
        val core = script + ("gamma 128" to 2.25)
        for (refused in listOf(false, true)) assertEquals(listOf("gamma 128 core 2.25, script 2.21"), differences(core, script, refused))
    }

    @Test
    fun `un numero solo dello script e un errore, tranne nelle catture che core rifiuta`() {
        assertEquals(2, differences(emptyMap(), script, refused = false).size)
        assertEquals(emptyList<String>(), differences(emptyMap(), script, refused = true))
    }

    @Test
    fun `un numero solo di core e sempre un errore`() {
        for (refused in listOf(false, true)) assertEquals(listOf("media core 2.2, script null"), differences(script, script - "media", refused))
    }

    @Test
    fun `numeri uguali entro la tolleranza - nessun errore`() {
        assertEquals(emptyList<String>(), differences(script + ("media" to 2.2005), script, refused = false))
    }
}
