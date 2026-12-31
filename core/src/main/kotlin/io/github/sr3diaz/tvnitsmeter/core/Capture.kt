package io.github.sr3diaz.tvnitsmeter.core

/**
 * Esito di una cattura dell'app, dalla traccia al CSV (sezione 9): l'app passa i frame e il motivo per cui la cattura
 * si è fermata ([stop]: INTERROTTA, CAMERA_ERRORE o null se è finita da sola), core decide tutto il resto. Il CSV si
 * scrive sempre, anche per una cattura vuota, con il video del pulsante premuto (anche se ne è stato riprodotto un
 * altro: VIDEO_NON_VALIDO). INTERROTTA e CAMERA_ERRORE vengono prima di ogni altro motivo e tolgono
 * ogni numero: meglio nessun numero che uno dubbio.
 */
object Capture {
    /** [calibration]: quella ricavata (anche rifiutata, per il CSV); la sessione la tiene solo se [reason] è OK. */
    data class Outcome(val reason: Reason, val calibration: Calibration?, val crossCheck: CrossCheck?, val csv: String)

    /** Durata della cattura del controllo incrociato (CUJ 4). */
    const val CROSS_CHECK_S = 5.0

    /** Pulsante Calibra (sequenza 1). [kNominal]: stima nominale per la soglia "acceso" (sezione 7). */
    fun calibration(trace: List<FrameSummary>, stop: Reason?, manifest: Manifest, isoRequested: Int, kNominal: Double, info: Csv.Info): Outcome {
        val sequence = manifest.sequence(CALIBRATION_ID)!!
        if (trace.isEmpty()) {
            val reason = stop ?: Reason.SINCRONIA_PERSA
            return Outcome(reason, null, null, Csv.write(info.copy(sequence = sequence), reason, null, null, null, emptyList(), emptyList(), emptyList()))
        }
        val session = Acceptance.sessionOf(isoRequested, trace.first().meta)
        val segmentation = Segmenter.segment(trace, manifest, setOf(CALIBRATION_ID), Segmenter.onS(kNominal))
        // fermata: nessun numero nell'intestazione, i frame restano nel CSV per la diagnosi
        val calibration = Calibration.from(segmentation, trace, session).let {
            if (stop == null) it else it.copy(
                s100 = null, s203 = null, s400 = null, ratio203over100 = null, ratio400over203 = null, stepRatioMedian = null,
                rOverG = null, bOverG = null, k = null, quadShape = null, reason = stop,
            )
        }
        val csv = Csv.write(
            info.copy(sequence = sequence), calibration.reason, calibration, null, null, emptyList(),
            Csv.rows(trace, segmentation, session), emptyList(),
        )
        return Outcome(calibration.reason, calibration, null, csv)
    }

    /**
     * Pulsanti Misura, Gamma SDR e Curva PQ con il video [expected]; per la curva PQ vale uno qualunque dei video con i
     * gradini, e nel CSV va quello riconosciuto. [calibration]: quella della sessione, se c'è; senza, la
     * soglia "acceso" usa [kNominal] e la traccia resta nel CSV: solo Gamma SDR dà
     * numeri lo stesso (ADR 0036). [history]: i CSV salvati prima, per C_CAMBIATO.
     */
    fun measurement(
        trace: List<FrameSummary>,
        stop: Reason?,
        manifest: Manifest,
        expected: Manifest.Sequence,
        calibration: Calibration?,
        isoRequested: Int,
        kNominal: Double,
        info: Csv.Info,
        history: List<String>,
    ): Outcome {
        val cal = calibration?.takeIf { it.ok }
        if (trace.isEmpty()) {
            val reason = stop ?: if (cal == null && expected.id != Gamma.VIDEO_ID) Reason.CALIBRAZIONE_ASSENTE else Reason.SINCRONIA_PERSA
            return Outcome(reason, cal, null, Csv.write(info.copy(sequence = expected), reason, cal, null, null, emptyList(), emptyList(), emptyList()))
        }
        val session = cal?.session ?: Acceptance.sessionOf(isoRequested, trace.first().meta)
        val isPqCurve = { s: Manifest.Sequence -> s.segments.first().role == "pqStep" }
        val allowed = if (isPqCurve(expected)) manifest.sequences.filter(isPqCurve).map { it.id }.toSet() else setOf(expected.id)
        val segmentation = Segmenter.segment(trace, manifest, allowed, Segmenter.onS(cal?.k ?: kNominal))
        val sequence = segmentation.sequence?.takeIf { segmentation.reason == Reason.OK } ?: expected
        if (expected.id == Gamma.VIDEO_ID) {
            val gamma = if (stop != null) Gamma.Result(emptyList(), null, null, null, stop)
            else Gamma.measure(segmentation, trace, session, cal, info.calibrationLabel)
            val csv = Csv.write(
                info.copy(sequence = sequence), gamma.reason, cal, null, null, emptyList(),
                Csv.rows(trace, segmentation, session), gamma.readings, gamma,
            )
            return Outcome(gamma.reason, cal, null, csv)
        }
        val result = if (stop != null) {
            Measurement.Result(emptyList(), null, stop, stop)
        } else {
            Measurement.measure(segmentation, trace, cal, info.calibrationLabel)
        }
        val warnings = Measurement.cWarnings(result.c, history, info.tvId, info.pictureMode)
        val csv = Csv.write(
            info.copy(sequence = sequence), result.reason, cal, result.c, result.cReason, warnings,
            Csv.rows(trace, segmentation, session), result.readings,
        )
        return Outcome(result.reason, cal, null, csv)
    }

    /** Controllo con schermo di riferimento (CUJ 4): il CSV non ha video; lo scarto va tra i controlli della sessione. */
    fun crossCheck(
        trace: List<FrameSummary>,
        stop: Reason?,
        calibration: Calibration?,
        referenceNits: Double,
        provenance: String,
        isoRequested: Int,
        info: Csv.Info,
    ): Outcome {
        val cal = calibration?.takeIf { it.ok }
        val check = when {
            stop != null -> CrossCheck(referenceNits, provenance, null, null, stop)
            else -> Measurement.crossCheck(trace, cal, referenceNits, provenance)
        }
        val session = cal?.session ?: trace.firstOrNull()?.let { Acceptance.sessionOf(isoRequested, it.meta) }
        val rows = if (session == null) emptyList() else Csv.rows(trace, Segmenter.Result(null, Reason.OK, emptyList()), session)
        val csv = Csv.write(
            info.copy(sequence = null, crossChecks = listOf(check)), check.reason, cal, null, null, emptyList(), rows, emptyList(),
        )
        return Outcome(check.reason, cal, check, csv)
    }

    /**
     * Avviso durante la cattura: anche il gradino più corto della scala supera l'80% del fondo scala, quindi la patch
     * sarà SATURO. I gradini lunghi saturano per scelta sulle patch luminose e non contano.
     */
    fun saturating(f: FrameSummary, ladder: ExposureLadder.Ladder): Boolean =
        f.meta.exposureNs == ladder.exposureNs.min() && (f.saturated || f.fraction > Thresholds.VALID_HIGH)

    /**
     * Avviso durante la misura: la forma dei quadranti di un frame utilizzabile si allontana oltre [Thresholds.FILL_MAX]
     * da quella della patch a 203 della calibrazione (la stessa regola di NON_RIEMPITA, ADR 0013).
     */
    fun offCenter(f: FrameSummary, calibration: Calibration?): Boolean {
        val reference = calibration?.quadShape ?: return false
        return f.valid && Measurement.fillSpread(Measurement.quadShape(f), reference) > Thresholds.FILL_MAX
    }

    private const val CALIBRATION_ID = 1
}
