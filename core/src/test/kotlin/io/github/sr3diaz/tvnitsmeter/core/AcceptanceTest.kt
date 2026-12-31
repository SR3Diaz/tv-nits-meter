package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Test

class AcceptanceTest {
    private val meta = FakeSensor().meta()
    private val session = Acceptance.Session(iso = 100, focus = 0f, aperture = 1.6f, physicalId = null)

    @Test
    fun `frame con i parametri della sessione accettato`() {
        assertNull(Acceptance.check(session, meta))
    }

    @Test
    fun `un motivo per ogni parametro cambiato (sezione 6)`() {
        assertEquals(Acceptance.Rejection.ISO, Acceptance.check(session, meta.copy(iso = 101)))
        assertEquals(Acceptance.Rejection.CONTROLLO_AUTOMATICO, Acceptance.check(session, meta.copy(controlModeOff = false)))
        assertEquals(Acceptance.Rejection.FUOCO, Acceptance.check(session, meta.copy(focus = 0.1f)))
        assertEquals(Acceptance.Rejection.APERTURA, Acceptance.check(session, meta.copy(aperture = 2.2f)))
        assertEquals(Acceptance.Rejection.CAMERA_FISICA, Acceptance.check(session, meta.copy(physicalId = "3")))
        // camera logica: la fisica attiva deve restare la stessa
        assertEquals(Acceptance.Rejection.CAMERA_FISICA, Acceptance.check(session.copy(physicalId = "2"), meta.copy(physicalId = "3")))
        assertNull(Acceptance.check(session.copy(physicalId = "2"), meta.copy(physicalId = "2")))
    }

    @Test
    fun `fuoco o apertura mai riportati - accettati, riportati solo a volte - scartati (ADR 0038)`() {
        val s = Acceptance.sessionOf(100, meta.copy(focus = Float.NaN, aperture = Float.NaN))
        assertNull(Acceptance.check(s, meta.copy(focus = Float.NaN, aperture = Float.NaN)))
        assertEquals(Acceptance.Rejection.FUOCO, Acceptance.check(s, meta.copy(aperture = Float.NaN)))
        assertEquals(Acceptance.Rejection.APERTURA, Acceptance.check(s, meta.copy(focus = Float.NaN)))
        assertEquals(Acceptance.Rejection.FUOCO, Acceptance.check(session, meta.copy(focus = Float.NaN)))
        assertEquals(Acceptance.Rejection.APERTURA, Acceptance.check(session, meta.copy(aperture = Float.NaN)))
    }

    @Test
    fun `sessione - ISO chiesto, fuoco apertura e camera fisica riportati dal primo frame, come nella v0`() {
        // il fuoco chiesto (10,0 diottrie) torna arrotondato dal telefono: confrontare col valore chiesto scarterebbe tutto
        val first = meta.copy(iso = 100, focus = 9.99f, aperture = 1.6f, physicalId = "2")
        val s = Acceptance.sessionOf(isoRequested = 100, first = first)
        assertEquals(Acceptance.Session(iso = 100, focus = 9.99f, aperture = 1.6f, physicalId = "2"), s)
        assertNull(Acceptance.check(s, first))
        // un primo frame con un ISO diverso da quello chiesto non sposta la sessione: quel frame si scarta
        assertEquals(Acceptance.Rejection.ISO, Acceptance.check(Acceptance.sessionOf(100, first.copy(iso = 200)), first.copy(iso = 200)))
    }
}
