package io.github.sr3diaz.tvnitsmeter.core

import kotlin.math.abs

/** Disposizione del mosaico Bayer: la lettera all'indice (y % 2) * 2 + x % 2 è il canale di quella cella. */
enum class Cfa { RGGB, GRBG, GBRG, BGGR }

/**
 * Metadati di un frame, dal suo TotalCaptureResult. [black] è il nero per cella 2×2 (indice (y % 2) * 2 + x % 2):
 * SENSOR_DYNAMIC_BLACK_LEVEL se c'è ([dynamicBlack]), sennò SENSOR_BLACK_LEVEL_PATTERN (sezione 2).
 */
data class FrameMeta(
    val timestampNs: Long,
    val exposureNs: Long,
    val frameDurationNs: Long,
    val iso: Int,
    /** Fuoco e apertura: NaN se il telefono non li riporta (ADR 0038). */
    val focus: Float,
    val aperture: Float,
    val physicalId: String?,
    /** CONTROL_MODE = OFF nel risultato (sezione 6). */
    val controlModeOff: Boolean,
    val black: List<Double>,
    val dynamicBlack: Boolean,
    val white: Int,
) {
    init {
        require(black.size == 4) { "nero con ${black.size} valori invece di 4" }
        require(exposureNs > 0) { "tempo di esposizione $exposureNs ns" }
    }
}

/** Riassunto di un frame: medie grezze in DN (nero compreso, come nel CSV della v0), quadranti del verde, saturazione. */
data class FrameSummary(
    val meta: FrameMeta,
    val meanR: Double,
    val meanG1: Double,
    val meanG2: Double,
    val meanB: Double,
    val blackR: Double,
    val blackG: Double,
    val blackB: Double,
    val quads: List<Double>,
    val max: Int,
    val satFrac: Double,
    /** null sotto la zona valida (per esempio sul nero tra le patch): lì il profilo è solo rumore. */
    val banding: Double?,
) {
    /** Verde sopra il nero, in DN. */
    val green get() = (meanG1 + meanG2) / 2 - blackG

    /** S = (RAW_G − nero_G) / t, con t riportato dal telefono (sezione 2). */
    val s get() = green / (meta.exposureNs / 1e9)

    /** Frazione del fondo scala (bianco − nero). */
    val fraction get() = green / (meta.white - blackG)

    val saturated get() = satFrac > Thresholds.SAT_MAX_FRACTION

    /** Frame utilizzabile: nella zona valida e senza pixel saturi (sezioni 4 e 5). */
    val valid get() = !saturated && fraction in Thresholds.VALID_LOW..Thresholds.VALID_HIGH

    /** R/G e B/G sopra il nero, per lo spettro (sezione 3). */
    val rOverG get() = (meanR - blackR) / green
    val bOverG get() = (meanB - blackB) / green
}

object Frame {
    data class Zone(val left: Int, val top: Int, val width: Int, val height: Int)

    /** Zona di misura centrata, 20% × 50% del frame RAW, bordi sulla griglia 2×2 (sezione 4; stessa formula della v0). */
    fun zone(rawWidth: Int, rawHeight: Int): Zone {
        val w = rawWidth / 5 / 4 * 4
        val h = rawHeight / 2 / 4 * 4
        return Zone((rawWidth - w) / 4 * 2, (rawHeight - h) / 4 * 2, w, h)
    }

    /** Fondo scala del verde in DN: bianco − media del nero delle due celle verdi ([black] per cella 2×2, come in [FrameMeta]). */
    fun fullScale(black: List<Double>, white: Int, cfa: Cfa): Double =
        white - cfa.name.indices.filter { cfa.name[it] == 'G' }.map { black[it] }.average()

    /** Riduce i pixel della zona (riga per riga, [width] × [height], origine su una cella 2×2) a un [FrameSummary]. */
    fun reduce(pixels: ShortArray, width: Int, height: Int, cfa: Cfa, meta: FrameMeta): FrameSummary {
        // lati multipli di 4, come quelli di zone(): ogni quadrante ha lo stesso numero di verdi
        require(pixels.size == width * height && width % 4 == 0 && height % 4 == 0) { "zona $width × $height non valida" }
        // almeno il doppio dei gruppi di righe rispetto ai coefficienti, sennò il polinomio segue anche il banding
        require(height / Thresholds.ROW_BIN >= 2 * (Thresholds.SHADING_DEGREE + 1)) { "zona troppo bassa per il profilo per righe" }
        val greens = cfa.name.indices.filter { cfa.name[it] == 'G' }
        val satLimit = DoubleArray(4) { meta.black[it] + 0.8 * (meta.white - meta.black[it]) }
        val sum = LongArray(4)
        val quadSum = LongArray(4)
        val rowGreen = DoubleArray(height)
        var max = 0
        var saturated = 0
        for (y in 0 until height) {
            var rowSum = 0L
            for (x in 0 until width) {
                val v = pixels[y * width + x].toInt() and 0xFFFF
                val cell = (y % 2) * 2 + x % 2
                sum[cell] += v
                if (v > max) max = v
                if (v > satLimit[cell]) saturated++
                if (cfa.name[cell] == 'G') {
                    rowSum += v
                    quadSum[(if (y < height / 2) 0 else 2) + (if (x < width / 2) 0 else 1)] += v
                }
            }
            // in ogni riga Bayer metà dei pixel è verde; nero della cella verde di quella riga
            rowGreen[y] = rowSum / (width / 2.0) - meta.black[greens.first { it / 2 == y % 2 }]
        }
        val perCell = width * height / 4.0
        val mean = { ch: Char -> sum[cfa.name.indexOf(ch)] / perCell }
        val blackG = (meta.black[greens[0]] + meta.black[greens[1]]) / 2
        val green = (sum[greens[0]] + sum[greens[1]]) / (2 * perCell) - blackG
        val lit = green >= Thresholds.VALID_LOW * (meta.white - blackG)
        return FrameSummary(
            meta = meta,
            meanR = mean('R'),
            meanG1 = sum[greens[0]] / perCell,
            meanG2 = sum[greens[1]] / perCell,
            meanB = mean('B'),
            blackR = meta.black[cfa.name.indexOf('R')],
            blackG = blackG,
            blackB = meta.black[cfa.name.indexOf('B')],
            quads = quadSum.map { it / (perCell / 2) },
            max = max,
            satFrac = saturated / (width * height).toDouble(),
            banding = if (lit) banding(rowGreen) else null,
        )
    }

    /**
     * Banding = max − min del profilo per righe del verde, a gruppi di [Thresholds.ROW_BIN] righe, diviso per un
     * polinomio di grado [Thresholds.SHADING_DEGREE] che toglie l'ombreggiatura dell'obiettivo (sezione 4, ADR 0012).
     */
    private fun banding(rows: DoubleArray): Double {
        val bins = DoubleArray(rows.size / Thresholds.ROW_BIN) { b ->
            (0 until Thresholds.ROW_BIN).sumOf { rows[b * Thresholds.ROW_BIN + it] } / Thresholds.ROW_BIN
        }
        val x = DoubleArray(bins.size) { -1 + 2.0 * it / (bins.size - 1) }
        val c = polyfit(x, bins, Thresholds.SHADING_DEGREE)
        val r = DoubleArray(bins.size) { i -> bins[i] / c.foldRight(0.0) { ci, acc -> acc * x[i] + ci } - 1 }
        return r.max() - r.min()
    }

    /** Minimi quadrati: coefficienti dal grado 0 al grado [degree], con le equazioni normali e l'eliminazione di Gauss. */
    private fun polyfit(x: DoubleArray, y: DoubleArray, degree: Int): DoubleArray {
        val n = degree + 1
        val a = Array(n) { DoubleArray(n + 1) }
        for (k in x.indices) {
            val p = DoubleArray(2 * n - 1).also { it[0] = 1.0 }
            for (j in 1 until p.size) p[j] = p[j - 1] * x[k]
            for (i in 0 until n) {
                for (j in 0 until n) a[i][j] += p[i + j]
                a[i][n] += p[i] * y[k]
            }
        }
        for (col in 0 until n) {
            val pivot = (col until n).maxBy { abs(a[it][col]) }
            a[col] = a[pivot].also { a[pivot] = a[col] }
            for (row in 0 until n) {
                if (row == col) continue
                val f = a[row][col] / a[col][col]
                for (j in col..n) a[row][j] -= f * a[col][j]
            }
        }
        return DoubleArray(n) { a[it][n] / a[it][it] }
    }
}
