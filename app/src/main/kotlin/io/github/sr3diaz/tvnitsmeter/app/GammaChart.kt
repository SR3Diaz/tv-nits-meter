package io.github.sr3diaz.tvnitsmeter.app

import android.content.Context
import android.graphics.Canvas
import android.graphics.DashPathEffect
import android.graphics.Paint
import android.util.AttributeSet
import android.util.TypedValue
import android.view.View
import io.github.sr3diaz.tvnitsmeter.core.Gap
import kotlin.math.abs
import kotlin.math.ceil
import kotlin.math.max

/**
 * Scarto di luce di ogni grigio dal riferimento (la linea a zero), con l'intervallo dei quattro quadranti come barretta.
 * Disegna solo: i numeri vengono da [Gap] e stanno anche nella tabella sotto, che è quella letta da TalkBack.
 */
class GammaChart(context: Context, attrs: AttributeSet?) : View(context, attrs) {
    private var points: List<Pair<Int, Gap>> = emptyList()
    private var reference = ""

    private fun dp(x: Float) = x * resources.displayMetrics.density
    private fun paint(color: Int, width: Float = 0f) = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        this.color = context.getColor(color)
        strokeWidth = dp(width)
        strokeCap = Paint.Cap.ROUND
        textSize = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, 12f, resources.displayMetrics)
    }

    private val grid = paint(R.color.surface, 1f)
    private val zero = paint(R.color.text_secondary, 1.5f).apply {
        strokeCap = Paint.Cap.BUTT
        pathEffect = DashPathEffect(floatArrayOf(dp(6f), dp(4f)), 0f)
    }
    private val label = paint(R.color.text_secondary)
    private val mark = paint(R.color.chart_mark, 2f)
    private val ring = paint(R.color.background)

    /** [points]: grigio in percento e il suo scarto. */
    fun show(points: List<Pair<Int, Gap>>, reference: String) {
        this.points = points
        this.reference = reference
        invalidate()
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        // almeno ±10%: con una scala più stretta uno scarto minimo sembrerebbe grande
        val most = points.maxOfOrNull { (_, g) -> max(abs(g.low.number), abs(g.high.number)) } ?: return
        val step = if (most <= 0.2) 10 else if (most <= 0.4) 20 else 50
        val top = max(1, ceil(most * 100 / step).toInt()) * step
        val line = label.fontSpacing
        val left = label.measureText("+$top%") + dp(8f)
        val x0 = left + dp(16f)
        val x1 = width - max(dp(16f), label.measureText("90%") / 2)
        val y = { percent: Double -> (line + (top - percent) / (2 * top) * (height - 3 * line)).toFloat() }
        val x = { grey: Int -> x0 + (grey - 20) / 70f * (x1 - x0) }

        for (tick in -top..top step step) {
            if (tick != 0) canvas.drawLine(left, y(tick.toDouble()), width.toFloat(), y(tick.toDouble()), grid)
            canvas.drawText(if (tick == 0) "0" else "%+d%%".format(tick), 0f, y(tick.toDouble()) + label.textSize / 3, label)
        }
        canvas.drawLine(left, y(0.0), width.toFloat(), y(0.0), zero)
        label.textAlign = Paint.Align.RIGHT
        canvas.drawText(reference, width.toFloat(), line * 0.75f, label)
        label.textAlign = Paint.Align.CENTER
        // col testo grande le percentuali si toccherebbero: se ne scrive una ogni [every], contando dal 90%
        val every = ceil(label.measureText("90% ") / (x(30) - x(20))).toInt()
        for ((grey, gap) in points) {
            canvas.drawLine(x(grey), y(gap.low.number * 100), x(grey), y(gap.high.number * 100), mark)
            canvas.drawCircle(x(grey), y(gap.gap.number * 100), dp(6f), ring)
            canvas.drawCircle(x(grey), y(gap.gap.number * 100), dp(4f), mark)
            if ((90 - grey) / 10 % every == 0) canvas.drawText("$grey%", x(grey), height - line / 3, label)
        }
        label.textAlign = Paint.Align.LEFT
    }
}
