package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Test

class ReadingTest {
    @Test
    fun `senza motivi la patch è OK`() {
        assertEquals(Reason.OK, Reason.first(emptyList()))
    }

    @Test
    fun `vale il primo motivo nell'ordine della sezione 9`() {
        // ordine scritto a mano dal design, indipendente dall'enum
        val design = listOf(
            "INTERROTTA", "CAMERA_ERRORE", "CALIBRAZIONE_ASSENTE", "VIDEO_NON_VALIDO", "SINCRONIA_PERSA",
            "PARAMETRI_CAMBIATI", "NON_RIEMPITA", "SATURO", "SEGNALE_BASSO", "POCHI_FRAME", "NON_LINEARE", "BANDING",
            "FORMA_PQ",
        )
        assertEquals(design + "OK", Reason.entries.map { it.name })
        assertEquals(Reason.SATURO, Reason.first(listOf(Reason.FORMA_PQ, Reason.BANDING, Reason.SATURO, Reason.POCHI_FRAME)))
        assertEquals(Reason.SINCRONIA_PERSA, Reason.first(listOf(Reason.NON_RIEMPITA, Reason.SINCRONIA_PERSA)))
    }
}
