package io.github.sr3diaz.tvnitsmeter.app

import android.util.AtomicFile
import io.github.sr3diaz.tvnitsmeter.core.TvList
import java.io.File
import java.io.IOException

/**
 * File della cartella privata dell'app (design, file 22): l'elenco delle TV e i CSV di ogni cattura. Il formato lo
 * scrive e lo legge core; qui si aprono e si salvano i file, sempre con [AtomicFile], così un'interruzione a metà
 * non lascia un file rovinato.
 */
class Store(private val dir: File) {
    private val tvFile = AtomicFile(File(dir, "tvs.json"))

    /** Elenco delle TV; vuoto se il file non c'è, null se non si può leggere (schema sconosciuto o file rovinato). */
    fun tvs(): TvList? {
        if (!tvFile.baseFile.exists()) return TvList.EMPTY
        val text = read(tvFile) ?: return null
        return TvList.parse(text)
    }

    /** Salva l'elenco solo se quello sul disco si legge: un file con uno schema sconosciuto non si sovrascrive. */
    fun saveTvs(list: TvList): Boolean = tvs() != null && write(tvFile, list.encode())

    fun saveCsv(name: String, text: String): Boolean = write(AtomicFile(File(dir, name)), text)

    fun readCsv(name: String): String? = read(AtomicFile(File(dir, name)))

    // shortcut: legge ogni CSV intero (qualche centinaio di kB l'uno); se diventano centinaia, leggere solo intestazione e risultati

    /** Tutti i CSV salvati, per la ripetibilità e per C_CAMBIATO. */
    fun allCsv(): List<String> =
        dir.listFiles { f -> f.name.endsWith(".csv") }.orEmpty().sortedBy { it.name }.mapNotNull { read(AtomicFile(it)) }

    /** I CSV della gamma dal più recente, letti solo quando servono. */
    fun gammaCsv(): Sequence<String> =
        dir.listFiles { f -> f.name.startsWith(GAMMA_PREFIX) && f.name.endsWith(".csv") }.orEmpty().sortedByDescending { it.name }
            .asSequence().mapNotNull { read(AtomicFile(it)) }

    private fun read(file: AtomicFile): String? = try {
        file.readFully().toString(Charsets.UTF_8)
    } catch (_: IOException) {
        null
    }

    private fun write(file: AtomicFile, text: String): Boolean {
        val out = try {
            file.startWrite()
        } catch (_: IOException) {
            return false
        }
        return try {
            out.write(text.toByteArray(Charsets.UTF_8))
            file.finishWrite(out)
            true
        } catch (_: IOException) {
            file.failWrite(out)
            false
        }
    }

    companion object {
        /** Inizio del nome dei CSV della gamma; dopo ci sono data e ora, quindi l'ordine dei nomi è quello del tempo. */
        const val GAMMA_PREFIX = "gamma"
    }
}
