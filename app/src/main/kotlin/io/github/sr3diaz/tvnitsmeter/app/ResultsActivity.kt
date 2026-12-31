package io.github.sr3diaz.tvnitsmeter.app

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.os.Bundle
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.RadioButton
import android.widget.RadioGroup
import android.widget.TextView
import android.widget.Toast
import io.github.sr3diaz.tvnitsmeter.core.BeforeAfter
import io.github.sr3diaz.tvnitsmeter.core.Csv
import io.github.sr3diaz.tvnitsmeter.core.Gamma
import io.github.sr3diaz.tvnitsmeter.core.Gap
import io.github.sr3diaz.tvnitsmeter.core.Reading
import io.github.sr3diaz.tvnitsmeter.core.Reason
import io.github.sr3diaz.tvnitsmeter.core.ScaleProbe
import io.github.sr3diaz.tvnitsmeter.core.Reference
import io.github.sr3diaz.tvnitsmeter.core.Repeatability
import io.github.sr3diaz.tvnitsmeter.core.Verdict
import java.io.IOException
import kotlin.math.abs

/**
 * Risultati di una cattura (design, file 24), letti dal suo CSV con [Csv.report]: ogni numero arriva già come
 * [io.github.sr3diaz.tvnitsmeter.core.Value] con l'etichetta MISURATO o STIMATO (regola O1). Avvisi della misura in
 * cima, letture con il loro motivo, "Perché questo numero?", dispersione tra sessioni (G4) ed export del CSV con il
 * selettore di file di sistema, senza permessi di archiviazione.
 */
class ResultsActivity : Activity() {
    private lateinit var name: String
    private var text: String? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_results)
        applySystemBarInsets(findViewById(R.id.root))
        name = intent.getStringExtra(EXTRA_FILE) ?: return finish()
        val store = Store(filesDir)
        val csv = store.readCsv(name)
        text = csv
        val title = findViewById<TextView>(R.id.title)
        val export = findViewById<Button>(R.id.export)
        if (csv == null) {
            title.setText(R.string.file_unreadable)
            export.isEnabled = false
            return
        }
        export.setOnClickListener {
            val pick = Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("text/csv")
                .putExtra(Intent.EXTRA_TITLE, name)
            startActivityForResult(pick, REQUEST_EXPORT)
        }
        val r = Csv.report(csv) ?: run {
            // un CSV di un formato vecchio non si legge, ma si può ancora esportare
            title.setText(R.string.old_format)
            return
        }
        title.text = when (r.videoId) {
            VIDEO_CALIBRATION -> getString(R.string.results_calibration)
            Gamma.VIDEO_ID -> getString(R.string.gamma_title, r.pictureMode.orEmpty())
            RunActivity.VIDEO_HDR10, RunActivity.VIDEO_SDR ->
                getString(R.string.results_measurement, if (r.videoId == RunActivity.VIDEO_SDR) "SDR" else "HDR10", r.pictureMode.orEmpty())
            else -> getString(R.string.results_cross_check)
        }

        if (r.videoId == Gamma.VIDEO_ID) return showGamma(r)

        // ogni "Cosa fare" una volta sola per motivo, anche se più finestre hanno lo stesso
        val explained = mutableSetOf<Reason>()
        val action = { reason: Reason -> reasonAction(reason)?.takeIf { explained.add(reason) } }

        // riassunto grande in cima: il picco più alto tra le finestre riuscite, oppure l'esito
        val best = r.readings.filter { it.reason == Reason.OK && it.nitsPeak != null }.maxByOrNull { it.nitsPeak!!.number }
        findViewById<TextView>(R.id.headline).text = when {
            best != null -> getString(R.string.headline_peak, shownNits(best.nitsPeak!!), best.windowPct)
            r.reason == Reason.OK -> getString(R.string.headline_ok)
            else -> getString(R.string.headline_failed)
        }

        if ("C_CAMBIATO" in r.warnings) {
            findViewById<TextView>(R.id.warnings).apply {
                setText(R.string.warning_c_changed)
                visibility = View.VISIBLE
            }
        }

        val summary = mutableListOf(outcomeText(r.reason))
        r.reason?.let(action)?.let { summary += it }
        if (r.videoId == VIDEO_CALIBRATION) {
            r.ratio203over100?.let { summary += getString(R.string.ratio_203_100, shown(it, 3)) }
            r.ratio400over203?.let { summary += getString(R.string.ratio_400_203, shown(it, 3)) }
        }
        if (r.videoId == RunActivity.VIDEO_HDR10) {
            val c = r.c
            val cReason = r.cReason
            // la spiegazione lunga di c sta in "Perché questo numero?"
            if (c != null) summary += "\n" + getString(R.string.c_value, shown(c, 3)) + "\n" + getString(R.string.c_explain)
            else if (cReason != null && cReason != Reason.OK) {
                summary += "\n" + getString(R.string.c_missing, reasonText(cReason))
                action(cReason)?.let { summary += it }
            }
        }
        // il controllo di questa cattura: dopo un controllo la sessione non ha più calibrazione (ADR 0019)
        if (r.videoId == null) r.crossChecks.lastOrNull()?.let { x ->
            val sources = resources.getStringArray(R.array.provenance_keys).toList()
            val source = resources.getStringArray(R.array.provenance_names).getOrNull(sources.indexOf(x.provenance)) ?: x.provenance
            val app = x.estimatedNits?.let { shownNits(it) } ?: "—" // il motivo è già nell'esito
            val gap = x.gap?.let { shownPercent(it, signed = true) } ?: "—"
            summary += getString(R.string.cross_result, "%.0f".format(x.referenceNits), source, app, gap)
            action(x.reason)?.let { summary += it }
        }
        findViewById<TextView>(R.id.summary).text = summary.joinToString("\n")

        // un blocco per finestra, con il titolo letto da TalkBack come intestazione
        val readings = findViewById<LinearLayout>(R.id.readings)
        var spectrumExplained = false
        for (x in r.readings) {
            readings.addView(block(getString(R.string.window, x.windowPct), heading = true))
            val lines = mutableListOf<String>()
            if (x.reason != Reason.OK) lines += reasonText(x.reason)
            val ratioPeak = x.ratioPeak
            val nitsPeak = x.nitsPeak
            if (ratioPeak != null && nitsPeak != null) lines += getString(R.string.peak, shownNits(nitsPeak), shown(ratioPeak, 3))
            val ratioSustained = x.ratioSustained
            val nitsSustained = x.nitsSustained
            if (ratioSustained != null && nitsSustained != null) lines += getString(R.string.sustained, shownNits(nitsSustained), shown(ratioSustained, 3))
            if (x.warning == "SPETTRO_DIVERSO") {
                lines += getString(R.string.warning_spectrum)
                if (!spectrumExplained) lines += getString(R.string.spectrum_explain).also { spectrumExplained = true }
            }
            action(x.reason)?.let { lines += it }
            if (lines.isNotEmpty()) readings.addView(block(lines.joinToString("\n"), heading = false))
        }
        val videoId = r.videoId
        val tvId = r.tvId
        val mode = r.pictureMode
        if (videoId != null && videoId != VIDEO_CALIBRATION && tvId != null && mode != null) {
            // legge tutti i CSV salvati: fuori dal thread principale
            Thread {
                val all = store.allCsv()
                val dispersion = Repeatability.dispersion(all, tvId, mode, videoId).toSortedMap()
                    .map { (pct, d) -> getString(R.string.dispersion, pct, shownPercent(d, signed = false)) }
                // i file vecchi non si scartano in silenzio: si dice quanti restano fuori dai confronti
                val old = Csv.oldFormat(all).takeIf { it > 0 }?.let { getString(R.string.old_format_files, it) }
                val lines = dispersion + listOfNotNull(old)
                if (lines.isNotEmpty()) runOnUiThread { readings.addView(block(lines.joinToString("\n"), heading = false, top = 24)) }
            }.start()
        }

        r.anchorNits?.takeIf { r.readings.isNotEmpty() }?.let { anchor ->
            val anchorText = "%.1f".format(anchor)
            val example = r.readings.firstOrNull { it.ratioPeak != null && it.nitsPeak != null }
            val why = getString(R.string.why_text, anchorText) +
                (example?.let { "\n\n" + getString(R.string.why_example, number(it.ratioPeak!!, 3), anchorText, number(it.nitsPeak!!, 0)) } ?: "") +
                (r.c?.let { "\n\n" + getString(R.string.c_detail) } ?: "")
            val whyText = findViewById<TextView>(R.id.why_text).apply { text = why }
            findViewById<Button>(R.id.why).apply {
                visibility = View.VISIBLE
                setOnClickListener { whyText.visibility = if (whyText.visibility == View.VISIBLE) View.GONE else View.VISIBLE }
            }
        }

        findViewById<TextView>(R.id.footer).text =
            getString(R.string.frames_info, r.failures ?: 0, r.orphans ?: 0, r.calibrationLabel.orEmpty(), name)
    }

    /** Gamma SDR (ADR 0036 e 0039): niente nits. Media, grafico e tabella degli scarti dal riferimento scelto, nero / bianco. */
    private fun showGamma(r: Csv.Report) {
        val greys = r.readings.filter { it.role == "gammaGrey" }
        val read = greys.count { it.gamma != null }
        findViewById<TextView>(R.id.headline).text = r.gammaMean?.let { getString(R.string.gamma_mean, shown(it, 2)) } ?: getString(R.string.headline_failed)
        val next = ScaleProbe.retry(r)
        val partial = r.reason == Reason.OK && read < greys.size
        findViewById<TextView>(R.id.summary).text = listOfNotNull(
            if (partial) resources.getQuantityString(R.plurals.read_partial, read, read, greys.size)
            else if (r.reason == Reason.OK) getString(R.string.read_ok) else outcomeText(r.reason),
            r.reason?.let { gammaAction(it, next) },
            getString(R.string.gamma_greys, read, greys.size).takeIf { read > 0 && !partial },
            getString(R.string.gamma_some_greys).takeIf { read in 1..<greys.size },
            r.gammaScale?.let { getString(R.string.scale_used, scaleText(it)) },
        ).joinToString("\n")
        findViewById<TextView>(R.id.footer).text = getString(R.string.frames_info_gamma, r.failures ?: 0, r.orphans ?: 0, name)
        if (next != null) Thread {
            val lost = compareLost(BeforeAfter.earlier(Store(filesDir).gammaCsv(), r.tvId.orEmpty()), next)
            runOnUiThread { if (lost != null && !isDestroyed) findViewById<TextView>(R.id.summary).append("\n\n$lost") }
        }.start()
        if (read == 0) return // senza numeri restano solo il motivo e cosa fare
        findViewById<View>(R.id.gamma_panel).visibility = View.VISIBLE
        // INFO: sempre i numeri, mai un giudizio, finché i dati non dicono da dove cominciano i guai (ADR 0040)
        val moved = greys.filter { it.settling != null }.maxByOrNull { abs(it.settling!!.number) }
        findViewById<TextView>(R.id.info).text = listOfNotNull(
            r.readings.firstOrNull { it.role == "gammaBlack" }?.ratioWhite?.let { getString(R.string.black_white, "%.3f".format(it.number * 100)) },
            moved?.let { getString(R.string.info_moving, Gamma.percent(it.code!!), signedPercent(it.settling!!)) },
            Gamma.quadMeans(greys)?.let { q -> getString(R.string.info_quads, q.joinToString("  ") { number(it, 2) }) },
        ).joinToString("\n\n").ifEmpty { getString(R.string.info_none) }
        val choice = findViewById<RadioGroup>(R.id.reference)
        val draw = {
            val reference = when (choice.checkedRadioButtonId) {
                R.id.reference_24 -> Reference.G24
                R.id.reference_srgb -> Reference.SRGB
                else -> Reference.G22
            }
            showGaps(greys, reference, findViewById<RadioButton>(choice.checkedRadioButtonId).text.toString())
        }
        choice.setOnCheckedChangeListener { _, _ -> draw() }
        draw()
        findViewById<Button>(R.id.compare).setOnClickListener { askBefore(r) }
    }

    /** Prima / dopo (ADR 0041): si sceglie una misura fatta prima sulla stessa TV. */
    private fun askBefore(after: Csv.Report) {
        // legge tutti i CSV salvati: fuori dal thread principale
        Thread {
            val before = BeforeAfter.candidates(after, Store(filesDir).allCsv().mapNotNull(Csv::report))
            runOnUiThread {
                if (isFinishing || isDestroyed) return@runOnUiThread
                val dialog = AlertDialog.Builder(this).setTitle(R.string.compare)
                // non un Toast: Android ne taglia il testo dopo due righe
                if (before.isEmpty()) dialog.setMessage(R.string.compare_none).setPositiveButton(android.R.string.ok, null).show()
                else dialog
                    .setItems(before.map(::named).toTypedArray()) { _, i -> showBeforeAfter(before[i], after) }
                    .setNegativeButton(R.string.cancel, null)
                    .show()
            }
        }.start()
    }

    private fun showBeforeAfter(before: Csv.Report, after: Csv.Report) {
        val result = BeforeAfter.of(before, after)
        findViewById<TextView>(R.id.compare_text).apply {
            visibility = View.VISIBLE
            text = if (result == null) getString(R.string.compare_no_greys) else getString(
                R.string.compare_text, named(before), named(after),
                shown(result.meanBefore, 2), shown(result.meanAfter, 2), result.rows.size,
            )
        }
        val list = findViewById<LinearLayout>(R.id.compare_table)
        list.removeAllViews()
        for (x in result?.rows.orEmpty()) {
            val low = x.low
            val high = x.high
            val light = if (low == null || high == null) getString(R.string.light_only, signedPercent(x.light))
            else getString(R.string.gap_cell, signedPercent(x.light), signedPercent(low), signedPercent(high))
            list.addView(item(getString(R.string.compare_title, Gamma.percent(x.code), number(x.before, 2), number(x.after, 2)), light))
        }
    }

    /** "18 dic 2026, 21:00, Gioco": data nel formato del telefono, o com'è scritta nel file se non si legge. */
    private fun named(r: Csv.Report): String = "${shownDate(r.date.orEmpty())}, ${r.pictureMode}"

    private fun showGaps(greys: List<Reading>, reference: Reference, referenceName: String) {
        findViewById<TextView>(R.id.reference_mean).apply {
            val mean = reference.mean(greys)
            visibility = if (mean == null) View.GONE else View.VISIBLE
            mean?.let { text = getString(R.string.reference_mean, referenceName, "%.2f".format(it)) }
        }
        val gaps = greys.mapNotNull { x -> Gap.of(x, reference)?.let { Gamma.percent(x.code!!) to it } }
        findViewById<GammaChart>(R.id.chart).apply {
            visibility = if (gaps.isEmpty()) View.GONE else View.VISIBLE
            show(gaps, getString(R.string.chart_reference, referenceName))
        }
        findViewById<TextView>(R.id.plain).apply {
            val closest = Reference.closest(greys)
            val largest = Gap.largest(greys, reference)
            visibility = if (closest == null || largest == null) View.GONE else View.VISIBLE
            if (closest != null && largest != null) text = listOf(
                getString(R.string.closest, getString(referenceName(closest))),
                getString(R.string.largest_gap, referenceName, Gamma.percent(largest.first.code!!), signedPercent(largest.second.gap)),
            ).joinToString(" ")
        }
        val list = findViewById<LinearLayout>(R.id.greys)
        list.removeAllViews()
        for (x in greys) {
            val percent = Gamma.percent(x.code!!)
            val gap = Gap.of(x, reference)
            val title = x.gamma?.let { getString(R.string.grey_title, percent, number(it, 2)) } ?: getString(R.string.grey_missing, percent)
            val text = if (gap == null) reasonText(x.reason) else listOf(
                getString(R.string.gap_cell, signedPercent(gap.gap), signedPercent(gap.low), signedPercent(gap.high)),
                getString(
                    when (gap.verdict) {
                        Verdict.PIU_CHIARO -> R.string.verdict_light
                        Verdict.PIU_SCURO -> R.string.verdict_dark
                        Verdict.NON_SI_DISTINGUE -> R.string.verdict_same
                    },
                ),
            ).joinToString("\n")
            list.addView(item(title, text))
        }
    }

    private fun referenceName(r: Reference) = when (r) {
        Reference.G22 -> R.string.reference_22
        Reference.G24 -> R.string.reference_24
        Reference.SRGB -> R.string.reference_srgb
    }

    /** Un grigio: titolo e sotto i suoi numeri, a tutta larghezza così col testo grande non si taglia. TalkBack li legge insieme. */
    private fun item(title: String, text: String) = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        isScreenReaderFocusable = true
        val gap = (8 * resources.displayMetrics.density).toInt()
        setPadding(0, gap, 0, gap)
        for ((value, color) in listOf(title to R.color.text, text to R.color.text_secondary)) addView(
            TextView(this@ResultsActivity).apply {
                setTextAppearance(android.R.style.TextAppearance_DeviceDefault_Medium)
                setTextColor(getColor(color))
                this.text = value
            },
        )
    }

    private fun block(text: String, heading: Boolean, top: Int = if (heading) 24 else 4) = TextView(this).apply {
        setTextAppearance(if (heading) R.style.TextAppearance_TvNitsMeter_Heading else android.R.style.TextAppearance_DeviceDefault_Medium)
        isAccessibilityHeading = heading
        setTextIsSelectable(!heading)
        this.text = text
        layoutParams = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT).apply {
            topMargin = (top * resources.displayMetrics.density).toInt()
        }
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        val uri = data?.data
        if (requestCode != REQUEST_EXPORT || resultCode != RESULT_OK || uri == null) return
        val ok = try {
            // "wt" svuota il file scelto: con "w" di un CSV più lungo può restare un pezzo in fondo
            contentResolver.openOutputStream(uri, "wt")?.use { it.write(text!!.toByteArray(Charsets.UTF_8)) } != null
        } catch (_: IOException) {
            false
        }
        Toast.makeText(this, if (ok) R.string.exported else R.string.export_failed, Toast.LENGTH_LONG).show()
    }

    companion object {
        const val EXTRA_FILE = "file"
        private const val REQUEST_EXPORT = 1
        private const val VIDEO_CALIBRATION = 1
    }
}
