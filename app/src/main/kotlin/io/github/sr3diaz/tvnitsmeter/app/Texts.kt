package io.github.sr3diaz.tvnitsmeter.app

import android.content.Context
import io.github.sr3diaz.tvnitsmeter.core.BeforeAfter
import io.github.sr3diaz.tvnitsmeter.core.GammaScale
import io.github.sr3diaz.tvnitsmeter.core.Kind
import io.github.sr3diaz.tvnitsmeter.core.Reason
import io.github.sr3diaz.tvnitsmeter.core.Value
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter
import java.time.format.DateTimeParseException
import java.time.format.FormatStyle

/** Testo di un motivo (sezione 9), con il nome del motivo tra parentesi per chi legge il CSV. */
fun Context.reasonText(r: Reason): String {
    val id = when (r) {
        Reason.INTERROTTA -> R.string.reason_interrotta
        Reason.CAMERA_ERRORE -> R.string.reason_camera_errore
        Reason.CALIBRAZIONE_ASSENTE -> R.string.reason_calibrazione_assente
        Reason.VIDEO_NON_VALIDO -> R.string.reason_video_non_valido
        Reason.SINCRONIA_PERSA -> R.string.reason_sincronia_persa
        Reason.PARAMETRI_CAMBIATI -> R.string.reason_parametri_cambiati
        Reason.NON_RIEMPITA -> R.string.reason_non_riempita
        Reason.SATURO -> R.string.reason_saturo
        Reason.SEGNALE_BASSO -> R.string.reason_segnale_basso
        Reason.POCHI_FRAME -> R.string.reason_pochi_frame
        Reason.NON_LINEARE -> R.string.reason_non_lineare
        Reason.BANDING -> R.string.reason_banding
        Reason.FORMA_PQ -> R.string.reason_forma_pq
        Reason.OK -> return getString(R.string.reason_ok)
    }
    return "${getString(id)} (${r.name})"
}

/** Esito di una cattura: "Esito: OK", oppure solo il motivo, senza un doppio "due punti" (passo 6b). */
fun Context.outcomeText(r: Reason?): String =
    if (r == null || r == Reason.OK) getString(R.string.outcome, r?.let { reasonText(it) } ?: "?") else reasonText(r)

/** "Cosa fare: …" per un motivo (passo 6b della M4); null per OK. */
fun Context.reasonAction(r: Reason): String? {
    val id = when (r) {
        Reason.INTERROTTA -> R.string.action_interrotta
        Reason.CAMERA_ERRORE -> R.string.action_camera_errore
        Reason.CALIBRAZIONE_ASSENTE -> R.string.action_calibrazione_assente
        Reason.VIDEO_NON_VALIDO -> R.string.action_video_non_valido
        Reason.SINCRONIA_PERSA -> R.string.action_sincronia_persa
        Reason.PARAMETRI_CAMBIATI -> R.string.action_parametri_cambiati
        Reason.NON_RIEMPITA -> R.string.action_non_riempita
        Reason.SATURO, Reason.SEGNALE_BASSO -> R.string.action_saturo_segnale_basso
        Reason.POCHI_FRAME -> R.string.action_pochi_frame
        Reason.NON_LINEARE -> R.string.action_non_lineare
        Reason.BANDING -> R.string.action_banding
        Reason.FORMA_PQ -> R.string.action_forma_pq
        Reason.OK -> return null
    }
    return getString(R.string.what_to_do, getString(id))
}

/**
 * Come [reasonAction], nella gamma: luminosità sbagliata vuol dire altro, senza calibrazione e senza lista di controllo.
 * [next]: i tempi che la misura successiva userà da sola dopo uno sfarfallio troppo forte, anche se ha tolto solo
 * qualche grigio a una misura riuscita (ScaleProbe.retry in core).
 */
fun Context.gammaAction(r: Reason, next: GammaScale? = null): String? = when (r) {
    Reason.SATURO -> getString(R.string.what_to_do, getString(R.string.action_gamma_saturo))
    Reason.SEGNALE_BASSO -> getString(R.string.what_to_do, getString(R.string.action_gamma_segnale_basso))
    Reason.SINCRONIA_PERSA -> getString(R.string.what_to_do, getString(R.string.action_gamma_sincronia_persa))
    Reason.VIDEO_NON_VALIDO -> getString(R.string.what_to_do, getString(R.string.action_gamma_video_non_valido))
    Reason.BANDING, Reason.OK -> (next?.let { getString(R.string.action_gamma_banding_retry, scaleText(it)) } ?: getString(R.string.action_gamma_banding).takeIf { r == Reason.BANDING })
        ?.let { getString(R.string.what_to_do, it) }
    else -> reasonAction(r)
}

/** Con i tempi [next] il prima / dopo con [earlier] non si può fare (ADR 0058); null se si può o se non c'è una misura di prima. */
fun Context.compareLost(earlier: BeforeAfter.Earlier?, next: GammaScale): String? = earlier?.takeIf { it.scale != next }
    ?.let { getString(R.string.compare_lost, shownDate(it.date), it.pictureMode) }

/** Data di un CSV nel formato del telefono, o com'è scritta nel file se non si legge. */
fun shownDate(date: String): String = try {
    LocalDateTime.parse(date).format(DateTimeFormatter.ofLocalizedDateTime(FormatStyle.MEDIUM, FormatStyle.SHORT))
} catch (_: DateTimeParseException) {
    date
}

/** Tempi di posa di una scala: "8,33 / 33,3 / 133 ms". */
fun Context.scaleText(s: GammaScale): String = getString(if (s == GammaScale.HZ_120) R.string.scale_120 else R.string.scale_100)

/** Un numero con la sua etichetta, sempre (regola O1): "4.902 (measured)", "998 (estimated)". */
fun Context.shown(v: Value, decimals: Int): String = "${number(v, decimals)} (${kind(v.kind)})"

/** Nits con unità ed etichetta: "985 nits (stimato)". */
fun Context.shownNits(v: Value): String = "${number(v, 0)} nits (${kind(v.kind)})"

/** Il solo numero, per le righe che dicono già se è misurato o stimato. */
fun number(v: Value, decimals: Int): String = "%.${decimals}f".format(v.number)

/** Uno scarto con il segno, senza etichetta: per la tabella, che la porta nell'intestazione. */
fun signedPercent(v: Value): String = "%+.1f%%".format(v.number * 100)

/** Una frazione come percentuale (con il segno se è uno scarto), con la sua etichetta. */
fun Context.shownPercent(v: Value, signed: Boolean): String =
    (if (signed) "%+.1f %% (%s)" else "%.1f %% (%s)").format(v.number * 100, kind(v.kind))

private fun Context.kind(k: Kind) = getString(if (k == Kind.MISURATO) R.string.kind_measured else R.string.kind_estimated)
