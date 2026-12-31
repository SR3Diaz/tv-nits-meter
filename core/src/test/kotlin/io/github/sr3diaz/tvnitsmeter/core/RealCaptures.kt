package io.github.sr3diaz.tvnitsmeter.core

import java.io.File
import kotlin.math.abs
import kotlin.system.exitProcess

/**
 * core contro gli script su tutte le catture vere in out/ (fuori dal repository): prima
 * `python tools/v0/attesi_core.py out`, poi `gradlew :core:realCaptures`. Tolleranza 0,001 sulla gamma e 0,01% sui
 * rapporti (docs/validation/m5b.md, passo 3), scritta prima del confronto. Esce con un errore se un numero non coincide
 * o c'è da una parte sola; le catture che core rifiuta non hanno numeri da confrontare e si elencano ([differences]). Scrive anche il CSV dell'app di ogni cattura in build/real-captures: gli script lo rileggono
 * con `python tools/v0/attesi_core.py core/build/real-captures --uguale out/attesi-core.csv`.
 */
fun main(args: Array<String>) {
    val root = File(args[0])
    val expected = File(root, "attesi-core.csv").readLines().drop(1).map { it.split(",") }.groupBy({ it[0] }, { it[1] to it[2].toDouble() })
    var bad = 0
    var compared = 0
    val refusals = mutableListOf<String>()
    for ((name, rows) in expected) {
        val trace = V0Capture.read(File(root, "$name/frames.csv"))
        val outcome = V0Capture.outcome(trace)
        File("build/real-captures/$name").apply { mkdirs() }.resolve("frames.csv").writeText(outcome.csv)
        val got = numbers(outcome) + ("riempimento" to fill(trace))
        val want = rows.toMap()
        val reason = Csv.report(outcome.csv)!!.reason
        val refused = reason != Reason.OK
        if (refused) refusals += "$name: $reason, ${(want.keys - got.keys).size} numeri solo dello script"
        compared += (if (refused) got.keys else want.keys + got.keys).size
        for (line in differences(got, want, refused)) bad++.also { println("$name: $line") }
    }
    println("catture rifiutate da core, non contate come errori: ${refusals.size}")
    refusals.forEach { println("  $it") }
    println("prova dei tempi (ADR 0058) sui bianchi delle catture con la prima scala:")
    for (name in expected.keys) {
        val trace = V0Capture.read(File(root, "$name/frames.csv"))
        if (GammaScale.of(trace) != GammaScale.HZ_120) continue
        val outcomes = whites(trace).map { ScaleProbe.choose(it, null, 100) }
        println("$name: ${outcomes.groupingBy { it.scale?.key ?: it.reason }.eachCount()}, sfarfallio " +
            outcomes.mapNotNull { it.flicker?.number }.let { "%.2f-%.2f%%".format(it.minOrNull()?.times(100), it.maxOrNull()?.times(100)) })
    }
    println("tempi della misura successiva (ADR 0058, regola 10) sulle catture con la prima scala:")
    val scripted = expected.keys.map { it to File("build/real-captures/$it/frames.csv") }
    // le misure dell'app: con il loro nome, o copiate come frames.csv in una cartella che attesi_core.py salta
    val fromApp = root.walk().filter { it.extension == "csv" && (it.name.startsWith("gamma") || it.name == "frames.csv") }
        .map { it.relativeTo(root).invariantSeparatorsPath to it }.filter { it.first.removeSuffix("/frames.csv") !in expected }
    for ((name, file) in scripted + fromApp) {
        val r = Csv.report(file.readText())?.takeIf { it.gammaScale == GammaScale.HZ_120 } ?: continue
        val greys = r.readings.filter { it.role == "gammaGrey" }
        println("$name: ${r.reason}, ${greys.count { it.gamma != null }} grigi su ${greys.size}, " +
            "scartati ${greys.mapNotNull { g -> g.reason.takeIf { it != Reason.OK } }.groupingBy { it }.eachCount()}, poi ${ScaleProbe.retry(r)?.key ?: "invariati"}")
    }
    println("${expected.size} catture, $compared numeri confrontati, $bad diversi")
    if (refusals.size == expected.size || bad > 0) exitProcess(1) // vale anche senza catture
}

/** I numeri che non coincidono. In una cattura rifiutata da core ([refused]) quelli che ha solo lo script non contano. */
internal fun differences(got: Map<String, Double>, want: Map<String, Double>, refused: Boolean): List<String> =
    (if (refused) got.keys else want.keys + got.keys).mapNotNull { key ->
        val a = got[key]
        val b = want[key]
        val same = a != null && b != null && when {
            key.startsWith("gamma") || key == "media" -> abs(a - b) <= 0.001
            key.startsWith("scarto") || key.startsWith("assestamento") -> abs(a - b) <= 1e-4
            key.startsWith("quadrante") -> abs(a - b) <= 0.001
            // mediana sui frame da tutte e due le parti (ADR 0058): uguali entro 0,002 e dalla stessa parte del limite
            key == "riempimento" -> abs(a - b) <= 0.002 && (a <= Thresholds.FILL_MAX) == (b <= Thresholds.FILL_MAX)
            else -> abs(a / b - 1) <= 1e-4
        }
        if (same) null else "$key core $a, script $b"
    }

/** I frame di ogni bianco, come se il video fosse in pausa lì. */
private fun whites(trace: List<FrameSummary>): List<List<FrameSummary>> {
    val onS = Segmenter.onS(ExposureLadder.nominalK(trace[0].meta.white - trace[0].blackG, 1.6, 100))
    return Segmenter.segment(trace, FakeTrace.manifest, setOf(Gamma.VIDEO_ID), onS).patches
        .filter { it.segment.role == "gammaWhite" && it.reason == Reason.OK }.map { p -> p.frames.map { trace[it] } }
}

/** Scarto peggiore dei bianchi dallo schermo uniforme iniziale, con le funzioni che usa Gamma (nel CSV non c'è). */
private fun fill(trace: List<FrameSummary>): Double {
    val onS = Segmenter.onS(ExposureLadder.nominalK(trace[0].meta.white - trace[0].blackG, 1.6, 100))
    val patches = Segmenter.segment(trace, FakeTrace.manifest, setOf(Gamma.VIDEO_ID), onS).patches
    val shapes = patches.filter { it.segment.role in setOf("gammaSettle", "gammaWhite") }
        .map { Measurement.analyze(trace, it, Acceptance.sessionOf(100, trace[0].meta), 1).quadShape!! }
    return shapes.drop(1).maxOf { Measurement.fillSpread(it, shapes[0]) }
}

/** Gli stessi nomi di tools/v0/attesi_core.py, dal CSV come li legge l'app. */
private fun numbers(outcome: Capture.Outcome): Map<String, Double> = buildMap {
    val r = Csv.report(outcome.csv)!!
    r.gammaMean?.let { put("media", it.number) }
    Gamma.quadMeans(r.readings)?.forEachIndexed { i, q -> put("quadrante ${i + 1}", q.number) }
    for (x in r.readings) {
        if (x.role == "gammaBlack") x.ratioWhite?.let { put("nero/bianco", it.number) }
        if (x.role != "gammaGrey") continue
        x.ratioWhite?.let { put("rapporto ${x.code}", it.number) }
        x.gamma?.let { put("gamma ${x.code}", it.number) }
        x.settling?.let { put("assestamento ${x.code}", it.number) }
        for (ref in Reference.entries) Gap.of(x, ref)?.let {
            put("scarto ${ref.key} ${x.code}", it.gap.number)
            put("scarto ${ref.key} ${x.code} min", it.low.number)
            put("scarto ${ref.key} ${x.code} max", it.high.number)
        }
    }
}
