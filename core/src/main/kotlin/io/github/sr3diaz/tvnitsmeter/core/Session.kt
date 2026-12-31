package io.github.sr3diaz.tvnitsmeter.core

/**
 * La sessione (ADR 0010): la calibrazione vale finché il telefono non si sposta e non si salva. Sta solo in memoria:
 * se il sistema chiude l'app, si perde e la misura chiede di ricalibrare (CUJ 5). Scritta dal thread della camera a
 * fine cattura, letta dal thread principale: ogni campo è sostituito per intero, mai modificato.
 */
object Session {
    /** Calibrazione riuscita della sessione e la TV per cui vale; null dopo una calibrazione rifiutata. */
    @Volatile var calibration: Calibration? = null
        private set
    @Volatile var tvId: String? = null
        private set

    /** Etichetta della calibrazione nei CSV e nelle letture (regola O1): data e ora. */
    @Volatile var label: String = ""
        private set

    /** Esito dell'ultima calibrazione tentata, per la segnalazione (sezione 10). */
    @Volatile var lastCalibration: Reason? = null
        private set

    /** Una calibrazione nuova sostituisce la sessione: se è rifiutata, la sessione resta senza calibrazione (CUJ 1). */
    fun calibrated(tv: String, calibration: Calibration?, reason: Reason, label: String) {
        this.calibration = calibration?.takeIf { reason == Reason.OK && it.ok }
        this.tvId = tv
        this.label = label
        lastCalibration = reason
    }

    /**
     * Dopo il controllo con lo schermo di riferimento (CUJ 4), riuscito o no, la calibrazione non vale più: il telefono
     * è stato appoggiato su un altro schermo. Come per una calibrazione interrotta, per misurare si ricalibra (ADR 0019).
     */
    fun crossChecked() {
        calibration = null
    }

    /** Calibrazione da usare per [tv]: quella di un'altra TV non vale. */
    fun calibrationFor(tv: String?): Calibration? = calibration?.takeIf { tv != null && tv == tvId }
}
