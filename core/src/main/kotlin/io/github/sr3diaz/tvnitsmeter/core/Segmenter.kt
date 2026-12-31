package io.github.sr3diaz.tvnitsmeter.core

import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.ln

/**
 * Riconoscimento delle patch sulla traccia completa (sezione 7): frame accesi o spenti, preambolo letto dalle durate,
 * abbinamento in ordine dei primi N tratti accesi ai segmenti del manifest, durate entro ±10%. Nei video con lo sfondo
 * (ADR 0026) tra le patch non c'è nero: dopo il preambolo, al posto dei tratti accesi, gli intervalli tra due fronti.
 */
object Segmenter {
    /** [frames] sono gli indici della traccia della patch, senza l'ultimo (a cavallo dello spegnimento); vuoti se persa. */
    data class Patch(val segment: Manifest.Segment, val frames: IntRange, val reason: Reason)

    /** [reason] vale per tutta la cattura: OK, SINCRONIA_PERSA (preambolo non trovato) o VIDEO_NON_VALIDO. */
    data class Result(val sequence: Manifest.Sequence?, val reason: Reason, val patches: List<Patch>)

    /**
     * [allowed]: ID delle sequenze giuste per il pulsante premuto (Calibra: 1; Misura: 2 e 3). [onS]: soglia
     * "acceso" in DN/s, cioè [Thresholds.ON_NITS] convertiti con k o con la stima nominale; non entra mai nei nits.
     */
    fun segment(trace: List<FrameSummary>, manifest: Manifest, allowed: Set<Int>, onS: Double): Result {
        if (trace.size < 2) return Result(null, Reason.SINCRONIA_PERSA, emptyList())
        val t = trace.map { it.meta.timestampNs / 1e9 }
        val period = t.zipWithNext { a, b -> b - a }.sorted().let { it[it.size / 2] }
        // ogni frame, anche saturo o sotto la zona valida, conta come acceso sopra la soglia
        val tracts = mutableListOf<IntRange>()
        var start = -1
        for (i in trace.indices) {
            val on = trace[i].s > onS
            if (on && start < 0) start = i
            if (!on && start >= 0) {
                tracts += start until i
                start = -1
            }
        }
        if (start >= 0) tracts += start until trace.size
        // Bordo di un tratto a metà tra i centri delle esposizioni del frame spento e di quello acceso. Con la scala da
        // 143 ms gli intervalli vanno da 36 a 208 ms: il passo mediano accorciava un impulso fino a 0,2 s e l'impulso
        // d'inizio da 1 s finiva sotto 0,9 s (calibrazione M4 del 2026-12-14). Con frame regolari è la formula di prima.
        val mid = { i: Int -> t[i] + trace[i].meta.exposureNs / 2e9 }
        val duration = { r: IntRange ->
            val end = if (r.last + 1 < trace.size) (mid(r.last) + mid(r.last + 1)) / 2 else mid(r.last) + period / 2
            val begin = if (r.first > 0) (mid(r.first - 1) + mid(r.first)) / 2 else mid(r.first) - period / 2
            end - begin
        }

        val p = manifest.preamble
        val pulses = 1 + p.idBits + p.versionBits
        val bitLimit = (p.bit0S + p.bit1S) / 2
        // ADR 0018: l'inizio si riconosce dal gruppo dei 9 impulsi, non dalla sua durata (tra 0,8 e 1 s c'erano solo 18 ms
        // di margine con la scala da 143 ms); un gruppo spostato dà ID e versione sbagliati, quindi VIDEO_NON_VALIDO
        val startLimit = bitLimit
        val first = (0..tracts.size - pulses).firstOrNull { k ->
            val group = tracts.subList(k, k + pulses)
            duration(group[0]) > startLimit &&
                group.all { duration(it) < PULSE_MAX_S } &&
                group.zipWithNext().all { (a, b) -> t[b.first] - t[a.last] < PULSE_GAP_MAX_S }
        } ?: return Result(null, Reason.SINCRONIA_PERSA, emptyList())

        val bits = tracts.subList(first + 1, first + pulses).fold(0) { acc, r -> acc * 2 + if (duration(r) > bitLimit) 1 else 0 }
        val id = bits shr p.versionBits
        val version = bits and ((1 shl p.versionBits) - 1)
        val sequence = manifest.sequence(id, version)
        if (sequence == null || id !in allowed) return Result(manifest.sequence(id), Reason.VIDEO_NON_VALIDO, emptyList())

        // abbinamento in ordine (D2): un tratto mancante o in più fa uscire una durata dalla tolleranza, e da lì in poi
        // nessuna patch ha un numero
        val after = if (sequence.surround == null) tracts.drop(first + pulses).map { it to duration(it) } else {
            // dal secondo 1 dopo l'ultimo impulso: lo spegnimento del preambolo non è un fronte della sequenza
            edgeTracts(trace, t, t.getOrElse(tracts[first + pulses - 1].last + 1) { t.last() } + Thresholds.SETTLE_S)
        }
        var lost = false
        val patches = sequence.segments.mapIndexed { j, seg ->
            val found = after.getOrNull(j)
            if (found == null || !lasts(found.second, seg)) lost = true
            val tract = found?.first
            if (lost) Patch(seg, IntRange.EMPTY, Reason.SINCRONIA_PERSA) else Patch(seg, tract!!.first until tract.last, Reason.OK)
        }
        // tutte abbinate, ma forse dopo un salto all'indietro
        if (!lost && sequence.surround != null && repeatedTail(trace, sequence.segments, after)) {
            return Result(sequence, Reason.OK, patches.map { Patch(it.segment, IntRange.EMPTY, Reason.SINCRONIA_PERSA) })
        }
        return Result(sequence, Reason.OK, patches)
    }

    private fun lasts(seconds: Double, segment: Manifest.Segment) = abs(seconds / segment.durationS - 1) <= Thresholds.SYNC_TOL

    /**
     * Dopo l'ultima patch arrivano ancora la patch nera e l'ultimo bianco: il lettore è tornato indietro e ha ripetuto
     * delle coppie (ADR 0028). Le durate da sole non bastano: il bianco deve avere il livello dell'ultimo, senza un fronte
     * tra i due, o un menu del lettore dopo la fine farebbe perdere una cattura buona.
     */
    private fun repeatedTail(trace: List<FrameSummary>, segments: List<Manifest.Segment>, found: List<Pair<IntRange, Double>>): Boolean {
        val tail = found.drop(segments.size).take(2)
        if (tail.size < 2 || tail.zip(segments.takeLast(2)).any { (f, seg) -> !lasts(f.second, seg) }) return false
        val level = { r: IntRange -> r.map { trace[it] }.filter { it.valid }.map { it.s }.median() }
        val last = level(found[segments.size - 1].first) ?: return false
        val extra = level(tail[1].first) ?: return false
        return abs(extra / last - 1) < Thresholds.EDGE_MIN_CHANGE
    }

    /**
     * Intervalli tra due fronti consecutivi dal secondo [fromS] di [t], con la durata in secondi (ADR 0026, punto 3;
     * stessa regola di tools/v0/m5b_passo2.py). Frame utile: non saturo e da [Thresholds.EDGE_MIN_FRAC] del fondo scala.
     * Al tempo più lungo un frame sotto quel limite è buio di sicuro e vale il limite: senza, il nero prima e dopo la
     * sequenza non avrebbe frame utili e il primo e l'ultimo fronte non si vedrebbero.
     */
    private fun edgeTracts(trace: List<FrameSummary>, t: List<Double>, fromS: Double): List<Pair<IntRange, Double>> {
        val longest = ExposureLadder.stepsOf(trace).last()
        val dark = { f: FrameSummary -> f.fraction < Thresholds.EDGE_MIN_FRAC && f.meta.exposureNs == longest }
        val useful = trace.indices.filter { i ->
            val f = trace[i]
            t[i] >= fromS && !f.saturated && f.fraction <= Thresholds.VALID_HIGH && (f.fraction >= Thresholds.EDGE_MIN_FRAC || dark(f))
        }
        val level = useful.map { i ->
            val f = trace[i]
            ln(if (dark(f)) Thresholds.EDGE_MIN_FRAC * (f.meta.white - f.blackG) / (f.meta.exposureNs / 1e9) else f.s)
        }
        val n = Thresholds.EDGE_FRAMES
        val median = level.windowed(n) { it.sorted()[n / 2] }
        val changed = { before: Int, after: Int -> abs(exp(median[after] - median[before]) - 1) >= Thresholds.EDGE_MIN_CHANGE }
        // posizioni j in cui i 3 frame utili da j differiscono dai 3 prima
        val hits = (n until median.size).filter { changed(it - n, it) }
        // posizioni entro il secondo di assestamento l'una dall'altra sono un cambio solo: rampa lenta o scatto breve
        val groups = mutableListOf<IntRange>()
        for (j in hits) {
            val last = groups.lastOrNull()
            if (last != null && t[useful[j]] - t[useful[last.last]] <= Thresholds.SETTLE_S) groups[groups.size - 1] = last.first..j else groups += j..j
        }
        val edges = groups.filter { changed(it.first - n, it.last) }.map { g -> // uno scatto breve torna al livello di prima
            val before = median[g.first - n]
            val after = median[g.last]
            // il primo frame più vicino al livello di dopo; c'è sempre, perché la mediana di dopo è uno di questi
            val j = (g.first until g.last + n).first { abs(level[it] - after) < abs(level[it] - before) }
            // l'istante del fronte è a metà tra l'ultimo frame utile di prima e il primo di dopo: nel buio i frame utili
            // sono uno ogni 0,27 s e il solo primo frame di dopo allungherebbe sempre il bianco che precede
            useful[j] to (t[useful[j - 1]] + t[useful[j]]) / 2
        }
        return edges.zipWithNext { (i0, t0), (_, t1) -> (i0 until t.indexOfFirst { it >= t1 - Thresholds.EDGE_GUARD_S }) to t1 - t0 }
    }

    /** Soglia "acceso" in DN/s: [Thresholds.ON_NITS] con la k della sessione o con [ExposureLadder.nominalK]. */
    fun onS(k: Double) = Thresholds.ON_NITS / k

    /** Secondi dopo cui la cattura si ferma: durata del video, con ogni tratto arrotondato al frame come in gen.py, più 15 s. */
    fun captureLimitS(manifest: Manifest, sequence: Manifest.Sequence): Double {
        val p = manifest.preamble
        val frame = { s: Double -> Math.round(s * manifest.fps).toDouble() / manifest.fps }
        val value = (sequence.id shl p.versionBits) or sequence.version
        val bits = (0 until p.idBits + p.versionBits).sumOf { i ->
            frame(if ((value shr i) and 1 == 1) p.bit1S else p.bit0S) + frame(p.pauseS)
        }
        // con lo sfondo il nero c'è solo dopo l'ultima patch
        val gaps = if (sequence.surround == null) sequence.segments.size else 1
        val segments = sequence.segments.sumOf { frame(it.durationS) } + gaps * frame(manifest.gapS)
        return frame(manifest.leadS) + frame(p.startS) + frame(p.pauseS) + bits + frame(manifest.gapS) + segments +
            CAPTURE_TAIL_S
    }

    // Lettura del preambolo come nella v0 (analyze_dng.py): 9 impulsi di fila, ognuno più corto di 1,5 s e a meno di
    // 1 s dal precedente. Non sono soglie di misura: decidono solo dove inizia la sequenza.
    private const val PULSE_MAX_S = 1.5
    private const val PULSE_GAP_MAX_S = 1.0

    // La cattura si ferma da sola 15 s dopo la fine del video (sezione 7).
    private const val CAPTURE_TAIL_S = 15.0
}
