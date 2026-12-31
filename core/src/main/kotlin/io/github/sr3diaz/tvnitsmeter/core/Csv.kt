package io.github.sr3diaz.tvnitsmeter.core

/**
 * CSV di ogni calibrazione e misura (sezione 9): intestazione "# chiave=valore", blocco dei frame, blocco dei
 * risultati, separati da una riga "# block=…". UTF-8, punto decimale in ogni lingua: Double.toString non dipende dal
 * Locale. Un valore assente è un campo vuoto.
 */
object Csv {
    /** Si incrementa a mano quando cambia un calcolo di core che modifica S (sezione 8). */
    const val PIPELINE_VERSION = 1

    /**
     * Versione del formato del file: 1 in M3 e nelle prime build della M4, 2 dopo la revisione della M4 (design, sezione 9),
     * 3 dalla M5b con le colonne della gamma e della curva PQ (ADR 0025), 4 con la gamma senza calibrazione (ADR 0037),
     * 5 con la scala dei tempi della gamma (ADR 0058).
     */
    const val SCHEMA_VERSION = 5

    // la 2 ha le stesse colonne e le stesse chiavi delle altre, meno quelle nuove: si legge con i campi nuovi vuoti
    private val READABLE = setOf("2", "3", "4", "$SCHEMA_VERSION")

    // Chiavi e colonne che esistono solo con la calibrazione HDR: nella gamma senza calibrazione non si scrivono, nemmeno
    // vuote, così nel file non c'è niente in nits (ADR 0034 e 0037). gammaTarget: il riferimento ora si sceglie guardando
    // il risultato, e non fa parte della misura (ADR 0039)
    private val HDR_KEYS = setOf(
        "checklistConfirmed", "calibration", "calibrationReason", "s100", "s203", "s400", "ratio203over100", "ratio400over203", "stepRatioMedian",
        "rOverG", "bOverG", "anchorNits", "k", "c", "cReason", "crossChecks", "whiteTargetNits", "whiteNitsEst", "gammaTarget",
    )
    private val HDR_COLUMNS = setOf("ratio_peak", "nits_peak_est", "ratio_sustained", "nits_sustained_est", "warning")

    /**
     * Intestazione scelta dall'app. [sequence]: il video atteso (null nel controllo incrociato, che non ha video).
     * [failures] e [orphans]: catture fallite e frame persi della camera. [crossChecks]: quello di questa cattura (CUJ 4).
     * [origin]: telefono, fotocamera e manifest. [checklistConfirmed]: solo in calibrazione, l'unica cattura con la lista
     * di controllo; altrove null (campo vuoto). [gammaTarget] e [whiteTargetNits]: obiettivi scelti dalla persona, solo
     * nella gamma.
     */
    data class Info(
        val date: String,
        val tvId: String,
        val pictureMode: String,
        val sequence: Manifest.Sequence?,
        val calibrationLabel: String,
        val failures: Int = 0,
        val orphans: Int = 0,
        val crossChecks: List<CrossCheck> = emptyList(),
        val origin: Origin,
        val checklistConfirmed: Boolean? = null,
        val gammaTarget: Double? = null,
        val whiteTargetNits: Double? = null,
    ) {
        init {
            for (target in listOfNotNull(gammaTarget, whiteTargetNits)) require(target > 0 && target.isFinite()) { "obiettivo $target" }
            // un a capo scritto dalla persona aggiungerebbe righe all'intestazione
            val o = origin
            for (text in listOf(date, tvId, pictureMode, calibrationLabel, o.manufacturer, o.model, o.android, o.cameraId, o.manifestSha256)) require(text.none { it.isISOControl() }) { "carattere di controllo in \"$text\"" }
        }
    }

    /**
     * Da dove viene la cattura (design, sezione 9): marca, modello, versione di Android, ID della fotocamera e impronta
     * SHA-256 del manifest ([Manifest.sha256]). Niente fingerprint, numero di serie o account (regola del progetto).
     */
    data class Origin(val manufacturer: String, val model: String, val android: String, val cameraId: String, val manifestSha256: String)

    /** Una riga del blocco dei frame: il frame, la patch in cui cade ("" fuori) e il motivo di scarto (null = accettato). */
    data class Row(val frame: FrameSummary, val segment: String, val rejection: Acceptance.Rejection?)

    private val frameColumns = listOf(
        "timestamp_ns", "exposure_ns", "frame_duration_ns", "iso", "focus", "aperture", "physical_id", "black_g",
        "black_source", "white", "mean_r", "mean_g1", "mean_g2", "mean_b", "quad1", "quad2", "quad3", "quad4", "max",
        "sat_frac", "banding", "segment", "accepted", "reject_reason",
    )
    private val resultColumns = listOf(
        "window_pct", "ratio_peak", "nits_peak_est", "ratio_sustained", "nits_sustained_est", "cv", "banding",
        "r_over_g", "b_over_g", "reason", "warning", "code", "ratio_white", "gamma",
        "ratio_q1", "ratio_q2", "ratio_q3", "ratio_q4", "settling",
    )

    /** Righe del blocco dei frame dalla traccia, con la patch di ogni frame dalla segmentazione. */
    fun rows(trace: List<FrameSummary>, segmentation: Segmenter.Result, session: Acceptance.Session): List<Row> {
        val label = HashMap<Int, String>()
        for (p in segmentation.patches) for (i in p.frames) {
            // nella gamma e nella curva PQ le finestre sono tutte al 10%: le distingue il codice
            val byCode = p.segment.role == "pqStep" || segmentation.sequence?.id == Gamma.VIDEO_ID
            label[i] = p.segment.role + if (byCode) p.segment.code else p.segment.windowPct
        }
        return trace.mapIndexed { i, f -> Row(f, label[i] ?: "", Acceptance.check(session, f.meta)) }
    }

    /**
     * [reason]: esito di tutta la cattura (sezione 9). [calibration]: quella della sessione, null se non c'è.
     * [c] e [cReason] da [Measurement.Result]: null in calibrazione; nel video SDR c è null e cReason OK.
     * [gamma]: riassunto del video della gamma, le cui letture sono in [readings]; null negli altri video.
     */
    fun write(
        info: Info,
        reason: Reason,
        calibration: Calibration?,
        c: Value?,
        cReason: Reason?,
        warnings: List<String>,
        rows: List<Row>,
        readings: List<Reading>,
        gamma: Gamma.Result? = null,
    ): String {
        val header = listOf(
            "schemaVersion" to SCHEMA_VERSION, "pipelineVersion" to PIPELINE_VERSION, "date" to info.date,
            "manufacturer" to info.origin.manufacturer, "model" to info.origin.model, "android" to info.origin.android,
            "cameraId" to info.origin.cameraId, "tvId" to info.tvId,
            "pictureMode" to info.pictureMode, "video" to info.sequence?.let { "${it.id}.${it.version}" },
            "gammaScale" to if (info.sequence?.id == Gamma.VIDEO_ID) GammaScale.of(rows.map { it.frame })?.key else null,
            "manifestSha256" to info.origin.manifestSha256, "checklistConfirmed" to info.checklistConfirmed,
            "reason" to reason, "failures" to info.failures, "orphans" to info.orphans,
            "calibration" to info.calibrationLabel, "calibrationReason" to calibration?.reason,
            "s100" to calibration?.s100, "s203" to calibration?.s203, "s400" to calibration?.s400,
            "ratio203over100" to calibration?.ratio203over100, "ratio400over203" to calibration?.ratio400over203,
            "stepRatioMedian" to calibration?.stepRatioMedian, "rOverG" to calibration?.rOverG, "bOverG" to calibration?.bOverG,
            "anchorNits" to calibration?.anchorNits, "k" to calibration?.k, "c" to c?.number, "cReason" to cReason,
            "warnings" to warnings.joinToString(";"),
            "crossChecks" to info.crossChecks.joinToString(";") { x ->
                listOf(x.referenceNits, x.provenance, x.estimatedNits?.number, x.gap?.number, x.reason).joinToString("/") { it?.toString() ?: "" }
            },
            "gammaTarget" to info.gammaTarget, "whiteTargetNits" to info.whiteTargetNits,
            "gammaMean" to gamma?.mean?.number, "whiteNitsEst" to gamma?.whiteNits?.number, "whiteSpread" to gamma?.whiteSpread?.number,
        )
        val hdr = calibration != null || info.sequence?.id != Gamma.VIDEO_ID
        val kept = resultColumns.indices.filter { hdr || resultColumns[it] !in HDR_COLUMNS }
        return buildString {
            for ((k, v) in header) if (hdr || k !in HDR_KEYS) append("# $k=${v ?: ""}\n")
            append("# block=frames\n")
            append(frameColumns.joinToString(",")).append('\n')
            for (r in rows) {
                val f = r.frame
                val m = f.meta
                line(
                    m.timestampNs, m.exposureNs, m.frameDurationNs, m.iso, m.focus.takeUnless { it.isNaN() }, m.aperture.takeUnless { it.isNaN() }, m.physicalId, f.blackG,
                    if (m.dynamicBlack) "dynamic" else "static", m.white, f.meanR, f.meanG1, f.meanG2, f.meanB,
                    f.quads[0], f.quads[1], f.quads[2], f.quads[3], f.max, f.satFrac, f.banding, r.segment,
                    r.rejection == null, r.rejection,
                )
            }
            append("# block=results\n")
            append(kept.joinToString(",") { resultColumns[it] }).append('\n')
            for (x in readings) {
                val values = listOf<Any?>(
                    x.windowPct, x.ratioPeak?.number, x.nitsPeak?.number, x.ratioSustained?.number, x.nitsSustained?.number,
                    x.cv?.number, x.banding?.number, x.rOverG?.number, x.bOverG?.number, x.reason, x.warning,
                    x.code, x.ratioWhite?.number, x.gamma?.number, *Array(4) { x.quadRatios?.get(it)?.number }, x.settling?.number,
                )
                line(*kept.map { values[it] }.toTypedArray())
            }
        }
    }

    private fun StringBuilder.line(vararg values: Any?) {
        values.joinTo(this, ",") { it?.toString() ?: "" }
        append('\n')
    }

    /** Quanti di [texts] sono in un formato che non c'è in [READABLE]: non si leggono e non entrano nei confronti. */
    fun oldFormat(texts: List<String>): Int = texts.count { !comparable(header(it)) }

    /** Si leggono e si confrontano tra loro le versioni dalla 2 alla 5 (ADR 0025, 0037, 0058); per la 1 non c'è un lettore (ADR 0019). */
    fun comparable(header: Map<String, String>): Boolean = header["schemaVersion"] in READABLE

    /**
     * Scala dei tempi di un file della gamma; null negli altri video o se i tempi non sono di una scala conosciuta. I file
     * prima della versione 5 non hanno la chiave: l'app aveva solo [GammaScale.HZ_120].
     */
    fun gammaScale(header: Map<String, String>): GammaScale? = when {
        header["video"]?.substringBefore('.') != "${Gamma.VIDEO_ID}" -> null
        header["schemaVersion"] in setOf("2", "3", "4") -> GammaScale.HZ_120
        else -> GammaScale.entries.find { it.key == header["gammaScale"] }
    }

    /** Intestazione come chiave → valore (stringhe; vuoto se assente). */
    fun header(text: String): Map<String, String> =
        text.lineSequence().takeWhile { it != "# block=frames" }.filter { it.startsWith("# ") && '=' in it }
            .associate { it.drop(2).substringBefore('=') to it.substringAfter('=') }

    /**
     * Quello che la UI mostra di un CSV, già nei tipi della regola O1: rapporti, c e R/G MISURATI, nits e scarti
     * STIMATI. Un campo vuoto o illeggibile resta null, una riga illeggibile si salta: meglio nessun numero che uno dubbio.
     * Un CSV di un altro formato ([comparable]) non si legge: [report] dà null.
     */
    data class Report(
        val date: String?,
        val tvId: String?,
        val pictureMode: String?,
        /** 1 calibrazione, 2 misura HDR10, 3 misura SDR, 5–11 curva PQ, 12 gamma; null nel controllo incrociato. */
        val videoId: Int?,
        /** Versione del video: il 12 è 1 in HEVC e 2 in H.264 (ADR 0042). */
        val videoVersion: Int?,
        /** Scala dei tempi della gamma ([Csv.gammaScale]). */
        val gammaScale: GammaScale?,
        val calibrationLabel: String?,
        val reason: Reason?,
        val failures: Int?,
        val orphans: Int?,
        val ratio203over100: Value?,
        val ratio400over203: Value?,
        /** Nits esatti della patch a 203 della calibrazione, per "Perché questo numero?". */
        val anchorNits: Double?,
        val c: Value?,
        val cReason: Reason?,
        val warnings: List<String>,
        val readings: List<Reading>,
        val crossChecks: List<CrossCheck>,
        /** Obiettivi della persona e riassunto del video della gamma ([Gamma.Result]); null negli altri video. */
        val gammaTarget: Double?,
        val whiteTargetNits: Double?,
        val gammaMean: Value?,
        val whiteNits: Value?,
        val whiteSpread: Value?,
    )

    fun report(text: String): Report? {
        val h = header(text).takeIf(::comparable) ?: return null
        val num = { key: String -> h[key]?.toDoubleOrNull() }
        val measured = { key: String -> num(key)?.let { Value(it, Kind.MISURATO) } }
        val label = h["calibration"]
        val videoId = h["video"]?.substringBefore('.')?.toIntOrNull()
        // i rapporti di una calibrazione rifiutata restano nel CSV per la diagnosi, ma non si mostrano come buoni
        val accepted = reason(h["calibrationReason"]) == Reason.OK
        return Report(
            date = h["date"],
            tvId = h["tvId"],
            pictureMode = h["pictureMode"],
            videoId = videoId,
            videoVersion = h["video"]?.substringAfter('.', "")?.toIntOrNull(),
            gammaScale = gammaScale(h),
            calibrationLabel = label,
            reason = reason(h["reason"]),
            failures = h["failures"]?.toIntOrNull(),
            orphans = h["orphans"]?.toIntOrNull(),
            ratio203over100 = measured("ratio203over100")?.takeIf { accepted },
            ratio400over203 = measured("ratio400over203")?.takeIf { accepted },
            anchorNits = num("anchorNits"),
            c = measured("c"),
            cReason = reason(h["cReason"]),
            warnings = h["warnings"].orEmpty().split(";").filter { it.isNotEmpty() },
            readings = results(text).mapNotNull { r ->
                val v = { key: String, kind: Kind -> r[key]?.toDoubleOrNull()?.let { Value(it, kind) } }
                val code = r["code"]?.toIntOrNull()
                val role = role(videoId, code)
                Reading(
                    role = role,
                    windowPct = r["window_pct"]?.toIntOrNull() ?: return@mapNotNull null,
                    ratioPeak = v("ratio_peak", Kind.MISURATO),
                    nitsPeak = v("nits_peak_est", Kind.STIMATO),
                    ratioSustained = v("ratio_sustained", Kind.MISURATO),
                    nitsSustained = v("nits_sustained_est", Kind.STIMATO),
                    cv = v("cv", Kind.MISURATO),
                    banding = v("banding", Kind.MISURATO),
                    rOverG = v("r_over_g", Kind.MISURATO),
                    bOverG = v("b_over_g", Kind.MISURATO),
                    // un motivo illeggibile non diventa OK: la riga non si mostra
                    reason = reason(r["reason"]) ?: return@mapNotNull null,
                    warning = r["warning"]?.takeIf { it.isNotEmpty() },
                    calibration = label.orEmpty(),
                    code = code,
                    // la luce parassita della patch nera sta fuori dalla zona valida (ADR 0027)
                    ratioWhite = v("ratio_white", if (role == "gammaBlack") Kind.STIMATO else Kind.MISURATO),
                    gamma = v("gamma", Kind.MISURATO),
                    quadRatios = (1..4).mapNotNull { v("ratio_q$it", Kind.MISURATO) }.takeIf { it.size == 4 },
                    settling = v("settling", Kind.MISURATO),
                )
            },
            crossChecks = h["crossChecks"].orEmpty().split(";").mapNotNull(::crossCheck),
            gammaTarget = num("gammaTarget"),
            whiteTargetNits = num("whiteTargetNits"),
            gammaMean = measured("gammaMean"),
            whiteNits = num("whiteNitsEst")?.let { Value(it, Kind.STIMATO) },
            whiteSpread = measured("whiteSpread"),
        )
    }

    /** Ruolo di una riga dei risultati, dal video e dal codice della patch: nel CSV non c'è una colonna apposta. */
    private fun role(videoId: Int?, code: Int?): String = when {
        code == null -> "window"
        videoId != Gamma.VIDEO_ID -> "pqStep"
        code == Pq.PEAK_CODE -> "gammaWhite"
        code == Pq.BLACK_CODE -> "gammaBlack"
        else -> "gammaGrey"
    }

    /** Un controllo incrociato dell'intestazione ("nits/provenienza/nits stimati/scarto/motivo"); null se illeggibile. */
    private fun crossCheck(item: String): CrossCheck? {
        val f = item.split("/")
        if (f.size != 5) return null
        val nits = f[0].toDoubleOrNull()?.takeIf { it > 0 && it.isFinite() } ?: return null
        if (!f[1].matches(CrossCheck.PROVENANCE)) return null
        val reason = reason(f[4]) ?: return null
        return CrossCheck(
            nits, f[1], f[2].toDoubleOrNull()?.let { Value(it, Kind.STIMATO) }, f[3].toDoubleOrNull()?.let { Value(it, Kind.STIMATO) }, reason,
        )
    }

    private fun reason(name: String?): Reason? = Reason.entries.find { it.name == name }

    /** Blocco dei risultati come righe colonna → valore. */
    fun results(text: String): List<Map<String, String>> {
        val lines = text.lineSequence().dropWhile { it != "# block=results" }.drop(1).filter { it.isNotEmpty() }.toList()
        if (lines.isEmpty()) return emptyList()
        val names = lines[0].split(",")
        return lines.drop(1).map { line -> names.zip(line.split(",")).toMap() }
    }
}
