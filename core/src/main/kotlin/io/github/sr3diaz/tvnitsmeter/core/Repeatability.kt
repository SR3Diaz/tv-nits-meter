package io.github.sr3diaz.tvnitsmeter.core

/**
 * Ripetibilità (G4, sezione 9): dalle intestazioni e dai risultati dei CSV della stessa TV, della stessa modalità e
 * dello stesso video di misura ([videoId] 2 o 3: i rapporti SDR e HDR10 non si mescolano), con almeno 3 misure riuscite
 * in sessioni diverse (calibrazioni diverse, ADR 0010), la dispersione del rapporto di picco di ogni finestra:
 * (max − min) / media, come per la ripetibilità della v0. MISURATA. Nessun archivio in più. Calibrazioni, controlli
 * incrociati, catture fallite, curva PQ, gamma e CSV di un formato vecchio non contano.
 */
object Repeatability {
    fun dispersion(csvTexts: List<String>, tvId: String, pictureMode: String, videoId: Int): Map<Int, Value> {
        // le 12 patch al 10% della curva PQ non sono ripetizioni della finestra al 10%
        if ("$videoId" !in Measurement.WINDOW_VIDEOS) return emptyMap()
        val runs = csvTexts.map { Csv.header(it) to Csv.results(it) }
            .filter { (h, results) ->
                Csv.comparable(h) && h["tvId"] == tvId && h["pictureMode"] == pictureMode && h["video"]?.substringBefore('.') == "$videoId" &&
                    h["reason"] == Reason.OK.name && results.isNotEmpty()
            }
            // una misura per sessione: con più misure nella stessa sessione vale l'ultima
            .associateBy { (h, _) -> h["calibration"] }.values
        if (runs.size < Thresholds.MIN_REPEATS) return emptyMap()
        val ratios = runs.flatMap { (_, results) ->
            // una riga illeggibile si salta, come in Csv.report: il calcolo gira nella schermata dei risultati
            results.mapNotNull { r ->
                val pct = r["window_pct"]?.toIntOrNull() ?: return@mapNotNull null
                r["ratio_peak"]?.toDoubleOrNull()?.let { pct to it }
            }
        }.groupBy({ it.first }, { it.second })
        return ratios.filterValues { it.size >= Thresholds.MIN_REPEATS }
            .mapValues { (_, v) -> Value((v.max() - v.min()) / v.average(), Kind.MISURATO) }
    }
}
