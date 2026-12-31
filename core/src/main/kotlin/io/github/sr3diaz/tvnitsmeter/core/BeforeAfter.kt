package io.github.sr3diaz.tvnitsmeter.core

/**
 * Differenze tra due misure della gamma della stessa TV, solo sui grigi letti in tutte e due (ADR 0041). Dice cosa è
 * cambiato, mai se è meglio. Solo con la stessa versione del video, perché HEVC e H.264 danno un 90% diverso (ADR 0042),
 * e con la stessa scala di tempi (ADR 0058). Vale solo se il telefono non si è mosso tra le due: i numeri non lo possono dire.
 */
object BeforeAfter {
    /**
     * [light]: quanto è cambiata la luce del grigio rispetto al suo bianco, MISURATO (+0,02 = 2% più chiaro dopo);
     * [low] e [high]: il minimo e il massimo nei quattro quadranti, null se una delle due misure non li ha.
     */
    data class Row(val code: Int, val before: Value, val after: Value, val light: Value, val low: Value?, val high: Value?)

    /** [meanBefore] e [meanAfter]: gamma medie rifatte sui soli grigi di [rows], così si possono confrontare. */
    data class Result(val rows: List<Row>, val meanBefore: Value, val meanAfter: Value)

    private fun sameConditions(a: Csv.Report, b: Csv.Report) = a.videoId == b.videoId && a.videoVersion != null &&
        a.videoVersion == b.videoVersion && a.gammaScale != null && a.gammaScale == b.gammaScale

    /** Misure della gamma riuscite, della stessa TV, con lo stesso video e gli stessi tempi, fatte prima di [after], dalla più recente. */
    fun candidates(after: Csv.Report, all: List<Csv.Report>): List<Csv.Report> =
        all.filter { it.videoId == Gamma.VIDEO_ID && it.reason == Reason.OK && it.tvId == after.tvId && sameConditions(it, after) && it.date.orEmpty() < after.date.orEmpty() }
            .sortedByDescending { it.date }

    /** Una misura riuscita da cui la prossima, quella "dopo", prende i tempi senza rifare la prova (ADR 0058). */
    data class Earlier(val date: String, val pictureMode: String, val scale: GammaScale)

    /**
     * La prima misura della gamma riuscita della TV [tvId] tra i CSV [texts], dati dal più recente. Quelle che hanno perso
     * grigi per lo sfarfallio si saltano: i loro tempi non vanno riusati (ADR 0058, regola 10).
     */
    fun earlier(texts: Sequence<String>, tvId: String): Earlier? = texts
        .filter { text -> Csv.header(text).let { it["tvId"] == tvId && it["reason"] == Reason.OK.name } }
        .mapNotNull(Csv::report).filter { ScaleProbe.retry(it) == null }
        .firstNotNullOfOrNull { r -> r.gammaScale?.let { Earlier(r.date.orEmpty(), r.pictureMode.orEmpty(), it) } }

    /** null se il video o i tempi non sono gli stessi o se non c'è nemmeno un grigio letto in tutte e due. */
    fun of(before: Csv.Report, after: Csv.Report): Result? {
        if (!sameConditions(before, after)) return null
        val first = before.readings.filter { it.gamma != null }.associateBy { it.code }
        val pairs = after.readings.filter { it.gamma != null }.mapNotNull { b -> first[b.code]?.let { it to b } }
        if (pairs.isEmpty()) return null
        val rows = pairs.map { (a, b) ->
            val change = { x: Value, y: Value -> Value(y.number / x.number - 1, Kind.MISURATO) }
            val quads = a.quadRatios?.let { q -> b.quadRatios?.zip(q) { y, x -> change(x, y) } }
            Row(b.code!!, a.gamma!!, b.gamma!!, change(a.ratioWhite!!, b.ratioWhite!!), quads?.minBy { it.number }, quads?.maxBy { it.number })
        }
        return Result(rows, Gamma.meanOf(pairs.map { it.first })!!, Gamma.meanOf(pairs.map { it.second })!!)
    }
}
