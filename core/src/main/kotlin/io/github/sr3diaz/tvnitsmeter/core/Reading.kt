package io.github.sr3diaz.tvnitsmeter.core

/** Regola O1: ogni numero mostrato porta se è MISURATO o STIMATO (sezione 9). */
enum class Kind { MISURATO, STIMATO }

data class Value(val number: Double, val kind: Kind)

/**
 * Risultato di una finestra: l'unico tipo che la UI può mostrare (regola O1). Rapporti, CV, banding e R/G, B/G sono
 * MISURATI; i nits sono STIMATI (rapporto × 203,7, se la TV mostra 203,7 nits correttamente in Film (Movie), ADR 0022).
 * Senza rapporti e nits quando [reason] non è OK; CV, banding, R/G e B/G restano, perché spiegano il motivo.
 * [warning]: SPETTRO_DIVERSO o null. [calibration]: quale calibrazione.
 * [code]: codice Y della patch nella curva PQ e nella gamma, null nelle finestre. [ratioWhite] e [gamma]: solo nella
 * gamma ([Gamma]), MISURATI, come [quadRatios], lo stesso rapporto in ognuno dei quattro quadranti (solo grigi), e
 * [settling], quanto cambia la luce dalla prima alla seconda metà della patch (solo grigi). Nella patch nera
 * [ratioWhite] è STIMATO e c'è anche con SEGNALE_BASSO (ADR 0027).
 */
data class Reading(
    val role: String,
    val windowPct: Int,
    val ratioPeak: Value?,
    val nitsPeak: Value?,
    val ratioSustained: Value?,
    val nitsSustained: Value?,
    val cv: Value?,
    val banding: Value?,
    val rOverG: Value?,
    val bOverG: Value?,
    val reason: Reason,
    val warning: String?,
    val calibration: String,
    val code: Int? = null,
    val ratioWhite: Value? = null,
    val gamma: Value? = null,
    val quadRatios: List<Value>? = null,
    val settling: Value? = null,
)

/** Motivi che tolgono il numero a una patch, nell'ordine di priorità della sezione 9: vale il primo. */
enum class Reason {
    INTERROTTA,
    CAMERA_ERRORE,
    CALIBRAZIONE_ASSENTE,
    VIDEO_NON_VALIDO,
    SINCRONIA_PERSA,
    PARAMETRI_CAMBIATI,
    NON_RIEMPITA,
    SATURO,
    SEGNALE_BASSO,
    POCHI_FRAME,
    NON_LINEARE,
    BANDING,
    FORMA_PQ,
    OK;

    companion object {
        fun first(reasons: Collection<Reason>): Reason = reasons.minOrNull() ?: OK
    }
}
