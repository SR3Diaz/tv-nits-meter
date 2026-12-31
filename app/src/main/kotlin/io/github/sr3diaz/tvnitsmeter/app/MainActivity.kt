package io.github.sr3diaz.tvnitsmeter.app

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.content.ActivityNotFoundException
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Intent
import android.content.pm.PackageManager
import android.hardware.camera2.CameraAccessException
import android.hardware.camera2.CameraManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.text.InputType
import android.view.View
import android.view.WindowInsets
import android.widget.AdapterView
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.RadioGroup
import android.widget.Spinner
import android.widget.TextView
import android.widget.Toast
import io.github.sr3diaz.tvnitsmeter.core.CompatReport
import io.github.sr3diaz.tvnitsmeter.core.CrossCheck
import io.github.sr3diaz.tvnitsmeter.core.Gamma
import io.github.sr3diaz.tvnitsmeter.core.Reason
import io.github.sr3diaz.tvnitsmeter.core.Session
import io.github.sr3diaz.tvnitsmeter.core.TvList

/**
 * Schermata iniziale (design, file 23): permesso CAMERA, idoneità del telefono, Segnala e Copia; elenco delle TV,
 * Nuova TV e Misura la gamma, con la modalità misurata. Con [SHOW_NITS] anche Calibra, le misure in nits e il Controllo
 * con schermo di riferimento, che si aprono solo con una calibrazione della sessione per la TV scelta (ADR 0010, CUJ 5).
 */
class MainActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var details: TextView
    private lateinit var action: Button
    private lateinit var report: Button
    private lateinit var reportNote: View
    private lateinit var copy: Button
    private lateinit var measurePanel: View
    private lateinit var tvSpinner: Spinner
    private lateinit var newTv: Button
    private lateinit var session: TextView
    private lateinit var calibrate: Button
    private lateinit var pictureMode: EditText
    private lateinit var video: RadioGroup
    private lateinit var measure: Button
    private lateinit var crossCheck: Button
    private lateinit var beforeMeasure: TextView
    private lateinit var detailsToggle: Button
    private lateinit var detailsPanel: View
    private lateinit var cameraUsed: TextView

    private lateinit var store: Store
    private var tvs: TvList? = null
    private var cameraId: String? = null

    /** La persona ha già risposto alla richiesta del permesso in questo avvio. */
    private var asked = false
    private var body = ""

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        status = findViewById(R.id.status)
        details = findViewById(R.id.details)
        action = findViewById(R.id.action)
        report = findViewById(R.id.report)
        reportNote = findViewById(R.id.report_note)
        copy = findViewById(R.id.copy)
        measurePanel = findViewById(R.id.measure_panel)
        tvSpinner = findViewById(R.id.tv)
        newTv = findViewById(R.id.new_tv)
        session = findViewById(R.id.session)
        calibrate = findViewById(R.id.calibrate)
        pictureMode = findViewById(R.id.picture_mode)
        video = findViewById(R.id.video)
        measure = findViewById(R.id.measure)
        crossCheck = findViewById(R.id.cross_check)
        beforeMeasure = findViewById(R.id.before_measure)
        if (SHOW_NITS) {
            for (id in listOf(R.id.calibrate_panel, R.id.video, R.id.cross_check)) findViewById<View>(id).visibility = View.VISIBLE
            findViewById<TextView>(R.id.step_measure).setText(R.string.step_measure)
            measure.setText(R.string.measure)
            video.setOnCheckedChangeListener { _, _ -> refreshSession() }
        }
        detailsToggle = findViewById(R.id.details_toggle)
        detailsPanel = findViewById(R.id.details_panel)
        cameraUsed = findViewById(R.id.camera_used)
        detailsToggle.setOnClickListener { showDetails(detailsPanel.visibility != View.VISIBLE) }
        val guide = findViewById<View>(R.id.guide)
        findViewById<Button>(R.id.guide_toggle).setOnClickListener {
            guide.visibility = if (guide.visibility == View.VISIBLE) View.GONE else View.VISIBLE
            (it as Button).setText(if (guide.visibility == View.VISIBLE) R.string.guide_hide else R.string.guide_show)
        }
        store = Store(filesDir)
        report.setOnClickListener { openIssue() }
        copy.setOnClickListener { copyText(body, showToast = true) }
        newTv.setOnClickListener { askNewTv() }
        calibrate.setOnClickListener { startRun(RunActivity.MODE_CALIBRATION) {} }
        measure.setOnClickListener { startMeasure() }
        crossCheck.setOnClickListener { askReference() }
        tvSpinner.onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
            override fun onItemSelected(parent: AdapterView<*>, view: View?, position: Int, id: Long) {
                selectedTv()?.let { getPreferences(MODE_PRIVATE).edit().putString(PREF_TV, it.id).apply() }
                refreshSession()
            }

            override fun onNothingSelected(parent: AdapterView<*>) = refreshSession()
        }
        applySystemBarInsets(findViewById(R.id.root))
        if (savedInstanceState == null && !cameraGranted()) requestCamera()
    }

    override fun onResume() {
        super.onResume()
        refresh() // anche al ritorno dalle impostazioni dell'app
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        asked = true
        refresh()
    }

    private fun cameraGranted() = checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED

    private fun requestCamera() = requestPermissions(arrayOf(Manifest.permission.CAMERA), 1)

    private fun refresh() {
        if (cameraGranted()) showCompatibility() else showPermission()
    }

    private fun showPermission() {
        status.setText(R.string.camera_needed)
        details.text = ""
        measurePanel.visibility = View.GONE
        report.visibility = View.GONE
        reportNote.visibility = View.GONE
        copy.visibility = View.GONE
        detailsToggle.visibility = View.GONE
        detailsPanel.visibility = View.GONE
        // Senza la spiegazione dopo un rifiuto, il sistema non mostra più la richiesta: resta solo il pulsante delle impostazioni.
        val canAsk = !asked || shouldShowRequestPermissionRationale(Manifest.permission.CAMERA)
        action.visibility = View.VISIBLE
        action.setText(if (canAsk) R.string.grant_camera else R.string.open_settings)
        action.setOnClickListener {
            if (canAsk) requestCamera()
            else startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", packageName, null)))
        }
    }

    private fun showCompatibility() {
        action.visibility = View.GONE
        status.text = ""
        val cameras = try {
            CameraProbe.backCameras(getSystemService(CameraManager::class.java))
        } catch (e: CameraAccessException) {
            status.text = getString(R.string.camera_error, e.message ?: e.reason.toString())
            return
        }
        body = CompatReport.body(Build.MANUFACTURER, Build.MODEL, "${Build.VERSION.RELEASE} (API ${Build.VERSION.SDK_INT})", cameras, Session.lastCalibration,
            italian = resources.configuration.locales[0].language == "it")
        details.text = body
        report.visibility = View.VISIBLE
        reportNote.visibility = View.VISIBLE
        copy.visibility = View.VISIBLE
        detailsToggle.visibility = View.VISIBLE
        val chosen = CompatReport.choose(cameras)
        if (chosen == null) {
            status.setText(R.string.not_eligible)
            cameraUsed.visibility = View.GONE
            measurePanel.visibility = View.GONE
            showDetails(true) // i dettagli dicono cosa manca
            return
        }
        status.setText(R.string.eligible)
        cameraUsed.text = getString(R.string.camera_used, chosen.id)
        cameraId = chosen.id
        measurePanel.visibility = View.VISIBLE
        refreshTvs(null)
    }

    private fun showDetails(show: Boolean) {
        detailsPanel.visibility = if (show) View.VISIBLE else View.GONE
        detailsToggle.setText(if (show) R.string.hide_details else R.string.show_details)
    }

    /**
     * Rilegge l'elenco delle TV; [select] è la TV da scegliere, altrimenti resta quella scelta prima o, all'avvio,
     * l'ultima scelta salvata (la calibrazione invece non si salva: ADR 0010).
     */
    private fun refreshTvs(select: String?) {
        val previous = select ?: selectedTv()?.id ?: getPreferences(MODE_PRIVATE).getString(PREF_TV, null)
        val list = store.tvs()
        tvs = list
        newTv.isEnabled = list != null
        val labels = list?.tvs?.map { it.label }.orEmpty()
        tvSpinner.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_item, labels).apply {
            setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)
        }
        list?.tvs?.indexOfFirst { it.id == previous }?.takeIf { it >= 0 }?.let { tvSpinner.setSelection(it) }
        refreshSession()
    }

    private fun selectedTv(): TvList.Tv? = tvs?.tvs?.getOrNull(tvSpinner.selectedItemPosition)

    private fun refreshSession() {
        val tv = selectedTv()
        val calibration = Session.calibrationFor(tv?.id)
        val last = Session.lastCalibration
        session.text = when {
            tvs == null -> getString(R.string.tvs_unreadable)
            tv == null -> getString(R.string.no_tv)
            calibration != null -> getString(R.string.session_ok, Session.label)
            Session.tvId == tv.id && last != null && last != Reason.OK ->
                listOfNotNull(getString(R.string.session_rejected, reasonText(last)), reasonAction(last)).joinToString("\n")
            else -> getString(R.string.session_none)
        }
        calibrate.isEnabled = tv != null
        crossCheck.isEnabled = calibration != null
        // la gamma non chiede la calibrazione (ADR 0036)
        val missing = when {
            tvs == null -> R.string.tvs_unreadable
            tv == null -> R.string.no_tv
            calibration == null && video.checkedRadioButtonId != R.id.video_gamma -> R.string.calibrate_first
            else -> null
        }
        measure.isEnabled = missing == null
        missing?.let(beforeMeasure::setText)
        beforeMeasure.visibility = if (missing == null) View.GONE else View.VISIBLE
    }

    private fun askNewTv() {
        val name = EditText(this).apply {
            id = View.generateViewId()
            setHint(R.string.tv_name_hint)
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_WORDS
            importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_NO
        }
        val brand = spinner(R.array.brand_names)
        AlertDialog.Builder(this)
            .setTitle(R.string.new_tv)
            .setView(column(label(R.string.tv_name, name), name, label(R.string.tv_brand, brand), brand))
            .setPositiveButton(R.string.add) { _, _ ->
                if (name.text.isBlank()) return@setPositiveButton toast(R.string.tv_name_empty)
                // si rilegge il file: un elenco illeggibile non si sovrascrive (Store.saveTvs)
                val list = store.tvs()?.add(name.text.toString(), resources.getStringArray(R.array.brand_keys)[brand.selectedItemPosition])
                if (list == null || !store.saveTvs(list)) toast(R.string.tvs_not_saved) else refreshTvs(list.tvs.last().id)
            }
            .setNegativeButton(R.string.cancel, null)
            .show()
    }

    private fun startMeasure() {
        // niente caratteri di controllo: finirebbero nell'intestazione del CSV (core li rifiuta)
        val mode = pictureMode.text.toString().filterNot { it.isISOControl() }.trim()
        if (mode.isEmpty()) return toast(R.string.picture_mode_empty)
        val sequence = when (video.checkedRadioButtonId) {
            R.id.video_sdr -> RunActivity.VIDEO_SDR
            R.id.video_hdr10 -> RunActivity.VIDEO_HDR10
            else -> Gamma.VIDEO_ID
        }
        startRun(RunActivity.MODE_MEASUREMENT) {
            putExtra(RunActivity.EXTRA_PICTURE_MODE, mode)
            putExtra(RunActivity.EXTRA_VIDEO, sequence)
        }
    }

    /** Controllo incrociato (CUJ 4): nits dichiarati e provenienza, controllati qui perché li scrive la persona. */
    private fun askReference() {
        val nits = EditText(this).apply {
            setHint(R.string.reference_nits_hint)
            inputType = InputType.TYPE_CLASS_NUMBER or InputType.TYPE_NUMBER_FLAG_DECIMAL
            importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_NO
        }
        val source = spinner(R.array.provenance_names)
        AlertDialog.Builder(this)
            .setTitle(R.string.cross_check)
            .setView(column(nits, label(R.string.reference_source, source), source))
            .setPositiveButton(R.string.start) { _, _ ->
                val value = CrossCheck.parseNits(nits.text.toString()) ?: return@setPositiveButton toast(R.string.reference_nits_invalid)
                startRun(RunActivity.MODE_CROSS_CHECK) {
                    putExtra(RunActivity.EXTRA_REFERENCE_NITS, value)
                    putExtra(RunActivity.EXTRA_PROVENANCE, resources.getStringArray(R.array.provenance_keys)[source.selectedItemPosition])
                }
            }
            .setNegativeButton(R.string.cancel, null)
            .show()
    }

    private fun startRun(mode: String, extras: Intent.() -> Unit) {
        val tv = selectedTv() ?: return toast(R.string.no_tv)
        val camera = cameraId ?: return
        startActivity(
            Intent(this, RunActivity::class.java)
                .putExtra(RunActivity.EXTRA_CAMERA, camera)
                .putExtra(RunActivity.EXTRA_MODE, mode)
                .putExtra(RunActivity.EXTRA_TV, tv.id)
                .putExtra(RunActivity.EXTRA_BRAND, tv.brand)
                .apply(extras),
        )
    }

    private fun spinner(names: Int) = Spinner(this).apply {
        id = View.generateViewId()
        minimumHeight = (48 * resources.displayMetrics.density).toInt()
        adapter = ArrayAdapter(context, android.R.layout.simple_spinner_item, resources.getStringArray(names)).apply {
            setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)
        }
    }

    /** Etichetta letta da TalkBack insieme a [target]. */
    private fun label(text: Int, target: View) = TextView(this).apply {
        setText(text)
        setTextColor(getColor(R.color.text_secondary))
        labelFor = target.id
    }

    private companion object {
        const val PREF_TV = "tv"
    }

    private fun column(vararg views: View) = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        val pad = (24 * resources.displayMetrics.density).toInt()
        setPadding(pad, pad / 2, pad, 0)
        views.forEach(::addView)
    }

    private fun toast(text: Int) = Toast.makeText(this, text, Toast.LENGTH_LONG).show()

    private fun openIssue() {
        val issue = CompatReport.issue(getString(R.string.issue_title, Build.MANUFACTURER, Build.MODEL), body)
        issue.clipboard?.let {
            copyText(it, showToast = false)
            Toast.makeText(this, R.string.body_in_clipboard, Toast.LENGTH_LONG).show()
        }
        try {
            startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(issue.url)))
        } catch (_: ActivityNotFoundException) {
            Toast.makeText(this, R.string.no_browser, Toast.LENGTH_LONG).show()
        }
    }

    private fun copyText(text: String, showToast: Boolean) {
        getSystemService(ClipboardManager::class.java).setPrimaryClip(ClipData.newPlainText(getString(R.string.app_name), text))
        // Da Android 13 il sistema conferma da solo la copia.
        if (showToast && Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) Toast.makeText(this, R.string.copied, Toast.LENGTH_SHORT).show()
    }
}

/** Edge-to-edge (design, sezione 11): obbligatorio da Android 15 con targetSdk 35 o più; prima di Android 11 non serve. */
fun applySystemBarInsets(root: View) {
    if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R) return
    root.setOnApplyWindowInsetsListener { v, insets ->
        val bars = insets.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
        v.setPadding(bars.left, bars.top, bars.right, bars.bottom)
        insets
    }
}
