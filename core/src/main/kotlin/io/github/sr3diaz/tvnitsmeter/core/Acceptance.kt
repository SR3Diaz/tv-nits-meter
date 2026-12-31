package io.github.sr3diaz.tvnitsmeter.core

/**
 * Accettazione dei frame (sezione 6): un frame entra nel calcolo solo se il suo risultato riporta i parametri della
 * sessione. Il boost di sensibilità post-RAW non conta: non agisce sulle uscite RAW_SENSOR.
 */
object Acceptance {
    /** Parametri fissati all'inizio: ISO minimo, fuoco, apertura e camera fisica attiva (null se la camera non è logica). Fuoco e apertura sono NaN
     * se il telefono non li riporta: Camera2 li dà per facoltativi (ADR 0038). */
    data class Session(val iso: Int, val focus: Float, val aperture: Float, val physicalId: String?)

    /** Motivo di scarto scritto nella traccia (colonna reject_reason). */
    enum class Rejection { ISO, CONTROLLO_AUTOMATICO, FUOCO, APERTURA, CAMERA_FISICA }

    /**
     * Sessione di una cattura, come nella v0: l'ISO chiesto (il minimo), e fuoco, apertura e camera fisica come li
     * riporta il primo frame, perché il telefono può arrotondare i valori chiesti.
     */
    fun sessionOf(isoRequested: Int, first: FrameMeta) = Session(isoRequested, first.focus, first.aperture, first.physicalId)

    fun check(session: Session, meta: FrameMeta): Rejection? = when {
        meta.iso != session.iso -> Rejection.ISO
        !meta.controlModeOff -> Rejection.CONTROLLO_AUTOMATICO
        !same(meta.focus, session.focus) -> Rejection.FUOCO
        !same(meta.aperture, session.aperture) -> Rejection.APERTURA
        meta.physicalId != session.physicalId -> Rejection.CAMERA_FISICA
        else -> null
    }

    /** Un valore che manca sia qui sia nella sessione è uguale; se manca da una parte sola è cambiato. */
    private fun same(a: Float, b: Float) = a == b || a.isNaN() && b.isNaN()
}
