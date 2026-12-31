package io.github.sr3diaz.tvnitsmeter.core

import kotlin.math.roundToInt
import kotlin.random.Random

/**
 * Sensore finto (design, file 18): genera la zona di misura di un frame RAW Bayer con valori noti.
 * [level] dà il segnale sopra il nero in DN del pixel (x, y) di canale 'R', 'G' o 'B'; il sensore aggiunge il nero
 * della cella, rumore gaussiano con seme fisso, arrotonda e taglia al bianco come un sensore vero.
 */
class FakeSensor(
    val cfa: Cfa = Cfa.BGGR,
    val black: List<Double> = listOf(64.0, 64.0, 64.0, 64.0),
    val white: Int = 1023,
    val width: Int = 200,
    val height: Int = 400,
    seed: Int = 1,
) {
    private val random = Random(seed)

    fun pixels(noise: Double = 0.0, level: (x: Int, y: Int, channel: Char) -> Double): ShortArray =
        ShortArray(width * height) { i ->
            val x = i % width
            val y = i / width
            val cell = (y % 2) * 2 + x % 2
            val v = black[cell] + level(x, y, cfa.name[cell]) + noise * gaussian()
            v.roundToInt().coerceIn(0, white).toShort()
        }

    fun meta(exposureNs: Long = 10_000_000, timestampNs: Long = 0) = FrameMeta(
        timestampNs = timestampNs, exposureNs = exposureNs, frameDurationNs = 66_666_667, iso = 100,
        focus = 0f, aperture = 1.6f, physicalId = null, controlModeOff = true, black = black, dynamicBlack = true, white = white,
    )

    fun reduce(pixels: ShortArray, meta: FrameMeta = meta()) = Frame.reduce(pixels, width, height, cfa, meta)

    // Box–Muller
    private fun gaussian(): Double =
        kotlin.math.sqrt(-2 * kotlin.math.ln(1 - random.nextDouble())) * kotlin.math.cos(2 * Math.PI * random.nextDouble())
}
