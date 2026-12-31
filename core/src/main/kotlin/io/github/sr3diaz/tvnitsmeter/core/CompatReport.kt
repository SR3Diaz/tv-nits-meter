package io.github.sr3diaz.tvnitsmeter.core

import java.net.URLEncoder

/**
 * Idoneità delle camere e segnalazione su GitHub (sezione 10). Il corpo contiene solo marca, modello, versione di
 * Android e dati delle camere: niente fingerprint, numero di serie o account (non sono nemmeno parametri qui).
 */
object CompatReport {
    const val REPO = "SR3Diaz/tv-nits-meter"

    /**
     * Caratteristiche di una camera posteriore, già lette dall'app. [cfa]: valore di
     * SENSOR_INFO_COLOR_FILTER_ARRANGEMENT (0–3 sono i mosaici Bayer, nell'ordine di [Cfa]; usato dalla v0 sul Find X9).
     * [capabilities]: nomi delle REQUEST_AVAILABLE_CAPABILITIES, per esempio "RAW" e "MANUAL_SENSOR".
     */
    data class Camera(
        val id: String,
        val hardwareLevel: String,
        val capabilities: Set<String>,
        val cfa: Int?,
        val exposureRangeNs: LongRange?,
        val isoRange: IntRange?,
        val rawSize: String?,
        val apertures: List<Float>,
        val dynamicBlack: Boolean,
        val dynamicWhite: Boolean,
        val rollingShutterSkew: Boolean,
    ) {
        val bayer: Cfa? get() = cfa?.let { Cfa.entries.getOrNull(it) }

        /** Cosa manca per misurare; vuoto se la camera è idonea. */
        val missing: List<String>
            get() = listOfNotNull(
                "RAW".takeIf { it !in capabilities },
                "MANUAL_SENSOR".takeIf { it !in capabilities },
                "mosaico Bayer".takeIf { bayer == null },
                "tempi da 8,3 a 133 ms".takeIf { exposureRangeNs == null || !ExposureLadder.coversGamma(exposureRangeNs) },
            )
    }

    /**
     * Camera da usare: tra le idonee, quella con l'apertura più grande (numero f più piccolo); a parità, una non logica,
     * che non può passare da sola a un altro obiettivo (sul Find X9 la 2, provata nella v0, invece della logica 0). null se nessuna.
     */
    fun choose(cameras: List<Camera>): Camera? =
        cameras.filter { it.missing.isEmpty() }
            .minWithOrNull(compareBy({ it.apertures.minOrNull() ?: Float.MAX_VALUE }, { "LOGICAL_MULTI_CAMERA" in it.capabilities }))

    /** Testo per chi legge e per la issue: in italiano, o in inglese per tutte le altre lingue. */
    fun body(manufacturer: String, model: String, androidVersion: String, cameras: List<Camera>, calibration: Reason?, italian: Boolean = true): String =
        buildString {
            val t = { it: String, en: String -> if (italian) it else en }
            append("${t("Telefono", "Phone")}: $manufacturer $model\nAndroid: $androidVersion\n")
            for (c in cameras) {
                append("\nCamera ${c.id}: ${t("livello", "level")} ${c.hardwareLevel}; ${t("capacità", "capabilities")} ${c.capabilities.sorted().joinToString(", ")}\n")
                append("  ${t("esposizione", "exposure")} ${c.exposureRangeNs ?: "?"} ns; ISO ${c.isoRange ?: "?"}; RAW ${c.rawSize ?: "?"}; ")
                append("${t("mosaico", "mosaic")} ${c.bayer ?: c.cfa ?: "?"}; ${t("aperture", "apertures")} ${c.apertures.joinToString(", ")}\n")
                // "annunciate": sul Find X9 il nero dinamico arriva nei risultati anche se non è annunciato (M1)
                append("  ${t("chiavi annunciate nei risultati: nero dinamico", "keys announced in the results: dynamic black")} ${c.dynamicBlack}; ")
                append("${t("bianco dinamico", "dynamic white")} ${c.dynamicWhite}; skew ${c.rollingShutterSkew}\n")
                val missing = c.missing.map { if (italian) it else MISSING_EN[it] ?: it }
                append("  ${t("manca", "missing")}: ${missing.ifEmpty { listOf(t("niente", "nothing")) }.joinToString(", ")}\n")
            }
            if (calibration != null) append("\n${t("Calibrazione", "Calibration")}: $calibration\n")
        }

    private val MISSING_EN = mapOf("mosaico Bayer" to "Bayer mosaic", "tempi da 8,3 a 133 ms" to "exposures from 8.3 to 133 ms")

    /** URL della issue; [clipboard] è il corpo da copiare quando l'URL completo supererebbe 6000 caratteri. */
    data class Issue(val url: String, val clipboard: String?)

    fun issue(title: String, body: String): Issue {
        val base = "https://github.com/$REPO/issues/new?title=${encode(title)}"
        val full = "$base&body=${encode(body)}"
        return if (full.length <= Thresholds.ISSUE_URL_MAX) Issue(full, null) else Issue(base, body)
    }

    // spazi come %20, non come "+": nella query di GitHub un "+" resterebbe un "+"
    private fun encode(s: String) = URLEncoder.encode(s, Charsets.UTF_8).replace("+", "%20")
}
