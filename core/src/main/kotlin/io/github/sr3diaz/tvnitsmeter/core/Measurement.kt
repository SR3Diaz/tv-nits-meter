package io.github.sr3diaz.tvnitsmeter.core

import kotlin.math.sqrt

/** Numeri di una patch e misura delle finestre (sezioni 2, 4, 5, 7 e 9). */
object Measurement {
    /**
     * Numeri di una patch, tutti MISURATI. [s]: media di S dei frame utilizzabili dei gradini pieni, dal secondo 1
     * (ADR 0012). [peak]: media più alta di 3 frame utilizzabili consecutivi dei gradini pieni nei primi 3 s.
     * [usableFirst3s]: frame utilizzabili nei primi 3 s, per POCHI_FRAME. [quadShape]: quadranti divisi per la loro
     * media, mediana sui frame (ADR 0013). [reason]: motivi comuni a calibrazione e misura. [usedFrames]: frame che
     * entrano in [s]; [a1ByPair]: [a1] per coppia di gradini vicini; [quadS]: [s] in ogni quadrante;
     * [settling]: quanto cambia la luce dalla prima alla seconda metà della patch. Tutti e quattro per la gamma.
     */
    data class PatchSignal(
        val s: Double?,
        val steps: List<Long>,
        val a1: Double?,
        val cv: Double?,
        val banding: Double?,
        val rOverG: Double?,
        val bOverG: Double?,
        val quadShape: List<Double>?,
        val peak: Double?,
        val usableFirst3s: Int,
        val reason: Reason,
        val usedFrames: Int = 0,
        val a1ByPair: Map<Pair<Long, Long>, Double> = emptyMap(),
        val quadS: List<Double>? = null,
        val settling: Double? = null,
    )

    /** [minSteps]: gradini validi per avere un numero, 2 ovunque tranne nella gamma (ADR 0024). */
    fun analyze(
        trace: List<FrameSummary>,
        patch: Segmenter.Patch,
        session: Acceptance.Session,
        minSteps: Int = Thresholds.MIN_VALID_STEPS,
    ): PatchSignal {
        val none = PatchSignal(null, emptyList(), null, null, null, null, null, null, null, 0, patch.reason)
        if (patch.reason != Reason.OK || patch.frames.isEmpty()) return none
        val frames = patch.frames.map { trace[it] }
        val accepted = frames.filter { Acceptance.check(session, it.meta) == null }.toSet()
        if (accepted.isEmpty()) return none.copy(reason = Reason.PARAMETRI_CAMBIATI)
        val ok = { f: FrameSummary -> f.valid && f in accepted }
        val t0 = frames.first().meta.timestampNs
        val settled = frames.filter { it.meta.timestampNs - t0 >= Thresholds.SETTLE_S * 1e9 }
        val first3s = frames.filter { it.meta.timestampNs - t0 < Thresholds.PEAK_WINDOW_S * 1e9 }

        // forma dei quadranti anche senza un numero: NON_RIEMPITA vale prima di SATURO (sezione 9)
        val quadShape = settled.filter(ok).map(::quadShape)
            .takeIf { it.isNotEmpty() }?.let { shapes -> List(4) { i -> shapes.map { it[i] }.median()!! } }
        val usableFirst3s = first3s.count(ok)
        val steps = Linearity.fullSteps(settled, ok)
        if (steps.size < minSteps) {
            // dal secondo 1, come i gradini: il lampo di accensione non deve far dire SATURO a una patch buia
            val saturated = settled.any { it in accepted && (it.saturated || it.fraction > Thresholds.VALID_HIGH) }
            val reason = if (saturated) Reason.SATURO else Reason.SEGNALE_BASSO
            return none.copy(reason = reason, steps = steps, quadShape = quadShape, usableFirst3s = usableFirst3s)
        }
        val used = settled.filter { ok(it) && it.meta.exposureNs in steps }
        val a1 = Linearity.a1(settled, ok)
        val cv = cv(settled, ok)
        val peakFrames = first3s.filter { ok(it) && it.meta.exposureNs in steps }
        val peak = peakFrames.map { it.s }.windowed(Thresholds.PEAK_FRAMES) { it.average() }.maxOrNull()
        val reasons = listOfNotNull(
            Reason.NON_LINEARE.takeIf { Linearity.nonLinear(a1) },
            Reason.BANDING.takeIf { cv != null && cv > Thresholds.CV_MAX },
        )
        return PatchSignal(
            s = used.map { it.s }.average(),
            steps = steps,
            a1 = a1,
            cv = cv,
            banding = used.mapNotNull { it.banding }.median(),
            rOverG = used.map { it.rOverG }.average(),
            bOverG = used.map { it.bOverG }.average(),
            quadShape = quadShape,
            peak = peak,
            usableFirst3s = usableFirst3s,
            reason = Reason.first(reasons),
            usedFrames = used.size,
            a1ByPair = Linearity.a1ByPair(settled, ok),
            quadS = List(4) { i -> used.map { (it.quads[i] - it.blackG) / (it.meta.exposureNs / 1e9) }.average() },
            settling = settling(used),
        )
    }

    /** Seconda metà contro prima metà del tempo coperto da [used], sugli stessi frame della media; null con una metà vuota. */
    private fun settling(used: List<FrameSummary>): Double? {
        val half = (used.first().meta.timestampNs + used.last().meta.timestampNs) / 2.0
        val (first, second) = used.partition { it.meta.timestampNs < half }
        return if (first.isEmpty() || second.isEmpty()) null else second.map { it.s }.average() / first.map { it.s }.average() - 1
    }

    /**
     * Esito di un video di misura: una lettura per finestra, l'indicatore c (solo HDR10) e il motivo per cui c manca
     * ([cReason]; OK nel video SDR, dove c non esiste).
     */
    data class Result(val readings: List<Reading>, val c: Value?, val cReason: Reason, val reason: Reason)

    /**
     * Misura delle finestre rispetto alla calibrazione della stessa sessione (ADR 0010). Rapporti MISURATI, nits
     * STIMATI = rapporto × 203,7. I frame si accettano con i parametri della calibrazione ([Calibration.session]):
     * ISO, fuoco, apertura o camera diversi danno PARAMETRI_CAMBIATI. [calibrationLabel] identifica la calibrazione
     * nella UI e nel CSV (regola O1).
     */
    fun measure(segmentation: Segmenter.Result, trace: List<FrameSummary>, calibration: Calibration?, calibrationLabel: String): Result {
        if (calibration == null || !calibration.ok || calibration.s203 == null) {
            return Result(emptyList(), null, Reason.CALIBRAZIONE_ASSENTE, Reason.CALIBRAZIONE_ASSENTE)
        }
        if (segmentation.reason != Reason.OK) return Result(emptyList(), null, segmentation.reason, segmentation.reason)
        var c: Value? = null
        var cReason = Reason.OK
        val readings = segmentation.patches.mapNotNull { patch ->
            val sig = analyze(trace, patch, calibration.session)
            val reason = windowReason(patch, sig, calibration)
            if (patch.segment.role != "midtoneCheck") return@mapNotNull reading(trace, patch, sig, reason, calibration, calibrationLabel)
            // c usa la media dal secondo 1, come S_203 (sezione 2), con gli stessi controlli di una finestra (ADR 0013)
            cReason = reason
            c = sig.s?.takeIf { reason == Reason.OK }?.let { Value(it / calibration.s203, Kind.MISURATO) }
            null
        }
        // basta una finestra riuscita; se non ce n'è nessuna la misura intera ha il motivo che viene prima
        val reason = if (readings.any { it.reason == Reason.OK }) Reason.OK else Reason.first(readings.map { it.reason })
        return Result(readings, c, cReason, reason)
    }

    private fun windowReason(patch: Segmenter.Patch, sig: PatchSignal, cal: Calibration): Reason {
        val fill = sig.quadShape?.let { shape -> cal.quadShape?.let { ref -> fillSpread(shape, ref) } }
        return Reason.first(
            listOfNotNull(
                sig.reason.takeIf { it != Reason.OK },
                Reason.NON_RIEMPITA.takeIf { fill != null && fill > Thresholds.FILL_MAX },
                Reason.POCHI_FRAME.takeIf { patch.reason == Reason.OK && sig.usableFirst3s < Thresholds.MIN_FRAMES_PEAK_WINDOW },
            ),
        )
    }

    private fun reading(
        trace: List<FrameSummary>,
        patch: Segmenter.Patch,
        sig: PatchSignal,
        reason: Reason,
        cal: Calibration,
        label: String,
    ): Reading {
        val s203 = cal.s203!!
        val ok = reason == Reason.OK
        val ratioPeak = sig.peak?.takeIf { ok }?.let { it / s203 }
        val ratioSustained = sig.takeIf { ok && patch.segment.sustained }?.let { sustained(trace, patch, cal.session) }?.let { it / s203 }
        return Reading(
            role = patch.segment.role,
            windowPct = patch.segment.windowPct,
            ratioPeak = ratioPeak?.let { Value(it, Kind.MISURATO) },
            nitsPeak = ratioPeak?.let { Value(it * cal.anchorNits, Kind.STIMATO) },
            ratioSustained = ratioSustained?.let { Value(it, Kind.MISURATO) },
            nitsSustained = ratioSustained?.let { Value(it * cal.anchorNits, Kind.STIMATO) },
            cv = sig.cv?.let { Value(it, Kind.MISURATO) },
            banding = sig.banding?.let { Value(it, Kind.MISURATO) },
            rOverG = sig.rOverG?.let { Value(it, Kind.MISURATO) },
            bOverG = sig.bOverG?.let { Value(it, Kind.MISURATO) },
            reason = reason,
            warning = if (ok) spectrumWarning(sig, cal) else null,
            calibration = label,
            code = patch.segment.code.takeIf { patch.segment.role == "pqStep" },
        )
    }

    /** Curva PQ: scarto dei nits STIMATI da quelli esatti del codice della patch. null senza un numero. */
    fun pqGap(step: Reading): Value? =
        if (step.nitsPeak == null || step.code == null) null else Value(step.nitsPeak.number / Pq.nits(step.code) - 1, Kind.STIMATO)

    /** Massimo della curva PQ: la patch più luminosa [max] e la più bassa del segnale che ci arriva entro il 2%, [reachedAt]. */
    data class PqTop(val max: Reading, val reachedAt: Reading)

    fun pqTop(steps: List<Reading>): PqTop? {
        val ok = steps.filter { it.reason == Reason.OK && it.nitsPeak != null && it.code != null }
        val max = ok.maxByOrNull { it.nitsPeak!!.number } ?: return null
        return PqTop(max, ok.filter { it.nitsPeak!!.number >= max.nitsPeak!!.number * (1 - PQ_TOP_MARGIN) }.minBy { it.code!! })
    }

    // Non è una soglia di misura: è solo un modo di nominare la patch, scritto nei risultati (design-m5b, sezione 5).
    private const val PQ_TOP_MARGIN = 0.02

    /** SPETTRO_DIVERSO se R/G o B/G si allontanano oltre il 5% da quelli della calibrazione (sezione 3): riguarda i nits. */
    fun spectrumWarning(sig: PatchSignal, cal: Calibration): String? =
        "SPETTRO_DIVERSO".takeIf {
            listOf(sig.rOverG to cal.rOverG, sig.bOverG to cal.bOverG).any { (x, ref) ->
                x != null && ref != null && kotlin.math.abs(x / ref - 1) > Thresholds.SPECTRUM_TOL
            }
        }

    /**
     * Sustained: media dei frame utilizzabili dei gradini pieni negli ultimi 5 s della patch (sezione 7). I gradini
     * pieni si contano dentro quei 5 s (ADR 0012, S1): con l'ABL un gradino può uscire dalla zona valida solo alla
     * fine. Con meno di 2 gradini pieni lì, niente sustained: il picco della finestra resta.
     */
    private fun sustained(trace: List<FrameSummary>, patch: Segmenter.Patch, session: Acceptance.Session): Double? {
        val frames = patch.frames.map { trace[it] }
        val end = frames.last().meta.timestampNs
        val last = frames.filter { end - it.meta.timestampNs <= Thresholds.SUSTAINED_LAST_S * 1e9 }
        val ok = { f: FrameSummary -> f.valid && Acceptance.check(session, f.meta) == null }
        val steps = Linearity.fullSteps(last, ok)
        if (steps.size < Thresholds.MIN_VALID_STEPS) return null
        return last.filter { ok(it) && it.meta.exposureNs in steps }.map { it.s }.average()
    }

    /** Quadranti del verde sopra il nero divisi per la loro media (ADR 0013). */
    fun quadShape(f: FrameSummary): List<Double> = f.quads.map { it - f.blackG }.let { q -> q.map { it / q.average() } }

    /** Scarto massimo tra la forma dei quadranti di una patch e quella della patch a 203 della sessione (ADR 0013). */
    fun fillSpread(shape: List<Double>, reference: List<Double>): Double =
        shape.zip(reference).maxOf { (q, r) -> kotlin.math.abs(q / r - 1) }

    /** C_CAMBIATO: c spostato oltre il 5% dalla prima misura nella stessa modalità (sezione 2). */
    fun cChanged(c: Double, firstInMode: Double): Boolean = kotlin.math.abs(c / firstInMode - 1) > Thresholds.C_CHANGE_MAX

    /** ID dei video di misura delle finestre: solo loro entrano in C_CAMBIATO e nella dispersione (ADR 0025, punto 9). */
    val WINDOW_VIDEOS = setOf("2", "3")

    /**
     * Avvisi di tutta la misura (sezione 9): C_CAMBIATO se [c] si sposta oltre il 5% dalla prima misura con c, per data,
     * riuscita della stessa TV e della stessa modalità tra i CSV di [history] in un formato leggibile (sezione 2). Senza c o senza storia,
     * nessun avviso.
     */
    fun cWarnings(c: Value?, history: List<String>, tvId: String, pictureMode: String): List<String> {
        c ?: return emptyList()
        val first = history.map(Csv::header)
            .filter {
                Csv.comparable(it) && it["video"]?.substringBefore('.') in WINDOW_VIDEOS && it["tvId"] == tvId && it["pictureMode"] == pictureMode && it["reason"] == Reason.OK.name &&
                    it["c"]?.toDoubleOrNull() != null && !it["date"].isNullOrEmpty()
            }
            .minByOrNull { it.getValue("date") } ?: return emptyList()
        return if (cChanged(c.number, first.getValue("c").toDouble())) listOf("C_CAMBIATO") else emptyList()
    }

    /** Scarto del controllo incrociato (CUJ 4): nits STIMATI dall'app rispetto a quelli dello schermo di riferimento. */
    fun crossCheckGap(estimatedNits: Double, referenceNits: Double): Value = Value(estimatedNits / referenceNits - 1, Kind.STIMATO)

    /**
     * Controllo incrociato (CUJ 4): [trace] di uno schermo bianco uniforme catturato con la scala della misura. S come
     * per una patch (dal secondo 1, gradini pieni, linearità, sfarfallio), nits STIMATI = k · S, poi lo scarto dai
     * [referenceNits] dichiarati. Non cambia nessun numero misurato.
     */
    fun crossCheck(trace: List<FrameSummary>, calibration: Calibration?, referenceNits: Double, provenance: String): CrossCheck {
        val none = { reason: Reason -> CrossCheck(referenceNits, provenance, null, null, reason) }
        if (calibration?.k == null || !calibration.ok) return none(Reason.CALIBRAZIONE_ASSENTE)
        if (trace.isEmpty()) return none(Reason.POCHI_FRAME)
        val duration = (trace.last().meta.timestampNs - trace.first().meta.timestampNs) / 1e9
        val whole = Segmenter.Patch(Manifest.Segment("crossCheck", 0, referenceNits, 100, duration, false), trace.indices, Reason.OK)
        val sig = analyze(trace, whole, calibration.session)
        if (sig.reason != Reason.OK || sig.s == null) return none(if (sig.reason != Reason.OK) sig.reason else Reason.POCHI_FRAME)
        val nits = calibration.k * sig.s
        return CrossCheck(referenceNits, provenance, Value(nits, Kind.STIMATO), crossCheckGap(nits, referenceNits), Reason.OK)
    }

    /**
     * CV: deviazione standard delle differenze relative tra frame utilizzabili consecutivi dello stesso gradino,
     * divisa per √2 come nella v0 (la differenza di due frame indipendenti ha √2 volte la loro dispersione; il 3%
     * è stato provato con questa forma). Il calo lento dell'ABL si annulla. null con meno di 2 differenze.
     */
    private fun cv(frames: List<FrameSummary>, ok: (FrameSummary) -> Boolean): Double? {
        val diffs = frames.groupBy { it.meta.exposureNs }.values.flatMap { step ->
            step.zipWithNext().filter { (a, b) -> ok(a) && ok(b) }.map { (a, b) -> b.s / a.s - 1 }
        }
        if (diffs.size < 2) return null
        val mean = diffs.average()
        return sqrt(diffs.sumOf { (it - mean) * (it - mean) } / diffs.size) / sqrt(2.0)
    }
}

/**
 * Controllo con uno schermo di riferimento (CUJ 4): [referenceNits] e [provenance] dichiarati dalla persona
 * (instrument, factoryReport o datasheet), nits e scarto STIMATI (includono la differenza di spettro), oppure il motivo.
 */
data class CrossCheck(
    val referenceNits: Double,
    val provenance: String,
    val estimatedNits: Value?,
    val gap: Value?,
    val reason: Reason,
) {
    init {
        require(referenceNits > 0 && referenceNits.isFinite()) { "nits di riferimento $referenceNits" }
        // finisce in un campo del CSV separato da "/" e ";"
        require(provenance.matches(PROVENANCE)) { "provenienza $provenance" }
    }

    companion object {
        val PROVENANCE = Regex("[A-Za-z]+")

        private val NITS = Regex("""\d+([.,]\d+)?""")
        private val THOUSANDS = Regex("""[.,]\d{3}$""")

        /**
         * Nits scritti dalla persona, con la virgola o il punto decimale. null se illeggibili, non positivi o ambigui:
         * tre cifre dopo il separatore ("1.000", "1,000") possono essere mille, e lette come 1 darebbero uno scarto assurdo.
         */
        fun parseNits(text: String): Double? {
            val t = text.trim()
            if (!t.matches(NITS) || THOUSANDS.containsMatchIn(t)) return null
            return t.replace(',', '.').toDouble().takeIf { it > 0 && it.isFinite() }
        }
    }
}
