package io.github.sr3diaz.tvnitsmeter.core

import kotlin.math.abs

/**
 * Calibrazione della sessione dal blocco 100/203/400 del video di calibrazione (sezione 2, ADR 0010): vale solo finché
 * il telefono non si sposta, non si salva per essere riusata. I suoi numeri vanno nell'intestazione dei CSV.
 * Rapporti, R/G, B/G e S sono MISURATI; [k] serve solo a convertire in nits STIMATI.
 */
data class Calibration(
    val s100: Double?,
    val s203: Double?,
    val s400: Double?,
    val ratio203over100: Double?,
    val ratio400over203: Double?,
    /** A1 della patch a 203. */
    val stepRatioMedian: Double?,
    val rOverG: Double?,
    val bOverG: Double?,
    /** Nits esatti del codice della patch a 203 (203,7). */
    val anchorNits: Double,
    /** Nits per (DN/s): anchorNits / S_203. */
    val k: Double?,
    /** Forma dei quadranti della patch a 203, riferimento del riempimento (ADR 0013). */
    val quadShape: List<Double>?,
    /** Motivo per ruolo (shape100, anchor203, shape400). */
    val patchReasons: Map<String, Reason>,
    val reason: Reason,
    /** Parametri della camera della calibrazione: la misura della stessa sessione accetta solo questi (sezione 6). */
    val session: Acceptance.Session,
) {
    val ok get() = reason == Reason.OK

    companion object {
        /** [segmentation] della cattura del video di calibrazione (sequenza 1), con il pulsante Calibra. */
        fun from(segmentation: Segmenter.Result, trace: List<FrameSummary>, session: Acceptance.Session): Calibration {
            val roles = segmentation.patches.associate { it.segment.role to (it to Measurement.analyze(trace, it, session)) }
            val signal = { role: String -> roles[role]?.second }
            val nits = { role: String -> roles[role]?.first?.segment?.nits }
            val anchorNits = nits("anchor203") ?: Pq.nits(573)
            val s = listOf("shape100", "anchor203", "shape400").map { signal(it)?.s }
            val r1 = if (s[0] != null && s[1] != null) s[1]!! / s[0]!! else null
            val r2 = if (s[1] != null && s[2] != null) s[2]!! / s[1]!! else null
            val patchReasons = roles.mapValues { it.value.second.reason }

            // FORMA_PQ: rapporti fuori dal 5% di 203,7/99,9 = 2,039 e 401,5/203,7 = 1,971 (nits esatti del manifest)
            val shapeOff = r1 != null && r2 != null &&
                (abs(r1 / (anchorNits / nits("shape100")!!) - 1) > Thresholds.PQ_RATIO_TOL ||
                    abs(r2 / (nits("shape400")!! / anchorNits) - 1) > Thresholds.PQ_RATIO_TOL)
            val reason = when {
                segmentation.reason != Reason.OK -> segmentation.reason
                patchReasons.size < 3 -> Reason.SINCRONIA_PERSA
                else -> Reason.first(patchReasons.values.filter { it != Reason.OK } + listOfNotNull(Reason.FORMA_PQ.takeIf { shapeOff }))
            }
            val anchor = signal("anchor203")
            return Calibration(
                s100 = s[0], s203 = s[1], s400 = s[2],
                ratio203over100 = r1, ratio400over203 = r2,
                stepRatioMedian = anchor?.a1,
                rOverG = anchor?.rOverG, bOverG = anchor?.bOverG,
                anchorNits = anchorNits,
                k = s[1]?.let { anchorNits / it },
                quadShape = anchor?.quadShape,
                patchReasons = patchReasons,
                reason = reason,
                session = session,
            )
        }
    }
}
