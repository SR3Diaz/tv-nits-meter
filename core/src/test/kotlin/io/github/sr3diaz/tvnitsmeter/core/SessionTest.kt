package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertNotNull
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Test

class SessionTest {
    private val cal = Calibration(1.0, 2.0, 4.0, 2.0, 2.0, 0.0, 0.5, 0.4, 203.703, 101.85, null, emptyMap(), Reason.OK,
        Acceptance.Session(100, 0f, 1.6f, null))

    @Test
    fun `calibrazione della sessione solo per la sua TV, nessuna dopo un rifiuto`() {
        Session.calibrated("tv-1", cal, Reason.OK, "a")
        assertNotNull(Session.calibrationFor("tv-1"))
        assertNull(Session.calibrationFor("tv-2"))
        Session.calibrated("tv-1", cal, Reason.INTERROTTA, "b")
        assertNull(Session.calibrationFor("tv-1"))
    }

    @Test
    fun `dopo il controllo con lo schermo di riferimento la calibrazione si cancella - il telefono si è spostato`() {
        Session.calibrated("tv-1", cal, Reason.OK, "a")
        Session.crossChecked()
        assertNull(Session.calibrationFor("tv-1"))
        // l'ultima calibrazione resta riuscita: la schermata principale dice "calibra", non "rifiutata"
        assertEquals(Reason.OK, Session.lastCalibration)
    }
}
